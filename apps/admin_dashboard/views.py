from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.admin_dashboard.models import AuditLog, Dispute
from apps.admin_dashboard.serializers import (
    AuditLogSerializer,
    CreateDisputeSerializer,
    DisputeSerializer,
    KPISerializer,
)
from apps.orders.models import Order
from apps.orders.constants import OrderStatus
from apps.accounts.constants import UserRole
from apps.accounts.models import DeliveryProfile
from core.pagination import StandardResultsSetPagination
from core.permissions import IsAdmin

User = get_user_model()


class KPIDashboardView(APIView):
    """GET /admin/kpis/?period=7d|30d|today — aggregate platform metrics."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        period = request.query_params.get('period', '7d')
        days_map = {'today': 1, '7d': 7, '30d': 30}
        days = days_map.get(period, 7)
        since = timezone.now() - timedelta(days=days)

        orders_qs = Order.objects.filter(created_at__gte=since)
        agg = orders_qs.aggregate(
            total_orders=Count('id'),
            total_revenue=Sum('total_amount'),
            platform_fees=Sum('platform_fee'),
        )

        data = {
            'period': period,
            'total_orders': agg['total_orders'] or 0,
            'total_revenue': agg['total_revenue'] or Decimal('0'),
            'platform_fees': agg['platform_fees'] or Decimal('0'),
            'new_users': User.objects.filter(created_at__gte=since).count(),
            'new_sellers': User.objects.filter(created_at__gte=since, role=UserRole.SELLER).count(),
            'active_delivery_persons': DeliveryProfile.objects.filter(is_available=True).count(),
            'open_disputes': Dispute.objects.filter(status='open').count(),
        }
        serializer = KPISerializer(data)
        return Response(serializer.data)


class AuditLogListView(generics.ListAPIView):
    """GET /admin/audit-logs/ — paginated audit log (admins only)."""
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        qs = AuditLog.objects.all()
        user_id = self.request.query_params.get('user_id')
        if user_id:
            qs = qs.filter(user_id=user_id)
        return qs


class DisputeListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CreateDisputeSerializer
        return DisputeSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == UserRole.ADMIN:
            return Dispute.objects.all().select_related('reporter', 'assigned_to').order_by('-created_at')
        return Dispute.objects.filter(reporter=user).order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(reporter=self.request.user)


class DisputeDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = DisputeSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == UserRole.ADMIN:
            return Dispute.objects.all()
        return Dispute.objects.filter(reporter=user)
