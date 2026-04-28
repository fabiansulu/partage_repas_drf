from drf_spectacular.utils import extend_schema
from rest_framework import viewsets, permissions
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend

from core.permissions import IsShopOwner, IsOwnerOrAdmin
from core.utils import unique_slugify
from .models import Shop, ShopProduct
from .serializers import ShopSerializer, ShopProductSerializer


@extend_schema(tags=['shops'])
class ShopViewSet(viewsets.ModelViewSet):
    serializer_class = ShopSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['name', 'description', 'city']
    filterset_fields = ['shop_type', 'is_active', 'city']
    ordering_fields = ['average_rating', 'name', 'created_at']

    def get_queryset(self):
        return Shop.objects.filter(is_active=True).select_related('owner')

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.AllowAny()]
        if self.action == 'create':
            return [permissions.IsAuthenticated(), IsShopOwner()]
        return [permissions.IsAuthenticated(), IsOwnerOrAdmin()]

    def perform_create(self, serializer):
        from django.contrib.gis.geos import Point
        lat = self.request.data.get('latitude')
        lng = self.request.data.get('longitude')
        location = Point(float(lng), float(lat), srid=4326) if lat and lng else None
        slug = unique_slugify(Shop, serializer.validated_data['name'])
        serializer.save(owner=self.request.user, slug=slug, location=location)


@extend_schema(tags=['shops'])
class ShopProductViewSet(viewsets.ModelViewSet):
    serializer_class = ShopProductSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter]
    search_fields = ['name', 'description', 'category']
    filterset_fields = ['is_available', 'category']

    def get_queryset(self):
        return ShopProduct.objects.filter(shop_id=self.kwargs['shop_pk'], is_available=True)

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated(), IsShopOwner()]

    def perform_create(self, serializer):
        shop = Shop.objects.get(pk=self.kwargs['shop_pk'], owner=self.request.user)
        slug = unique_slugify(ShopProduct, serializer.validated_data['name'], slug_field='slug')
        serializer.save(shop=shop, slug=slug)
