from rest_framework import serializers
from .models import DeliveryAssignment, DeliveryTracking


class DeliveryTrackingSerializer(serializers.ModelSerializer):
    latitude = serializers.SerializerMethodField()
    longitude = serializers.SerializerMethodField()

    class Meta:
        model = DeliveryTracking
        fields = ['id', 'latitude', 'longitude', 'speed_kmh', 'heading_degrees', 'accuracy_meters', 'created_at']

    def get_latitude(self, obj):
        return obj.location.y if obj.location else None

    def get_longitude(self, obj):
        return obj.location.x if obj.location else None


class DeliveryAssignmentSerializer(serializers.ModelSerializer):
    order_reference = serializers.CharField(source='order.reference', read_only=True)
    delivery_person_name = serializers.CharField(source='delivery_person.full_name', read_only=True)
    latest_location = serializers.SerializerMethodField()

    class Meta:
        model = DeliveryAssignment
        fields = [
            'id', 'order', 'order_reference', 'delivery_person_name', 'status',
            'assigned_at', 'accepted_at', 'pickup_at', 'delivered_at',
            'estimated_pickup_time', 'estimated_delivery_time',
            'delivery_fee', 'tip_amount', 'rejection_reason',
            'latest_location',
        ]
        read_only_fields = fields

    def get_latest_location(self, obj):
        try:
            latest = obj.tracking_points.latest()
            return DeliveryTrackingSerializer(latest).data
        except DeliveryTracking.DoesNotExist:
            return None


class UpdateLocationSerializer(serializers.Serializer):
    latitude = serializers.FloatField()
    longitude = serializers.FloatField()
    speed_kmh = serializers.FloatField(required=False, allow_null=True)
    heading = serializers.FloatField(required=False, allow_null=True)
    accuracy = serializers.FloatField(required=False, allow_null=True)


class ToggleAvailabilitySerializer(serializers.Serializer):
    is_available = serializers.BooleanField()
