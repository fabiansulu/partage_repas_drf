from rest_framework.permissions import BasePermission, SAFE_METHODS
from apps.accounts.constants import UserRole


class IsAdmin(BasePermission):
    """Platform administrator."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == UserRole.ADMIN)


class IsSeller(BasePermission):
    """Authenticated seller (cuisinier)."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == UserRole.SELLER)


class IsBuyer(BasePermission):
    """Authenticated buyer (acheteur)."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == UserRole.BUYER)


class IsDelivery(BasePermission):
    """Authenticated delivery person (livreur)."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == UserRole.DELIVERY)


class IsShopOwner(BasePermission):
    """Authenticated shop owner."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == UserRole.SHOP_OWNER)


class IsAdminOrReadOnly(BasePermission):
    """Admin can write; authenticated users can read."""
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return bool(request.user and request.user.is_authenticated and request.user.role == UserRole.ADMIN)


class IsOwnerOrAdmin(BasePermission):
    """Object owner or admin."""
    def has_object_permission(self, request, view, obj):
        if request.user.role == UserRole.ADMIN:
            return True
        owner = getattr(obj, 'user', getattr(obj, 'owner', getattr(obj, 'seller', None)))
        return owner == request.user


class IsSellerOrAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated
            and request.user.role in (UserRole.SELLER, UserRole.ADMIN)
        )


class IsOrderParticipant(BasePermission):
    """Buyer, seller, delivery or admin can access an order."""
    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role == UserRole.ADMIN:
            return True
        if obj.buyer == user:
            return True
        if obj.seller == user:
            return True
        if hasattr(obj, 'delivery_assignment') and obj.delivery_assignment.delivery_person == user:
            return True
        return False


class IsEmailVerified(BasePermission):
    """User must have verified their email."""
    message = "Votre adresse email doit être vérifiée."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.email_verified)
