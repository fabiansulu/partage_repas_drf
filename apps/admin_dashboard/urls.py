from django.urls import path
from apps.admin_dashboard.views import (
    AuditLogListView,
    DisputeDetailView,
    DisputeListCreateView,
    KPIDashboardView,
)

urlpatterns = [
    path('admin/kpis/', KPIDashboardView.as_view(), name='admin-kpis'),
    path('admin/audit-logs/', AuditLogListView.as_view(), name='admin-audit-logs'),
    path('admin/disputes/', DisputeListCreateView.as_view(), name='dispute-list'),
    path('admin/disputes/<uuid:pk>/', DisputeDetailView.as_view(), name='dispute-detail'),
]
