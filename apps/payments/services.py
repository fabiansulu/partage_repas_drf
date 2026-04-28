import stripe
import logging
from decimal import Decimal
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from core.exceptions import PaymentError
from .models import Payment, PaymentStatus, StripeWebhookEvent

logger = logging.getLogger('apps.payments')

stripe.api_key = settings.STRIPE_SECRET_KEY


class StripeService:

    @staticmethod
    def create_payment_intent(order) -> Payment:
        """
        Create a Stripe PaymentIntent for an order.
        Uses Stripe Connect to route funds to the seller.
        """
        seller_profile = getattr(order.seller, 'seller_profile', None)
        if not seller_profile or not seller_profile.stripe_account_id:
            raise PaymentError("Le vendeur n'a pas configuré son compte de paiement.")

        amount_cents = int(order.total * 100)
        seller_amount_cents = int((order.total - order.platform_fee - order.delivery_fee) * 100)

        try:
            intent = stripe.PaymentIntent.create(
                amount=amount_cents,
                currency=settings.get_attribute('STRIPE_CURRENCY', default='eur') if hasattr(settings, 'get_attribute') else 'eur',
                application_fee_amount=int(order.platform_fee * 100),
                transfer_data={
                    'destination': seller_profile.stripe_account_id,
                },
                metadata={
                    'order_id': str(order.id),
                    'order_reference': order.reference,
                    'buyer_id': str(order.buyer.id),
                    'seller_id': str(order.seller.id),
                },
                description=f"Commande {order.reference} - Partage Repas",
                receipt_email=order.buyer.email,
            )
        except stripe.error.StripeError as e:
            logger.error("Stripe PaymentIntent creation failed: %s", str(e))
            raise PaymentError(f"Erreur de paiement: {e.user_message}")

        payment = Payment.objects.create(
            order=order,
            buyer=order.buyer,
            stripe_payment_intent_id=intent.id,
            stripe_client_secret=intent.client_secret,
            amount=order.total,
            currency='eur',
            seller_amount=Decimal(seller_amount_cents) / 100,
            status=PaymentStatus.PENDING,
            metadata={'order_reference': order.reference},
        )
        logger.info("PaymentIntent %s created for order %s.", intent.id, order.reference)
        return payment

    @staticmethod
    def confirm_payment(payment_intent_id: str) -> Payment:
        """Mark payment as succeeded after webhook confirmation."""
        try:
            intent = stripe.PaymentIntent.retrieve(payment_intent_id)
        except stripe.error.StripeError as e:
            raise PaymentError(str(e))

        payment = Payment.objects.select_related('order').get(
            stripe_payment_intent_id=payment_intent_id
        )
        if intent.status == 'succeeded':
            payment.status = PaymentStatus.SUCCEEDED
            if intent.latest_charge:
                payment.stripe_charge_id = intent.latest_charge
            payment.save(update_fields=['status', 'stripe_charge_id'])

            # Confirm the order
            from apps.orders.services import OrderService
            from apps.orders.constants import OrderStatus
            OrderService.transition_status(payment.order, OrderStatus.CONFIRMED, payment.buyer)

        return payment

    @staticmethod
    @transaction.atomic
    def process_refund(payment: Payment, amount: Decimal = None, reason: str = '') -> Payment:
        """Issue a partial or full refund."""
        if payment.status not in (PaymentStatus.SUCCEEDED,):
            raise PaymentError("Impossible de rembourser un paiement non réussi.")

        refund_amount = amount or payment.amount
        refund_amount_cents = int(refund_amount * 100)

        try:
            refund = stripe.Refund.create(
                payment_intent=payment.stripe_payment_intent_id,
                amount=refund_amount_cents,
                reason='requested_by_customer',
            )
        except stripe.error.StripeError as e:
            raise PaymentError(f"Erreur de remboursement: {e.user_message}")

        payment.refunded_amount = refund_amount
        payment.stripe_refund_id = refund.id
        payment.refund_reason = reason
        payment.refunded_at = timezone.now()
        payment.status = (
            PaymentStatus.REFUNDED if refund_amount >= payment.amount
            else PaymentStatus.PARTIALLY_REFUNDED
        )
        payment.save()

        logger.info("Refund %s issued for payment %s.", refund.id, payment.stripe_payment_intent_id)
        return payment

    @staticmethod
    def create_seller_connect_account_link(user) -> str:
        """Return Stripe Connect onboarding URL for a seller."""
        seller_profile = user.seller_profile
        if not seller_profile.stripe_account_id:
            account = stripe.Account.create(
                type='express',
                country='FR',
                email=user.email,
                capabilities={'transfers': {'requested': True}},
            )
            seller_profile.stripe_account_id = account.id
            seller_profile.save(update_fields=['stripe_account_id'])

        link = stripe.AccountLink.create(
            account=seller_profile.stripe_account_id,
            refresh_url=f"{settings.FRONTEND_URL}/seller/payments/refresh",
            return_url=f"{settings.FRONTEND_URL}/seller/payments/success",
            type='account_onboarding',
        )
        return link.url

    @staticmethod
    def handle_webhook_event(payload: bytes, sig_header: str) -> None:
        """
        Securely process a Stripe webhook.
        Uses signature verification to prevent forgery.
        """
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
            )
        except stripe.error.SignatureVerificationError:
            raise ValueError("Webhook signature invalide.")

        # Idempotency: skip already-processed events
        webhook_event, created = StripeWebhookEvent.objects.get_or_create(
            stripe_event_id=event['id'],
            defaults={'event_type': event['type'], 'payload': dict(event)},
        )
        if not created and webhook_event.processed:
            logger.info("Webhook event %s already processed, skipping.", event['id'])
            return

        try:
            StripeService._dispatch_webhook(event)
            webhook_event.processed = True
            webhook_event.save(update_fields=['processed'])
        except Exception as e:
            webhook_event.error = str(e)
            webhook_event.save(update_fields=['error'])
            raise

    @staticmethod
    def _dispatch_webhook(event) -> None:
        event_type = event['type']
        data = event['data']['object']

        if event_type == 'payment_intent.succeeded':
            StripeService.confirm_payment(data['id'])

        elif event_type == 'payment_intent.payment_failed':
            try:
                payment = Payment.objects.get(stripe_payment_intent_id=data['id'])
                payment.status = PaymentStatus.FAILED
                payment.failure_message = data.get('last_payment_error', {}).get('message', '')
                payment.save(update_fields=['status', 'failure_message'])
            except Payment.DoesNotExist:
                pass

        elif event_type == 'account.updated':
            # Seller completed Stripe Connect onboarding
            account_id = data['id']
            if data.get('payouts_enabled'):
                from apps.accounts.models import SellerProfile
                SellerProfile.objects.filter(stripe_account_id=account_id).update(
                    stripe_onboarding_complete=True
                )

        logger.info("Webhook %s dispatched successfully.", event_type)
