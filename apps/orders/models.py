import uuid
from django.contrib.gis.db import models as gis_models
from django.db import models
from django.core.validators import MinValueValidator
from core.models import TimeStampedModel
from .constants import OrderStatus, OrderType


class Cart(TimeStampedModel):
    """Temporary cart before checkout."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    buyer = models.OneToOneField('accounts.User', on_delete=models.CASCADE, related_name='cart')
    # A cart can only contain items from one seller at a time
    seller = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True,
                               related_name='carts_as_seller')

    class Meta:
        db_table = 'carts'

    @property
    def total(self):
        return sum(item.subtotal for item in self.items.all())

    @property
    def items_count(self):
        return self.items.aggregate(total=models.Sum('quantity'))['total'] or 0


class CartItem(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    meal = models.ForeignKey('meals.Meal', on_delete=models.CASCADE)
    quantity = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)  # Captured at time of adding
    special_instructions = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'cart_items'
        unique_together = ['cart', 'meal']

    @property
    def subtotal(self):
        return self.unit_price * self.quantity


class Order(TimeStampedModel):
    """A confirmed order."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference = models.CharField(max_length=30, unique=True, db_index=True)

    buyer = models.ForeignKey('accounts.User', on_delete=models.PROTECT, related_name='orders_as_buyer')
    seller = models.ForeignKey('accounts.User', on_delete=models.PROTECT, related_name='orders_as_seller')

    status = models.CharField(max_length=20, choices=OrderStatus.choices, default=OrderStatus.PENDING, db_index=True)
    order_type = models.CharField(max_length=20, choices=OrderType.choices, default=OrderType.DELIVERY)

    # Pricing
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_fee = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)
    platform_fee = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)
    discount_amount = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)
    total = models.DecimalField(max_digits=10, decimal_places=2)

    # Promo
    promo_code = models.ForeignKey(
        'promotions.PromoCode', on_delete=models.SET_NULL, null=True, blank=True
    )

    # Delivery
    delivery_address = models.ForeignKey(
        'accounts.UserAddress', on_delete=models.SET_NULL, null=True, blank=True
    )
    delivery_location = gis_models.PointField(geography=True, null=True, blank=True)
    delivery_instructions = models.TextField(blank=True, default='')
    estimated_delivery_time = models.DateTimeField(null=True, blank=True)

    # Cancellation
    cancelled_by = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='cancelled_orders'
    )
    cancellation_reason = models.TextField(blank=True, default='')
    cancelled_at = models.DateTimeField(null=True, blank=True)

    # Status timestamps
    confirmed_at = models.DateTimeField(null=True, blank=True)
    preparing_at = models.DateTimeField(null=True, blank=True)
    ready_at = models.DateTimeField(null=True, blank=True)
    picked_up_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'orders'
        indexes = [
            models.Index(fields=['buyer', 'status']),
            models.Index(fields=['seller', 'status']),
            models.Index(fields=['status', 'created_at']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"Order {self.reference} ({self.status})"


class OrderItem(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    meal = models.ForeignKey('meals.Meal', on_delete=models.PROTECT)
    meal_name = models.CharField(max_length=200)  # Snapshot
    quantity = models.PositiveSmallIntegerField()
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)  # Snapshot
    special_instructions = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'order_items'

    @property
    def subtotal(self):
        return self.unit_price * self.quantity


class OrderStatusHistory(TimeStampedModel):
    """Full audit trail of order status changes."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='status_history')
    from_status = models.CharField(max_length=20, choices=OrderStatus.choices, null=True, blank=True)
    to_status = models.CharField(max_length=20, choices=OrderStatus.choices)
    changed_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True)
    note = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'order_status_history'
        ordering = ['created_at']
