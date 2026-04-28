import uuid
from django.contrib.gis.db import models as gis_models
from django.db import models
from core.models import SoftDeleteModel, TimeStampedModel


class Shop(SoftDeleteModel):
    """A food shop (épicerie, boucherie, etc.)."""
    owner = models.ForeignKey(
        'accounts.User', on_delete=models.CASCADE, related_name='shops',
        limit_choices_to={'role': 'shop_owner'}
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    description = models.TextField(blank=True, default='')
    logo = models.ImageField(upload_to='shops/logos/', blank=True, null=True)
    banner = models.ImageField(upload_to='shops/banners/', blank=True, null=True)
    shop_type = models.CharField(
        max_length=50,
        choices=[
            ('grocery', 'Épicerie'),
            ('butcher', 'Boucherie'),
            ('bakery', 'Boulangerie'),
            ('fish', 'Poissonnerie'),
            ('organic', 'Bio'),
            ('other', 'Autre'),
        ],
        default='grocery'
    )
    address = models.TextField()
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=10)
    country = models.CharField(max_length=100, default='France')
    location = gis_models.PointField(geography=True)
    phone = models.CharField(max_length=20, blank=True, default='')
    website = models.URLField(blank=True, default='')
    opening_hours = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    total_ratings = models.PositiveIntegerField(default=0)
    # Stripe Connect
    stripe_account_id = models.CharField(max_length=100, blank=True, default='')

    class Meta:
        db_table = 'shops'

    def __str__(self):
        return self.name


class ShopProduct(SoftDeleteModel):
    """A product sold by a shop."""
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name='products')
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220)
    description = models.TextField(blank=True, default='')
    price = models.DecimalField(max_digits=8, decimal_places=2)
    unit = models.CharField(max_length=50, default='unité')  # kg, litre, pièce
    stock_quantity = models.PositiveIntegerField(default=1)
    image = models.ImageField(upload_to='shops/products/', blank=True, null=True)
    category = models.CharField(max_length=100, blank=True, default='')
    allergens = models.JSONField(default=list, blank=True)
    dietary_labels = models.JSONField(default=list, blank=True)
    is_available = models.BooleanField(default=True)

    class Meta:
        db_table = 'shop_products'
        unique_together = ['shop', 'slug']


class ShopOrder(TimeStampedModel):
    """An order placed at a shop (same flow as meal orders but products)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference = models.CharField(max_length=30, unique=True, db_index=True)
    buyer = models.ForeignKey('accounts.User', on_delete=models.PROTECT, related_name='shop_orders')
    shop = models.ForeignKey(Shop, on_delete=models.PROTECT, related_name='orders')
    status = models.CharField(
        max_length=20,
        choices=[('pending', 'En attente'), ('confirmed', 'Confirmée'), ('ready', 'Prête'), ('delivered', 'Livrée'), ('cancelled', 'Annulée')],
        default='pending'
    )
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    delivery_fee = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    delivery_address = models.ForeignKey('accounts.UserAddress', on_delete=models.SET_NULL, null=True)

    class Meta:
        db_table = 'shop_orders'
        ordering = ['-created_at']
