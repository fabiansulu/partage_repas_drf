from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('delivery/assignments', views.DeliveryAssignmentViewSet, basename='delivery-assignment')

urlpatterns = [
    path('', include(router.urls)),
    path('orders/<uuid:order_id>/tracking/', views.OrderTrackingView.as_view(), name='order-tracking'),
]
