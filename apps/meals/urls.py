from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers as nested_routers
from . import views

router = DefaultRouter()
router.register('categories', views.CategoryViewSet, basename='category')
router.register('meals', views.MealViewSet, basename='meal')
router.register('favorites', views.FavoriteViewSet, basename='favorite')
router.register('subscriptions/weekly', views.WeeklySubscriptionViewSet, basename='weekly-subscription')

# Nested: /meals/{meal_pk}/images/
meals_router = nested_routers.NestedDefaultRouter(router, 'meals', lookup='meal')
meals_router.register('images', views.MealImageViewSet, basename='meal-image')

urlpatterns = [
    path('', include(router.urls)),
    path('', include(meals_router.urls)),
]
