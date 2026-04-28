import uuid
from django.db import models
from core.models import TimeStampedModel


class NotificationType(models.TextChoices):
    ORDER_PLACED = 'order_placed', 'Commande passée'
    ORDER_CONFIRMED = 'order_confirmed', 'Commande confirmée'
    ORDER_PREPARING = 'order_preparing', 'En préparation'
    ORDER_READY = 'order_ready', 'Commande prête'
    ORDER_PICKED_UP = 'order_picked_up', 'En cours de livraison'
    ORDER_DELIVERED = 'order_delivered', 'Commande livrée'
    ORDER_CANCELLED = 'order_cancelled', 'Commande annulée'
    DELIVERY_ASSIGNED = 'delivery_assigned', 'Livraison assignée'
    PAYMENT_SUCCEEDED = 'payment_succeeded', 'Paiement réussi'
    PAYMENT_FAILED = 'payment_failed', 'Paiement échoué'
    NEW_REVIEW = 'new_review', 'Nouvel avis'
    NEW_MESSAGE = 'new_message', 'Nouveau message'
    PROMO_CODE = 'promo_code', 'Code promo'
    SYSTEM = 'system', 'Système'


class Notification(TimeStampedModel):
    """In-app + push notifications."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=30, choices=NotificationType.choices)
    title = models.CharField(max_length=200)
    body = models.TextField()
    data = models.JSONField(default=dict, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    # Push result
    push_sent = models.BooleanField(default=False)
    push_error = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read']),
        ]

    def __str__(self):
        return f"{self.notification_type} → {self.user.email}"
