import secrets
from datetime import timedelta
from django.utils import timezone
from django.db import transaction
from core.utils import generate_secure_token
from .models import User, EmailVerificationToken, PasswordResetToken, SellerProfile, DeliveryProfile
from .constants import UserRole
from apps.notifications.tasks import send_email_task


class AccountService:

    @staticmethod
    @transaction.atomic
    def register_user(validated_data: dict) -> User:
        """Register a new user and send verification email."""
        user = User.objects.create_user(**validated_data)

        # Auto-create extended profiles
        if user.role == UserRole.SELLER:
            SellerProfile.objects.create(user=user)
        elif user.role == UserRole.DELIVERY:
            DeliveryProfile.objects.create(user=user)

        # Send verification email asynchronously
        AccountService.send_verification_email(user)

        return user

    @staticmethod
    def send_verification_email(user: User) -> None:
        """Create a verification token and queue email."""
        # Invalidate existing tokens
        EmailVerificationToken.objects.filter(user=user, used=False).update(used=True)

        token = generate_secure_token(32)
        EmailVerificationToken.objects.create(
            user=user,
            token=token,
            expires_at=timezone.now() + timedelta(hours=24),
        )
        send_email_task.delay(
            to_email=user.email,
            template='emails/verify_email.html',
            context={
                'user_name': user.first_name,
                'verification_url': AccountService._build_verification_url(token),
            },
            subject="Vérifiez votre adresse email - Partage Repas",
        )

    @staticmethod
    def verify_email(token_str: str) -> User:
        """Verify email token and activate user."""
        try:
            token = EmailVerificationToken.objects.select_related('user').get(
                token=token_str, used=False
            )
        except EmailVerificationToken.DoesNotExist:
            raise ValueError("Token de vérification invalide.")

        if not token.is_valid():
            raise ValueError("Token de vérification expiré.")

        with transaction.atomic():
            token.used = True
            token.save(update_fields=['used'])
            token.user.email_verified = True
            token.user.save(update_fields=['email_verified'])

        return token.user

    @staticmethod
    def request_password_reset(email: str) -> None:
        """Request a password reset - ALWAYS succeeds silently (no user enumeration)."""
        try:
            user = User.objects.get(email=email, is_active=True)
        except User.DoesNotExist:
            return  # Silent - no user enumeration

        # Invalidate existing tokens
        PasswordResetToken.objects.filter(user=user, used=False).update(used=True)

        token = generate_secure_token(32)
        PasswordResetToken.objects.create(
            user=user,
            token=token,
            expires_at=timezone.now() + timedelta(hours=2),
        )
        send_email_task.delay(
            to_email=user.email,
            template='emails/password_reset.html',
            context={
                'user_name': user.first_name,
                'reset_url': AccountService._build_password_reset_url(token),
                'expires_in': '2 heures',
            },
            subject="Réinitialisation de mot de passe - Partage Repas",
        )

    @staticmethod
    def reset_password(token_str: str, new_password: str) -> User:
        """Reset password with token."""
        try:
            token = PasswordResetToken.objects.select_related('user').get(
                token=token_str, used=False
            )
        except PasswordResetToken.DoesNotExist:
            raise ValueError("Token de réinitialisation invalide.")

        if not token.is_valid():
            raise ValueError("Token de réinitialisation expiré.")

        with transaction.atomic():
            token.used = True
            token.save(update_fields=['used'])
            token.user.set_password(new_password)
            token.user.save(update_fields=['password'])

        return token.user

    @staticmethod
    def _build_verification_url(token: str) -> str:
        from django.conf import settings
        return f"{settings.FRONTEND_URL}/auth/verify-email?token={token}"

    @staticmethod
    def _build_password_reset_url(token: str) -> str:
        from django.conf import settings
        return f"{settings.FRONTEND_URL}/auth/reset-password?token={token}"
