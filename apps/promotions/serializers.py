from rest_framework import serializers
from apps.promotions.models import PromoCode, LoyaltyAccount, LoyaltyTransaction


class PromoCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = PromoCode
        fields = [
            'id', 'code', 'description', 'discount_type', 'discount_value',
            'min_order_amount', 'max_discount_amount', 'valid_from', 'valid_until',
            'is_active', 'max_uses', 'max_uses_per_user', 'total_uses',
        ]
        read_only_fields = ['id', 'total_uses']


class ValidatePromoCodeSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=50)
    order_amount = serializers.DecimalField(max_digits=10, decimal_places=2)


class LoyaltyTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoyaltyTransaction
        fields = ['id', 'transaction_type', 'points', 'description', 'order', 'expires_at', 'created_at']
        read_only_fields = fields


class LoyaltyAccountSerializer(serializers.ModelSerializer):
    transactions = LoyaltyTransactionSerializer(many=True, read_only=True)

    class Meta:
        model = LoyaltyAccount
        fields = ['id', 'balance', 'lifetime_earned', 'transactions']
        read_only_fields = fields
