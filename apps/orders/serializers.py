from rest_framework import serializers
from .models import Cart, CartItem, Order, OrderItem, OrderStatusHistory
from apps.meals.serializers import MealListSerializer
from apps.accounts.serializers import UserProfileSerializer, UserAddressSerializer


class CartItemSerializer(serializers.ModelSerializer):
    meal = MealListSerializer(read_only=True)
    meal_id = serializers.UUIDField(write_only=True)
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = CartItem
        fields = ['id', 'meal', 'meal_id', 'quantity', 'unit_price', 'subtotal', 'special_instructions']
        read_only_fields = ['id', 'unit_price', 'subtotal']


class AddToCartSerializer(serializers.Serializer):
    meal_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1, max_value=20)
    special_instructions = serializers.CharField(required=False, allow_blank=True, max_length=500)


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    items_count = serializers.IntegerField(read_only=True)
    seller_name = serializers.CharField(source='seller.full_name', read_only=True, allow_null=True)

    class Meta:
        model = Cart
        fields = ['id', 'items', 'total', 'items_count', 'seller_name', 'updated_at']


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ['id', 'meal', 'meal_name', 'quantity', 'unit_price', 'subtotal', 'special_instructions']


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    changed_by_name = serializers.CharField(source='changed_by.full_name', read_only=True, allow_null=True)

    class Meta:
        model = OrderStatusHistory
        fields = ['id', 'from_status', 'to_status', 'changed_by_name', 'note', 'created_at']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    buyer_name = serializers.CharField(source='buyer.full_name', read_only=True)
    seller_name = serializers.CharField(source='seller.full_name', read_only=True)
    seller_id = serializers.UUIDField(source='seller.id', read_only=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)
    delivery_address_detail = UserAddressSerializer(source='delivery_address', read_only=True)
    promo_code_label = serializers.CharField(source='promo_code.code', read_only=True, allow_null=True)

    class Meta:
        model = Order
        fields = [
            'id', 'reference', 'status', 'order_type',
            'buyer_name', 'seller_name', 'seller_id',
            'items',
            'subtotal', 'delivery_fee', 'platform_fee', 'discount_amount', 'total',
            'promo_code_label',
            'delivery_address_detail', 'delivery_instructions', 'estimated_delivery_time',
            'cancellation_reason', 'cancelled_at',
            'confirmed_at', 'preparing_at', 'ready_at', 'picked_up_at', 'delivered_at',
            'status_history',
            'created_at', 'updated_at',
        ]
        read_only_fields = fields


class CreateOrderSerializer(serializers.Serializer):
    delivery_address_id = serializers.UUIDField(required=False, allow_null=True)
    order_type = serializers.ChoiceField(
        choices=[('delivery', 'Livraison'), ('pickup', 'Retrait')],
        default='delivery'
    )
    promo_code = serializers.CharField(required=False, allow_blank=True)
    delivery_instructions = serializers.CharField(required=False, allow_blank=True, max_length=500)


class UpdateOrderStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[
        ('confirmed', 'Confirmée'),
        ('preparing', 'En préparation'),
        ('ready', 'Prête'),
        ('picked_up', 'En cours de livraison'),
        ('delivered', 'Livrée'),
        ('cancelled', 'Annulée'),
    ])
    note = serializers.CharField(required=False, allow_blank=True)
