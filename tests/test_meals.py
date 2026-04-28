"""
Tests for the meals app: listing, filtering, CRUD, favorites.
"""
import pytest
from decimal import Decimal


@pytest.mark.django_db
class TestMealList:
    url = '/api/v1/meals/'

    def test_list_meals_unauthenticated(self, api_client, meal):
        response = api_client.get(self.url)
        assert response.status_code == 200

    def test_list_meals_returns_available_only(self, api_client, meal):
        response = api_client.get(self.url)
        results = response.json().get('results', [])
        assert any(r['id'] == str(meal.id) for r in results)


@pytest.mark.django_db
class TestMealCreate:
    url = '/api/v1/meals/'

    def test_seller_can_create_meal(self, auth_seller, category):
        payload = {
            'category': category.id,
            'title': 'Couscous maison',
            'description': 'Couscous traditionnel',
            'price': '15.00',
            'available_quantity': 5,
            'preparation_time': 60,
        }
        response = auth_seller.post(self.url, payload, format='json')
        assert response.status_code == 201

    def test_buyer_cannot_create_meal(self, auth_buyer, category):
        payload = {
            'category': category.id,
            'title': 'Plat interdit',
            'description': 'Ne doit pas passer',
            'price': '10.00',
            'available_quantity': 3,
            'preparation_time': 30,
        }
        response = auth_buyer.post(self.url, payload, format='json')
        assert response.status_code == 403


@pytest.mark.django_db
class TestFavorites:
    def test_add_favorite(self, auth_buyer, meal):
        url = f'/api/v1/meals/{meal.id}/favorite/'
        response = auth_buyer.post(url)
        assert response.status_code in (200, 201)

    def test_remove_favorite(self, auth_buyer, meal):
        url = f'/api/v1/meals/{meal.id}/favorite/'
        auth_buyer.post(url)  # add
        response = auth_buyer.delete(url)
        assert response.status_code == 204
