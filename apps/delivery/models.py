import uuid
from django.contrib.gis.db import models as gis_models
from django.db import models
from core.models import TimeStampedModel


class DeliveryStatus(models.TextChoices):
    PENDING = 'pending', 'En attente'
    ASSIGNED = 'assigned', 'Assignée'
    ACCEPTED = 'accepted', 'Acceptée'
    REJECTED = 'rejected', 'Refusée'
    EN_ROUTE_PICKUP = 'en_route_pickup', 'En route pour récupérer'
    PICKED_UP = 'picked_up', 'Repas récupéré'
    EN_ROUTE_DELIVERY = 'en_route_delivery', 'En route pour livrer'
    DELIVERED = 'delivered', 'Livrée'
    FAILED = 'failed', 'Échec livraison'


class DeliveryAssignment(TimeStampedModel):
    """Links an order to a delivery person."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.OneToOneField('orders.Order', on_delete=models.CASCADE, related_name='delivery_assignment')
    delivery_person = models.ForeignKey(
        'accounts.User', on_delete=models.PROTECT, related_name='delivery_assignments',
        limit_choices_to={'role': 'delivery'}
    )
    status = models.CharField(max_length=30, choices=DeliveryStatus.choices, default=DeliveryStatus.PENDING)

    # Assignment info
    assigned_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True, default='')

    # Timing
    pickup_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    estimated_pickup_time = models.DateTimeField(null=True, blank=True)
    estimated_delivery_time = models.DateTimeField(null=True, blank=True)

    # Earnings
    delivery_fee = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)
    tip_amount = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)

    class Meta:
        db_table = 'delivery_assignments'
        indexes = [
            models.Index(fields=['delivery_person', 'status']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"Delivery {self.id} → {self.order.reference}"


class DeliveryTracking(TimeStampedModel):
    """Real-time GPS tracking points for a delivery."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assignment = models.ForeignKey(
        DeliveryAssignment, on_delete=models.CASCADE, related_name='tracking_points'
    )
    location = gis_models.PointField(geography=True)
    speed_kmh = models.FloatField(null=True, blank=True)
    heading_degrees = models.FloatField(null=True, blank=True)
    accuracy_meters = models.FloatField(null=True, blank=True)

    class Meta:
        db_table = 'delivery_tracking'
        ordering = ['-created_at']
        get_latest_by = 'created_at'

    def __str__(self):
        return f"Track {self.assignment.id} @ {self.created_at}"
