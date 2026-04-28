from rest_framework import serializers
from .models import Shop, ShopProduct, ShopOrder


class ShopSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source='owner.full_name', read_only=True)
    latitude = serializers.SerializerMethodField()
    longitude = serializers.SerializerMethodField()

    class Meta:
        model = Shop
        fields = [
            'id', 'name', 'slug', 'description', 'logo', 'banner', 'shop_type',
            'address', 'city', 'postal_code', 'latitude', 'longitude',
            'phone', 'website', 'opening_hours', 'is_active',
            'average_rating', 'total_ratings', 'owner_name',
        ]
        read_only_fields = ['id', 'slug', 'average_rating', 'total_ratings', 'owner_name']

    def get_latitude(self, obj):
        return obj.location.y if obj.location else None

    def get_longitude(self, obj):
        return obj.location.x if obj.location else None


class ShopProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShopProduct
        fields = [
            'id', 'name', 'slug', 'description', 'price', 'unit',
            'stock_quantity', 'image', 'category', 'allergens',
            'dietary_labels', 'is_available',
        ]
        read_only_fields = ['id', 'slug']
