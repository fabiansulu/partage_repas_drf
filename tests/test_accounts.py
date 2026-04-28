"""
Tests for the accounts app: registration, email verification,
login (JWT), password reset, and profile endpoints.
"""
import pytest
from django.urls import reverse
from django.contrib.auth import get_user_model

User = get_user_model()


@pytest.mark.django_db
class TestRegistration:
    url = '/api/v1/auth/register/'

    def test_register_buyer_success(self, api_client):
        payload = {
            'email': 'newbuyer@example.com',
            'password': 'StrongPass123!',
            'password_confirm': 'StrongPass123!',
            'first_name': 'Alice',
            'last_name': 'Dupont',
            'role': 'buyer',
        }
        response = api_client.post(self.url, payload, format='json')
        assert response.status_code == 201
        assert User.objects.filter(email='newbuyer@example.com').exists()

    def test_register_password_mismatch(self, api_client):
        payload = {
            'email': 'fail@example.com',
            'password': 'StrongPass123!',
            'password_confirm': 'WrongPass!',
            'first_name': 'Bob',
            'last_name': 'Martin',
            'role': 'buyer',
        }
        response = api_client.post(self.url, payload, format='json')
        assert response.status_code == 400

    def test_register_duplicate_email(self, api_client, buyer):
        payload = {
            'email': buyer.email,
            'password': 'StrongPass123!',
            'password_confirm': 'StrongPass123!',
            'first_name': 'Alice',
            'last_name': 'Dup',
            'role': 'buyer',
        }
        response = api_client.post(self.url, payload, format='json')
        assert response.status_code == 400


@pytest.mark.django_db
class TestLogin:
    url = '/api/v1/auth/login/'

    def test_login_success(self, api_client, buyer):
        response = api_client.post(self.url, {'email': buyer.email, 'password': 'StrongPass123!'}, format='json')
        assert response.status_code == 200
        data = response.json()
        assert 'access' in data
        assert 'refresh' in data
        assert data['user']['role'] == 'buyer'

    def test_login_wrong_password(self, api_client, buyer):
        response = api_client.post(self.url, {'email': buyer.email, 'password': 'wrong'}, format='json')
        assert response.status_code == 401


@pytest.mark.django_db
class TestUserProfile:
    url = '/api/v1/auth/me/'

    def test_get_profile_authenticated(self, auth_buyer, buyer):
        response = auth_buyer.get(self.url)
        assert response.status_code == 200
        assert response.json()['email'] == buyer.email

    def test_get_profile_unauthenticated(self, api_client):
        response = api_client.get(self.url)
        assert response.status_code == 401
