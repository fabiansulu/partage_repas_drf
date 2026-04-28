from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers as nested_routers
from . import views

router = DefaultRouter()
router.register('shops', views.ShopViewSet, basename='shop')

shops_router = nested_routers.NestedDefaultRouter(router, 'shops', lookup='shop')
shops_router.register('products', views.ShopProductViewSet, basename='shop-product')

urlpatterns = [
    path('', include(router.urls)),
    path('', include(shops_router.urls)),
]
