import uuid
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from core.models import TimeStampedModel


class ReviewTarget(models.TextChoices):
    MEAL = 'meal', 'Repas'
    SELLER = 'seller', 'Vendeur'
    DELIVERY = 'delivery', 'Livreur'
    SHOP = 'shop', 'Magasin'


class Review(TimeStampedModel):
    """
    Unified review for meals, sellers, delivery persons, or shops.
    Buyer can only review after a completed order.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reviewer = models.ForeignKey(
        'accounts.User', on_delete=models.CASCADE, related_name='reviews_given'
    )
    order = models.ForeignKey('orders.Order', on_delete=models.CASCADE, related_name='reviews', null=True, blank=True)
    target = models.CharField(max_length=20, choices=ReviewTarget.choices)

    # Polymorphic targets (only one should be set)
    meal = models.ForeignKey('meals.Meal', on_delete=models.CASCADE, null=True, blank=True, related_name='reviews')
    reviewed_user = models.ForeignKey(
        'accounts.User', on_delete=models.CASCADE, null=True, blank=True, related_name='reviews_received'
    )
    shop = models.ForeignKey('shops.Shop', on_delete=models.CASCADE, null=True, blank=True, related_name='reviews')

    # Rating
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(blank=True, default='')
    is_visible = models.BooleanField(default=True)

    # Seller response
    seller_response = models.TextField(blank=True, default='')
    seller_responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'reviews'
        indexes = [
            models.Index(fields=['target', 'meal']),
            models.Index(fields=['target', 'reviewed_user']),
            models.Index(fields=['rating']),
        ]
        unique_together = ['reviewer', 'order', 'target']

    def __str__(self):
        return f"Review by {self.reviewer.email} ({self.rating}/5)"
