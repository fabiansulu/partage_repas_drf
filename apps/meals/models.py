import uuid
from django.contrib.gis.db import models as gis_models
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from core.models import SoftDeleteModel, TimeStampedModel
from .constants import MealStatus, AllergenType, DietaryLabel


class Category(TimeStampedModel):
    """Meal categories (hierarchical)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True, default='')
    icon = models.CharField(max_length=50, blank=True, default='')  # Emoji or icon name
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    parent = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name='subcategories'
    )
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'meal_categories'
        ordering = ['order', 'name']
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name


class Meal(SoftDeleteModel):
    """
    A meal listed by a seller.
    Supports last-minute deals, solidarity meals.
    """
    seller = models.ForeignKey(
        'accounts.User', on_delete=models.CASCADE, related_name='meals',
        limit_choices_to={'role': 'seller'}
    )
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='meals')

    # Core info
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, db_index=True)
    description = models.TextField()
    ingredients = models.TextField(blank=True, default='')

    # Pricing
    price = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(0.50)])
    preparation_time = models.PositiveSmallIntegerField(help_text="Minutes", default=30)

    # Availability
    status = models.CharField(max_length=20, choices=MealStatus.choices, default=MealStatus.DRAFT, db_index=True)
    available_quantity = models.PositiveIntegerField(default=1)
    available_from = models.TimeField(null=True, blank=True)
    available_until = models.TimeField(null=True, blank=True)
    available_days = models.JSONField(default=list, blank=True)  # [0,1,2,3,4] = Mon-Fri

    # Dietary / Allergens
    allergens = models.JSONField(default=list, blank=True)
    dietary_labels = models.JSONField(default=list, blank=True)

    # Nutritional info (per 100g)
    calories = models.PositiveSmallIntegerField(null=True, blank=True)
    proteins = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    carbohydrates = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    fats = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    # Location (denormalized from seller for geo queries)
    location = gis_models.PointField(geography=True, null=True, blank=True)

    # Ratings (denormalized)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    total_ratings = models.PositiveIntegerField(default=0)
    total_orders = models.PositiveIntegerField(default=0)

    # === FEATURE: Last Minute Deal ===
    is_last_minute = models.BooleanField(default=False, db_index=True)
    last_minute_original_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    last_minute_discount_percent = models.PositiveSmallIntegerField(default=0)
    last_minute_expires_at = models.DateTimeField(null=True, blank=True)

    # === FEATURE: Solidarity Meal ===
    is_solidarity = models.BooleanField(default=False, db_index=True)
    solidarity_price = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True,
        help_text="Prix solidaire réduit ou gratuit"
    )
    solidarity_quantity = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = 'meals'
        indexes = [
            models.Index(fields=['seller', 'status']),
            models.Index(fields=['category', 'status']),
            models.Index(fields=['is_last_minute', 'status']),
            models.Index(fields=['is_solidarity', 'status']),
            models.Index(fields=['price']),
        ]

    def __str__(self):
        return f"{self.name} by {self.seller.full_name}"

    @property
    def effective_price(self):
        """Return the current effective price (considering last-minute discount)."""
        if self.is_last_minute and self.last_minute_discount_percent > 0:
            discount = self.price * (self.last_minute_discount_percent / 100)
            return (self.price - discount).quantize(self.price)
        return self.price

    @property
    def is_available(self) -> bool:
        return self.status == MealStatus.ACTIVE and self.available_quantity > 0


class MealImage(TimeStampedModel):
    """Up to 5 images per meal."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    meal = models.ForeignKey(Meal, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='meals/')
    caption = models.CharField(max_length=200, blank=True, default='')
    order = models.PositiveSmallIntegerField(default=0)
    is_primary = models.BooleanField(default=False)

    class Meta:
        db_table = 'meal_images'
        ordering = ['order']
        constraints = [
            models.UniqueConstraint(fields=['meal', 'is_primary'], condition=models.Q(is_primary=True), name='unique_primary_image')
        ]

    def save(self, *args, **kwargs):
        # Check max 5 images
        if not self.pk and MealImage.objects.filter(meal=self.meal).count() >= 5:
            raise ValueError("Un repas ne peut avoir que 5 images maximum.")
        super().save(*args, **kwargs)


class Favorite(TimeStampedModel):
    """User favorite meals."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='favorites')
    meal = models.ForeignKey(Meal, on_delete=models.CASCADE, related_name='favorited_by')

    class Meta:
        db_table = 'favorites'
        unique_together = ['user', 'meal']

    def __str__(self):
        return f"{self.user.email} ♥ {self.meal.name}"


class WeeklySubscription(TimeStampedModel):
    """
    FEATURE: Weekly menu subscription.
    A buyer subscribes to a seller's weekly meal plan.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    buyer = models.ForeignKey(
        'accounts.User', on_delete=models.CASCADE, related_name='subscriptions',
        limit_choices_to={'role': 'buyer'}
    )
    seller = models.ForeignKey(
        'accounts.User', on_delete=models.CASCADE, related_name='subscription_plans',
        limit_choices_to={'role': 'seller'}
    )
    meals = models.ManyToManyField(Meal, related_name='subscriptions', blank=True)
    delivery_days = models.JSONField(default=list)  # [0, 2, 4] = Mon, Wed, Fri
    delivery_address = models.ForeignKey(
        'accounts.UserAddress', on_delete=models.SET_NULL, null=True
    )
    is_active = models.BooleanField(default=True)
    price_per_week = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    starts_at = models.DateField()
    ends_at = models.DateField(null=True, blank=True)
    auto_renew = models.BooleanField(default=True)

    class Meta:
        db_table = 'weekly_subscriptions'

    def __str__(self):
        return f"Abonnement {self.buyer.full_name} → {self.seller.full_name}"
