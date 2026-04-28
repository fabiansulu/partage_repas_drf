from rest_framework import serializers
from apps.admin_dashboard.models import AuditLog, Dispute


class AuditLogSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            'id', 'user_email', 'method', 'path', 'status_code',
            'ip_address', 'duration_ms', 'created_at',
        ]
        read_only_fields = fields


class DisputeSerializer(serializers.ModelSerializer):
    reporter_email = serializers.EmailField(source='reporter.email', read_only=True)
    assigned_to_email = serializers.EmailField(source='assigned_to.email', read_only=True)

    class Meta:
        model = Dispute
        fields = [
            'id', 'order', 'reporter_email', 'reason', 'description',
            'status', 'assigned_to', 'assigned_to_email', 'resolution_notes',
            'resolved_at', 'created_at',
        ]
        read_only_fields = ['id', 'reporter_email', 'assigned_to_email', 'created_at']


class CreateDisputeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dispute
        fields = ['order', 'reason', 'description']


class KPISerializer(serializers.Serializer):
    """Return value shape for the dashboard KPI endpoint."""
    period = serializers.CharField()
    total_orders = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=14, decimal_places=2)
    platform_fees = serializers.DecimalField(max_digits=14, decimal_places=2)
    new_users = serializers.IntegerField()
    new_sellers = serializers.IntegerField()
    active_delivery_persons = serializers.IntegerField()
    open_disputes = serializers.IntegerField()
