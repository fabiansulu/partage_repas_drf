from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

from core.permissions import IsSeller, IsEmailVerified
from core.exceptions import PaymentError
from .models import Payment
from .serializers import (
    PaymentSerializer, CreatePaymentIntentSerializer,
    RefundSerializer, StripeConnectSerializer,
)
from .services import StripeService
from apps.orders.models import Order
import logging

logger = logging.getLogger('apps.payments')


class StripeWebhookRateThrottle(UserRateThrottle):
    rate = '200/hour'
    scope = 'stripe_webhook'


@extend_schema(tags=['payments'])
class CreatePaymentIntentView(APIView):
    """Create a Stripe PaymentIntent for an order."""
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    @extend_schema(request=CreatePaymentIntentSerializer, responses={201: PaymentSerializer})
    def post(self, request):
        serializer = CreatePaymentIntentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order = Order.objects.get(
                pk=serializer.validated_data['order_id'],
                buyer=request.user,
                status='pending',
            )
        except Order.DoesNotExist:
            return Response({'error': {'message': "Commande introuvable ou déjà payée."}}, status=status.HTTP_404_NOT_FOUND)

        try:
            payment = StripeService.create_payment_intent(order)
            return Response({
                'payment_intent_id': payment.stripe_payment_intent_id,
                'client_secret': payment.stripe_client_secret,
                'amount': str(payment.amount),
                'currency': payment.currency,
            }, status=status.HTTP_201_CREATED)
        except PaymentError as e:
            return Response({'error': {'message': e.message}}, status=status.HTTP_402_PAYMENT_REQUIRED)


@extend_schema(tags=['payments'])
class RefundView(APIView):
    """Issue a refund for a payment (admin only)."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, payment_id):
        if request.user.role != 'admin':
            return Response({'error': {'message': "Permission refusée."}}, status=status.HTTP_403_FORBIDDEN)

        serializer = RefundSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            payment = Payment.objects.get(pk=payment_id)
            payment = StripeService.process_refund(
                payment,
                amount=serializer.validated_data.get('amount'),
                reason=serializer.validated_data.get('reason', ''),
            )
            return Response(PaymentSerializer(payment).data)
        except (Payment.DoesNotExist, PaymentError) as e:
            return Response({'error': {'message': str(e)}}, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(tags=['payments'])
class SellerStripeConnectView(APIView):
    """Get Stripe Connect onboarding link for sellers."""
    permission_classes = [permissions.IsAuthenticated, IsSeller]

    def get(self, request):
        try:
            url = StripeService.create_seller_connect_account_link(request.user)
            return Response({'onboarding_url': url})
        except Exception as e:
            logger.error("Stripe Connect error for %s: %s", request.user.email, str(e))
            return Response({'error': {'message': "Erreur lors de la création du compte Stripe."}}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@extend_schema(tags=['payments'])
class PaymentHistoryView(generics.ListAPIView):
    """List payments for a buyer."""
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Payment.objects.filter(buyer=self.request.user).select_related('order').order_by('-created_at')


@method_decorator(csrf_exempt, name='dispatch')
@extend_schema(tags=['payments'])
class StripeWebhookView(APIView):
    """
    Stripe Webhook endpoint.
    CSRF exempt - security via Stripe signature verification.
    """
    permission_classes = [permissions.AllowAny]
    throttle_classes = [StripeWebhookRateThrottle]

    def post(self, request):
        payload = request.body
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE', '')

        try:
            StripeService.handle_webhook_event(payload, sig_header)
            return Response({'status': 'ok'})
        except ValueError as e:
            logger.warning("Webhook signature verification failed: %s", str(e))
            return Response({'error': {'message': str(e)}}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error("Webhook processing error: %s", str(e))
            return Response({'error': {'message': "Erreur interne."}}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
