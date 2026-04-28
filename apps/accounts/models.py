import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.contrib.gis.db import models as gis_models
from django.db import models
from django.utils import timezone
from core.models import TimeStampedModel
from .constants import UserRole, VerificationStatus


class UserManager(BaseUserManager):
    def create_user(self, email: str, password: str = None, **extra_fields):
        if not email:
            raise ValueError("L'adresse email est obligatoire.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str, **extra_fields):
        extra_fields.setdefault('role', UserRole.ADMIN)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('email_verified', True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin, TimeStampedModel):
    """
    Custom user model.
    Uses email as the primary identifier.
    Supports multi-role via a single role field.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    phone_number = models.CharField(max_length=20, blank=True, default='')
    role = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.BUYER)

    # Profile
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    bio = models.TextField(blank=True, default='')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)

    # Location
    location = gis_models.PointField(geography=True, null=True, blank=True)
    address = models.TextField(blank=True, default='')
    city = models.CharField(max_length=100, blank=True, default='')
    country = models.CharField(max_length=100, default='France')

    # Ratings (denormalized for performance)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    total_ratings = models.PositiveIntegerField(default=0)

    # Auth flags
    email_verified = models.BooleanField(default=False)
    phone_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    last_login = models.DateTimeField(null=True, blank=True)

    # Verification for sellers/delivery
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
    )
    verification_document = models.FileField(upload_to='verifications/', blank=True, null=True)

    # FCM token for push notifications
    fcm_token = models.TextField(blank=True, default='')

    # Language preference
    preferred_language = models.CharField(max_length=5, default='fr')

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    class Meta:
        db_table = 'users'
        indexes = [
            models.Index(fields=['role']),
            models.Index(fields=['email_verified']),
            models.Index(fields=['verification_status']),
        ]
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'

    def __str__(self):
        return f"{self.full_name} <{self.email}>"

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def is_verified_seller(self) -> bool:
        return self.role == UserRole.SELLER and self.verification_status == VerificationStatus.VERIFIED

    def update_last_login(self):
        self.last_login = timezone.now()
        self.save(update_fields=['last_login'])


class EmailVerificationToken(TimeStampedModel):
    """Token for email verification."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='email_tokens')
    token = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)

    class Meta:
        db_table = 'email_verification_tokens'

    def is_valid(self) -> bool:
        return not self.used and self.expires_at > timezone.now()


class PasswordResetToken(TimeStampedModel):
    """Token for password reset."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='password_reset_tokens')
    token = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = 'password_reset_tokens'

    def is_valid(self) -> bool:
        return not self.used and self.expires_at > timezone.now()


class SellerProfile(TimeStampedModel):
    """Extended profile for sellers (cuisiniers)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='seller_profile')

    # Business information
    business_name = models.CharField(max_length=200, blank=True, default='')
    siret_number = models.CharField(max_length=14, blank=True, default='')
    iban = models.CharField(max_length=34, blank=True, default='')

    # Kitchen details
    kitchen_description = models.TextField(blank=True, default='')
    certifications = models.JSONField(default=list, blank=True)
    specialties = models.JSONField(default=list, blank=True)

    # Stripe Connect
    stripe_account_id = models.CharField(max_length=100, blank=True, default='')
    stripe_onboarding_complete = models.BooleanField(default=False)

    # Operating hours (JSON: {"monday": {"open": "09:00", "close": "18:00"}, ...})
    operating_hours = models.JSONField(default=dict, blank=True)

    # Stats
    total_orders_fulfilled = models.PositiveIntegerField(default=0)
    total_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    class Meta:
        db_table = 'seller_profiles'

    def __str__(self):
        return f"Profil vendeur - {self.user.full_name}"


class DeliveryProfile(TimeStampedModel):
    """Extended profile for delivery persons (livreurs)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='delivery_profile')

    vehicle_type = models.CharField(
        max_length=20,
        choices=[('bike', 'Vélo'), ('scooter', 'Scooter'), ('car', 'Voiture'), ('walk', 'À pied')],
        default='bike'
    )
    license_plate = models.CharField(max_length=20, blank=True, default='')
    is_available = models.BooleanField(default=False)
    current_location = gis_models.PointField(geography=True, null=True, blank=True)
    last_location_update = models.DateTimeField(null=True, blank=True)

    # Stripe Connect for delivery payouts
    stripe_account_id = models.CharField(max_length=100, blank=True, default='')

    # Stats
    total_deliveries = models.PositiveIntegerField(default=0)
    total_earnings = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    class Meta:
        db_table = 'delivery_profiles'

    def __str__(self):
        return f"Profil livreur - {self.user.full_name}"


class UserAddress(TimeStampedModel):
    """Saved delivery addresses for buyers."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    label = models.CharField(max_length=100)  # "Maison", "Bureau"
    street = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=10)
    country = models.CharField(max_length=100, default='France')
    location = gis_models.PointField(geography=True)
    is_default = models.BooleanField(default=False)
    instructions = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'user_addresses'

    def save(self, *args, **kwargs):
        if self.is_default:
            UserAddress.objects.filter(user=self.user, is_default=True).update(is_default=False)
        super().save(*args, **kwargs)
