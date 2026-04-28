from rest_framework import serializers
from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    order_reference = serializers.CharField(source='order.reference', read_only=True)

    class Meta:
        model = Payment
        fields = [
            'id', 'order', 'order_reference', 'amount', 'currency', 'status',
            'seller_amount', 'refunded_amount', 'refund_reason', 'refunded_at',
            'failure_message', 'created_at',
        ]
        read_only_fields = fields


class CreatePaymentIntentSerializer(serializers.Serializer):
    order_id = serializers.UUIDField()


class RefundSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=500)


class StripeConnectSerializer(serializers.Serializer):
    pass
