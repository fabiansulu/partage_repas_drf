"""
Pytest fixtures for Partage Repas test suite.

GIS stubs are installed in the root conftest.py (project root / conftest.py)
via pytest_configure, which runs before pytest-django calls django.setup().
"""
import pytest
from decimal import Decimal
from rest_framework.test import APIClient


# ─── Factories ────────────────────────────────────────────────────────────────

def make_user(email='user@example.com', password='StrongPass123!', role='buyer', **kwargs):
    from django.contrib.auth import get_user_model
    User = get_user_model()
    user = User.objects.create_user(
        email=email,
        password=password,
        role=role,
        first_name=kwargs.pop('first_name', 'Test'),
        last_name=kwargs.pop('last_name', 'User'),
        email_verified=kwargs.pop('email_verified', True),
        **kwargs,
    )
    return user


# ─── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def buyer(db):
    return make_user(email='buyer@example.com', role='buyer')


@pytest.fixture
def seller(db):
    user = make_user(email='seller@example.com', role='seller')
    return user


@pytest.fixture
def admin_user(db):
    return make_user(email='admin@example.com', role='admin', is_staff=True, is_superuser=True)


@pytest.fixture
def delivery_person(db):
    user = make_user(email='delivery@example.com', role='delivery')
    from apps.delivery.models import DeliveryProfile
    DeliveryProfile.objects.get_or_create(user=user)
    return user


@pytest.fixture
def auth_buyer(api_client, buyer):
    api_client.force_authenticate(user=buyer)
    return api_client


@pytest.fixture
def auth_seller(api_client, seller):
    api_client.force_authenticate(user=seller)
    return api_client


@pytest.fixture
def auth_admin(api_client, admin_user):
    api_client.force_authenticate(user=admin_user)
    return api_client


@pytest.fixture
def category(db):
    from apps.meals.models import Category
    return Category.objects.create(name='Plats principaux', slug='plats-principaux')


@pytest.fixture
def meal(db, seller, category):
    from apps.meals.models import Meal, MealStatus
    return Meal.objects.create(
        seller=seller,
        category=category,
        title='Tajine poulet',
        description='Délicieux tajine maison',
        price=Decimal('12.50'),
        available_quantity=10,
        preparation_time=45,
        status=MealStatus.AVAILABLE,
    )
