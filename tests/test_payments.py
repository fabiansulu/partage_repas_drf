"""
Tests for the payments app: Stripe PaymentIntent creation and webhook handling.
"""
import pytest
import json
from unittest.mock import patch, MagicMock


@pytest.mark.django_db
class TestPaymentIntent:
    def test_create_payment_intent_requires_auth(self, api_client):
        response = api_client.post('/api/v1/payments/create-intent/', {}, format='json')
        assert response.status_code == 401

    @patch('apps.payments.services.stripe.PaymentIntent.create')
    def test_create_payment_intent_success(self, mock_stripe, auth_buyer, buyer, meal):
        from apps.orders.models import Order
        from apps.orders.constants import OrderStatus

        # Create a pending order manually for the test
        order = Order.objects.create(
            buyer=buyer,
            seller=meal.seller,
            status=OrderStatus.PENDING,
            subtotal=meal.price,
            delivery_fee=Decimal('2.50') if True else 0,
            platform_fee=meal.price * Decimal('0.15'),
            total_amount=meal.price + Decimal('2.50'),
            delivery_type='delivery',
        )

        mock_stripe.return_value = MagicMock(
            id='pi_test123',
            client_secret='pi_test123_secret',
            amount=1500,
            currency='eur',
        )

        response = auth_buyer.post(
            '/api/v1/payments/create-intent/',
            {'order_id': str(order.id)},
            format='json',
        )
        assert response.status_code in (200, 201)

        from decimal import Decimal
