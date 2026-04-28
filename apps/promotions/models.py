import uuid
from django.db import models
from django.utils import timezone
from core.models import TimeStampedModel


class DiscountType(models.TextChoices):
    PERCENTAGE = 'percentage', 'Pourcentage'
    FIXED = 'fixed', 'Montant fixe'


class PromoCode(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=255, blank=True)
    discount_type = models.CharField(max_length=15, choices=DiscountType.choices)
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    min_order_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_discount_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    # Validity
    valid_from = models.DateTimeField(default=timezone.now)
    valid_until = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    # Usage limits
    max_uses = models.PositiveIntegerField(null=True, blank=True, help_text='null = unlimited')
    max_uses_per_user = models.PositiveIntegerField(default=1)
    total_uses = models.PositiveIntegerField(default=0)

    # Optional restriction to a specific seller
    seller = models.ForeignKey(
        'accounts.User', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='promo_codes',
        limit_choices_to={'role': 'seller'}
    )

    class Meta:
        db_table = 'promo_codes'

    def __str__(self):
        return self.code

    @property
    def is_valid(self):
        now = timezone.now()
        if not self.is_active:
            return False
        if self.valid_until and now > self.valid_until:
            return False
        if self.max_uses and self.total_uses >= self.max_uses:
            return False
        return True


class PromoUsage(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    promo_code = models.ForeignKey(PromoCode, on_delete=models.CASCADE, related_name='usages')
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='promo_usages')
    order = models.ForeignKey('orders.Order', on_delete=models.CASCADE, related_name='promo_usages')
    discount_applied = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = 'promo_usages'
        unique_together = ('promo_code', 'order')


class LoyaltyAccount(TimeStampedModel):
    """One loyalty account per user."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField('accounts.User', on_delete=models.CASCADE, related_name='loyalty_account')
    balance = models.PositiveIntegerField(default=0, help_text='Points balance')
    lifetime_earned = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'loyalty_accounts'

    def __str__(self):
        return f"{self.user.email} — {self.balance} pts"


class TransactionType(models.TextChoices):
    EARN = 'earn', 'Gain'
    REDEEM = 'redeem', 'Utilisation'
    EXPIRE = 'expire', 'Expiration'
    REFUND = 'refund', 'Remboursement'


class LoyaltyTransaction(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(LoyaltyAccount, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=10, choices=TransactionType.choices)
    points = models.IntegerField()   # positive = earn/refund, negative = redeem/expire
    description = models.CharField(max_length=255, blank=True)
    order = models.ForeignKey('orders.Order', null=True, blank=True, on_delete=models.SET_NULL)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'loyalty_transactions'
        ordering = ['-created_at']
