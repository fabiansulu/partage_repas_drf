import uuid
from django.db import models
from core.models import TimeStampedModel


class PaymentStatus(models.TextChoices):
    PENDING = 'pending', 'En attente'
    PROCESSING = 'processing', 'En cours'
    SUCCEEDED = 'succeeded', 'Réussi'
    FAILED = 'failed', 'Échoué'
    CANCELLED = 'cancelled', 'Annulé'
    REFUNDED = 'refunded', 'Remboursé'
    PARTIALLY_REFUNDED = 'partially_refunded', 'Partiellement remboursé'


class Payment(TimeStampedModel):
    """Stripe payment intent for an order."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.OneToOneField('orders.Order', on_delete=models.PROTECT, related_name='payment')
    buyer = models.ForeignKey('accounts.User', on_delete=models.PROTECT, related_name='payments')

    # Stripe
    stripe_payment_intent_id = models.CharField(max_length=100, unique=True, db_index=True)
    stripe_client_secret = models.CharField(max_length=200)  # For frontend
    stripe_charge_id = models.CharField(max_length=100, blank=True, default='')

    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='eur')
    status = models.CharField(max_length=30, choices=PaymentStatus.choices, default=PaymentStatus.PENDING)

    # Transfer to seller (Stripe Connect)
    seller_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    stripe_transfer_id = models.CharField(max_length=100, blank=True, default='')
    transfer_completed_at = models.DateTimeField(null=True, blank=True)

    # Refund
    refunded_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    stripe_refund_id = models.CharField(max_length=100, blank=True, default='')
    refunded_at = models.DateTimeField(null=True, blank=True)
    refund_reason = models.TextField(blank=True, default='')

    # Metadata
    metadata = models.JSONField(default=dict, blank=True)
    failure_message = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'payments'
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['buyer', 'status']),
        ]

    def __str__(self):
        return f"Payment {self.stripe_payment_intent_id} ({self.status})"


class StripeWebhookEvent(TimeStampedModel):
    """Idempotent log of processed Stripe webhook events."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    stripe_event_id = models.CharField(max_length=100, unique=True, db_index=True)
    event_type = models.CharField(max_length=100)
    processed = models.BooleanField(default=False)
    payload = models.JSONField(default=dict)
    error = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'stripe_webhook_events'
