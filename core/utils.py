import uuid
import hashlib
import secrets
import re
from decimal import Decimal
from django.utils.text import slugify
from django.utils import timezone


def generate_secure_token(length: int = 32) -> str:
    """Generate a cryptographically secure URL-safe token."""
    return secrets.token_urlsafe(length)


def generate_order_reference() -> str:
    """Generate a human-readable order reference: PR-YYYYMMDD-XXXXXX."""
    date_str = timezone.now().strftime('%Y%m%d')
    random_part = secrets.token_hex(3).upper()
    return f"PR-{date_str}-{random_part}"


def generate_promo_code(prefix: str = '', length: int = 8) -> str:
    """Generate a readable promo code like SUMMER-AB12CD34."""
    code = secrets.token_hex(length // 2).upper()
    return f"{prefix.upper()}-{code}" if prefix else code


def hash_value(value: str) -> str:
    """SHA-256 hash of a value (for idempotency keys etc.)."""
    return hashlib.sha256(value.encode()).hexdigest()


def calculate_platform_fee(amount: Decimal, rate: float = 0.15) -> Decimal:
    """Calculate platform commission."""
    return (amount * Decimal(str(rate))).quantize(Decimal('0.01'))


def calculate_delivery_fee(distance_km: float, base_fee: float = 2.50) -> Decimal:
    """
    Simple delivery fee calculation based on distance.
    Formula: base + 0.50 per km (max 10€)
    """
    fee = base_fee + (distance_km * 0.50)
    return Decimal(str(min(fee, 10.0))).quantize(Decimal('0.01'))


def is_valid_phone_number(phone: str) -> bool:
    """Basic E.164 phone number validation."""
    import phonenumbers
    try:
        parsed = phonenumbers.parse(phone)
        return phonenumbers.is_valid_number(parsed)
    except Exception:
        return False


def sanitize_html(text: str) -> str:
    """Remove all HTML tags from a string to prevent XSS."""
    return re.sub(r'<[^>]+>', '', text).strip()


def unique_slugify(model_class, text: str, slug_field: str = 'slug') -> str:
    """Generate a unique slug for a model instance."""
    base_slug = slugify(text)
    slug = base_slug
    n = 1
    while model_class.objects.filter(**{slug_field: slug}).exists():
        slug = f"{base_slug}-{n}"
        n += 1
    return slug


def mask_sensitive_data(value: str, visible_chars: int = 4) -> str:
    """Mask sensitive data like card numbers or emails."""
    if not value or len(value) <= visible_chars:
        return '*' * len(value)
    return '*' * (len(value) - visible_chars) + value[-visible_chars:]


def format_currency(amount: Decimal, currency: str = 'EUR') -> str:
    """Format a decimal amount as a currency string."""
    symbols = {'EUR': '€', 'USD': '$', 'GBP': '£'}
    symbol = symbols.get(currency, currency)
    return f"{amount:.2f} {symbol}"
