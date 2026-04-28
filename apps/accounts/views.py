from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiResponse
from rest_framework import generics, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet, GenericViewSet
from rest_framework.mixins import RetrieveModelMixin, UpdateModelMixin, ListModelMixin
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.throttling import AnonRateThrottle
from django.http import Http404

from core.permissions import IsOwnerOrAdmin, IsSeller, IsDelivery, IsEmailVerified
from .models import User, SellerProfile, DeliveryProfile, UserAddress
from .serializers import (
    RegisterSerializer, UserProfileSerializer, UpdateUserProfileSerializer,
    ChangePasswordSerializer, EmailVerificationSerializer,
    PasswordResetRequestSerializer, PasswordResetConfirmSerializer,
    SellerProfileSerializer, UpdateSellerProfileSerializer,
    DeliveryProfileSerializer, UserAddressSerializer,
    CustomTokenObtainPairSerializer,
)
from .services import AccountService


class AuthRateThrottle(AnonRateThrottle):
    rate = '10/minute'


# ============================================================
# Auth Views
# ============================================================
@extend_schema(tags=['auth'])
class RegisterView(generics.CreateAPIView):
    """Register a new user."""
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = AccountService.register_user(serializer.validated_data)
        tokens = RefreshToken.for_user(user)
        return Response({
            'message': "Inscription réussie. Veuillez vérifier votre email.",
            'user': UserProfileSerializer(user).data,
            'tokens': {
                'access': str(tokens.access_token),
                'refresh': str(tokens),
            }
        }, status=status.HTTP_201_CREATED)


@extend_schema(tags=['auth'])
class LoginView(TokenObtainPairView):
    """Login with email/password, returns JWT tokens + user data."""
    serializer_class = CustomTokenObtainPairSerializer
    throttle_classes = [AuthRateThrottle]


@extend_schema(tags=['auth'])
class LogoutView(APIView):
    """Logout by blacklisting the refresh token."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get('refresh_token')
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({'message': "Déconnexion réussie."}, status=status.HTTP_200_OK)
        except Exception:
            return Response({'error': {'message': "Token invalide."}}, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(tags=['auth'])
class EmailVerificationView(APIView):
    """Verify email address with token."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = EmailVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = AccountService.verify_email(serializer.validated_data['token'])
            return Response({'message': "Email vérifié avec succès.", 'user_id': str(user.id)})
        except ValueError as e:
            return Response({'error': {'message': str(e)}}, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(tags=['auth'])
class ResendVerificationEmailView(APIView):
    """Resend email verification link."""
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        if request.user.email_verified:
            return Response({'message': "Email déjà vérifié."})
        AccountService.send_verification_email(request.user)
        return Response({'message': "Email de vérification renvoyé."})


@extend_schema(tags=['auth'])
class PasswordResetRequestView(APIView):
    """Request a password reset email."""
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        AccountService.request_password_reset(serializer.validated_data['email'])
        return Response({'message': "Si cet email existe, un lien de réinitialisation a été envoyé."})


@extend_schema(tags=['auth'])
class PasswordResetConfirmView(APIView):
    """Confirm password reset with token."""
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            AccountService.reset_password(
                serializer.validated_data['token'],
                serializer.validated_data['new_password'],
            )
            return Response({'message': "Mot de passe réinitialisé avec succès."})
        except ValueError as e:
            return Response({'error': {'message': str(e)}}, status=status.HTTP_400_BAD_REQUEST)


# ============================================================
# User Profile Views
# ============================================================
@extend_schema(tags=['accounts'])
class UserProfileView(generics.RetrieveUpdateAPIView):
    """Get or update the authenticated user's profile."""
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return UpdateUserProfileSerializer
        return UserProfileSerializer

    def get_object(self):
        return self.request.user


@extend_schema(tags=['accounts'])
class ChangePasswordView(APIView):
    """Change authenticated user's password."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save(update_fields=['password'])
        return Response({'message': "Mot de passe modifié avec succès."})


@extend_schema(tags=['accounts'])
class PublicUserProfileView(generics.RetrieveAPIView):
    """Public read-only user profile (for seller/delivery pages)."""
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.AllowAny]
    queryset = User.objects.filter(is_active=True)
    lookup_field = 'id'


# ============================================================
# Seller Profile Views
# ============================================================
@extend_schema(tags=['accounts'])
class SellerProfileView(generics.RetrieveUpdateAPIView):
    """Get or update seller profile."""
    permission_classes = [permissions.IsAuthenticated, IsSeller]

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return UpdateSellerProfileSerializer
        return SellerProfileSerializer

    def get_object(self):
        try:
            return self.request.user.seller_profile
        except SellerProfile.DoesNotExist:
            raise Http404("Profil vendeur introuvable.")


# ============================================================
# Delivery Profile Views
# ============================================================
@extend_schema(tags=['accounts'])
class DeliveryProfileView(generics.RetrieveUpdateAPIView):
    """Get or update delivery profile."""
    permission_classes = [permissions.IsAuthenticated, IsDelivery]

    def get_serializer_class(self):
        return DeliveryProfileSerializer

    def get_object(self):
        try:
            return self.request.user.delivery_profile
        except DeliveryProfile.DoesNotExist:
            raise Http404("Profil livreur introuvable.")


# ============================================================
# User Addresses Views
# ============================================================
@extend_schema(tags=['accounts'])
class UserAddressViewSet(ModelViewSet):
    """CRUD for user saved addresses."""
    serializer_class = UserAddressSerializer
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get_queryset(self):
        return UserAddress.objects.filter(user=self.request.user).order_by('-is_default', '-created_at')

    @action(detail=True, methods=['post'])
    def set_default(self, request, pk=None):
        """Set an address as the default delivery address."""
        address = self.get_object()
        UserAddress.objects.filter(user=request.user, is_default=True).update(is_default=False)
        address.is_default = True
        address.save(update_fields=['is_default'])
        return Response({'message': "Adresse par défaut mise à jour."})
