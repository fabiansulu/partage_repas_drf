import logging
from decimal import Decimal
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

# 1 € spent → N loyalty points
POINTS_PER_EURO = 10
# 100 points → 1 € discount
POINTS_TO_EURO_RATE = Decimal('0.01')


class PromoService:
    @staticmethod
    def calculate_discount(promo_code_str: str, subtotal: Decimal, user) -> Decimal:
        """
        Validate the promo code and compute the discount amount.
        Returns Decimal('0') if the code is invalid or inapplicable.
        Referenced by apps/orders/services.py.
        """
        from apps.promotions.models import PromoCode, PromoUsage

        if not promo_code_str:
            return Decimal('0')

        try:
            promo = PromoCode.objects.get(code=promo_code_str.upper())
        except PromoCode.DoesNotExist:
            return Decimal('0')

        if not promo.is_valid:
            return Decimal('0')

        if subtotal < promo.min_order_amount:
            return Decimal('0')

        # Per-user usage check
        user_uses = PromoUsage.objects.filter(promo_code=promo, user=user).count()
        if user_uses >= promo.max_uses_per_user:
            return Decimal('0')

        if promo.discount_type == 'percentage':
            discount = subtotal * (promo.discount_value / Decimal('100'))
        else:  # fixed
            discount = promo.discount_value

        if promo.max_discount_amount:
            discount = min(discount, promo.max_discount_amount)

        discount = min(discount, subtotal)
        return discount.quantize(Decimal('0.01'))

    @staticmethod
    @transaction.atomic
    def record_usage(promo_code_str: str, user, order, discount_applied: Decimal):
        """Record that a promo code was used (called after successful order creation)."""
        from apps.promotions.models import PromoCode, PromoUsage
        try:
            promo = PromoCode.objects.select_for_update().get(code=promo_code_str.upper())
            PromoUsage.objects.create(
                promo_code=promo, user=user, order=order, discount_applied=discount_applied
            )
            promo.total_uses += 1
            promo.save(update_fields=['total_uses'])
        except Exception as exc:
            logger.error("PromoService.record_usage failed: %s", exc)


class LoyaltyService:
    @staticmethod
    @transaction.atomic
    def award_points_for_order(user, order):
        """
        After a successful order, award loyalty points.
        Referenced by apps/orders/services.py.
        """
        from apps.promotions.models import LoyaltyAccount, LoyaltyTransaction, TransactionType

        amount = order.subtotal
        points = int(amount * POINTS_PER_EURO)
        if points <= 0:
            return

        account, _ = LoyaltyAccount.objects.get_or_create(user=user)
        account.balance += points
        account.lifetime_earned += points
        account.save(update_fields=['balance', 'lifetime_earned'])

        LoyaltyTransaction.objects.create(
            account=account,
            transaction_type=TransactionType.EARN,
            points=points,
            description=f"Commande #{order.reference}",
            order=order,
            expires_at=timezone.now() + timezone.timedelta(days=365),
        )

    @staticmethod
    @transaction.atomic
    def expire_old_points():
        """Called by scheduled task to expire points older than 1 year."""
        from apps.promotions.models import LoyaltyAccount, LoyaltyTransaction, TransactionType

        now = timezone.now()
        expired_txns = LoyaltyTransaction.objects.filter(
            transaction_type=TransactionType.EARN,
            expires_at__lt=now,
        ).select_related('account')

        for txn in expired_txns:
            account = txn.account
            if account.balance > 0:
                expired = min(txn.points, account.balance)
                account.balance -= expired
                account.save(update_fields=['balance'])
                LoyaltyTransaction.objects.create(
                    account=account,
                    transaction_type=TransactionType.EXPIRE,
                    points=-expired,
                    description='Points expirés',
                )
        # Mark as expired so they won't be double-processed
        expired_txns.update(expires_at=None)
