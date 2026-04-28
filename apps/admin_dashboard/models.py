import uuid
from django.db import models
from core.models import TimeStampedModel


class AuditLog(TimeStampedModel):
    """
    Write-operation audit trail. Written by core.middleware.AuditLogMiddleware.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        'accounts.User', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='audit_logs'
    )
    method = models.CharField(max_length=10)
    path = models.CharField(max_length=500)
    status_code = models.PositiveSmallIntegerField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    request_body = models.TextField(blank=True, default='')
    response_body = models.TextField(blank=True, default='')
    duration_ms = models.FloatField(null=True, blank=True)

    class Meta:
        db_table = 'audit_logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['path']),
        ]

    def __str__(self):
        return f"{self.method} {self.path} [{self.status_code}] by {self.user_id}"


class Dispute(TimeStampedModel):
    """User-reported disputes for orders."""
    class DisputeStatus(models.TextChoices):
        OPEN = 'open', 'Ouvert'
        UNDER_REVIEW = 'under_review', 'En cours d\'examen'
        RESOLVED = 'resolved', 'Résolu'
        CLOSED = 'closed', 'Fermé'

    class DisputeReason(models.TextChoices):
        NOT_RECEIVED = 'not_received', 'Non reçu'
        WRONG_ITEM = 'wrong_item', 'Mauvais article'
        QUALITY = 'quality', 'Qualité insuffisante'
        OVERCHARGED = 'overcharged', 'Surfacturation'
        OTHER = 'other', 'Autre'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey('orders.Order', on_delete=models.CASCADE, related_name='disputes')
    reporter = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='reported_disputes')
    reason = models.CharField(max_length=20, choices=DisputeReason.choices)
    description = models.TextField()
    status = models.CharField(max_length=15, choices=DisputeStatus.choices, default=DisputeStatus.OPEN)
    assigned_to = models.ForeignKey(
        'accounts.User', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='assigned_disputes',
        limit_choices_to={'role': 'admin'}
    )
    resolution_notes = models.TextField(blank=True, default='')
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'disputes'
        ordering = ['-created_at']

    def __str__(self):
        return f"Dispute {self.id} — {self.reason} [{self.status}]"
