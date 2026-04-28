from rest_framework import serializers
from .models import Meal, MealImage, Category, Favorite, WeeklySubscription
from .constants import MealStatus


class CategorySerializer(serializers.ModelSerializer):
    subcategories = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'icon', 'image', 'parent', 'subcategories']

    def get_subcategories(self, obj):
        if obj.subcategories.exists():
            return CategorySerializer(obj.subcategories.filter(is_active=True), many=True).data
        return []


class MealImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = MealImage
        fields = ['id', 'image', 'caption', 'order', 'is_primary']
        read_only_fields = ['id']


class MealListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views."""
    primary_image = serializers.SerializerMethodField()
    seller_name = serializers.CharField(source='seller.full_name', read_only=True)
    seller_id = serializers.UUIDField(source='seller.id', read_only=True)
    seller_avatar = serializers.ImageField(source='seller.avatar', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    effective_price = serializers.DecimalField(max_digits=8, decimal_places=2, read_only=True)
    is_favorited = serializers.SerializerMethodField()
    distance_km = serializers.SerializerMethodField()

    class Meta:
        model = Meal
        fields = [
            'id', 'name', 'slug', 'description', 'price', 'effective_price',
            'preparation_time', 'status', 'available_quantity',
            'category_name', 'seller_name', 'seller_id', 'seller_avatar',
            'primary_image', 'dietary_labels', 'allergens',
            'average_rating', 'total_ratings', 'total_orders',
            'is_last_minute', 'last_minute_discount_percent', 'last_minute_expires_at',
            'is_solidarity', 'solidarity_price',
            'is_favorited', 'distance_km', 'created_at',
        ]

    def get_primary_image(self, obj):
        img = obj.images.filter(is_primary=True).first() or obj.images.first()
        return img.image.url if img else None

    def get_is_favorited(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Favorite.objects.filter(user=request.user, meal=obj).exists()
        return False

    def get_distance_km(self, obj):
        if hasattr(obj, 'distance') and obj.distance is not None:
            return round(obj.distance.km, 2)
        return None


class MealDetailSerializer(MealListSerializer):
    """Full serializer for detail views."""
    images = MealImageSerializer(many=True, read_only=True)

    class Meta(MealListSerializer.Meta):
        fields = MealListSerializer.Meta.fields + [
            'images', 'ingredients', 'calories', 'proteins', 'carbohydrates', 'fats',
            'available_from', 'available_until', 'available_days',
            'solidarity_quantity',
        ]


class MealCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating meals (seller only)."""

    class Meta:
        model = Meal
        fields = [
            'name', 'description', 'ingredients', 'price', 'category',
            'preparation_time', 'status', 'available_quantity',
            'available_from', 'available_until', 'available_days',
            'allergens', 'dietary_labels',
            'calories', 'proteins', 'carbohydrates', 'fats',
            'is_solidarity', 'solidarity_price', 'solidarity_quantity',
        ]

    def validate_allergens(self, value):
        from .constants import AllergenType
        valid = {a.value for a in AllergenType}
        for allergen in value:
            if allergen not in valid:
                raise serializers.ValidationError(f"Allergène invalide: {allergen}")
        return value

    def validate_dietary_labels(self, value):
        from .constants import DietaryLabel
        valid = {d.value for d in DietaryLabel}
        for label in value:
            if label not in valid:
                raise serializers.ValidationError(f"Label alimentaire invalide: {label}")
        return value

    def create(self, validated_data):
        from core.utils import unique_slugify
        validated_data['seller'] = self.context['request'].user
        validated_data['slug'] = unique_slugify(Meal, validated_data['name'])
        # Copy seller location to meal
        seller = validated_data['seller']
        if seller.location:
            validated_data['location'] = seller.location
        return super().create(validated_data)


class FavoriteSerializer(serializers.ModelSerializer):
    meal = MealListSerializer(read_only=True)

    class Meta:
        model = Favorite
        fields = ['id', 'meal', 'created_at']
        read_only_fields = ['id', 'created_at']


class WeeklySubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WeeklySubscription
        fields = [
            'id', 'seller', 'meals', 'delivery_days', 'delivery_address',
            'is_active', 'price_per_week', 'starts_at', 'ends_at', 'auto_renew',
        ]
        read_only_fields = ['id', 'buyer']

    def create(self, validated_data):
        validated_data['buyer'] = self.context['request'].user
        return super().create(validated_data)
