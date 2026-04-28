"""
Tests for the orders app: cart management and order creation.
"""
import pytest
from decimal import Decimal


@pytest.mark.django_db
class TestCart:
    cart_url = '/api/v1/cart/'

    def test_get_empty_cart(self, auth_buyer):
        response = auth_buyer.get(self.cart_url)
        assert response.status_code == 200

    def test_add_item_to_cart(self, auth_buyer, meal):
        url = '/api/v1/cart/add/'
        response = auth_buyer.post(url, {'meal_id': str(meal.id), 'quantity': 2}, format='json')
        assert response.status_code in (200, 201)

    def test_add_more_than_stock_fails(self, auth_buyer, meal):
        """Requesting more than available_quantity should fail."""
        url = '/api/v1/cart/add/'
        response = auth_buyer.post(url, {'meal_id': str(meal.id), 'quantity': 9999}, format='json')
        assert response.status_code == 400


@pytest.mark.django_db
class TestOrderCreation:
    def test_create_order_from_cart(self, auth_buyer, buyer, meal):
        # First add item to cart
        auth_buyer.post('/api/v1/cart/add/', {'meal_id': str(meal.id), 'quantity': 1}, format='json')
        response = auth_buyer.post('/api/v1/orders/', {
            'delivery_type': 'delivery',
            'delivery_address': '10 rue de la Paix, Paris',
        }, format='json')
        assert response.status_code in (200, 201)
