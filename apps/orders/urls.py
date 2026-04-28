from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('orders', views.OrderViewSet, basename='order')

urlpatterns = [
    path('cart/', views.CartView.as_view(), name='cart'),
    path('cart/items/', views.CartItemView.as_view(), name='cart-items'),
    path('cart/items/<uuid:meal_id>/', views.CartItemView.as_view(), name='cart-item-detail'),
    path('cart/clear/', views.CartClearView.as_view(), name='cart-clear'),
    path('', include(router.urls)),
]
