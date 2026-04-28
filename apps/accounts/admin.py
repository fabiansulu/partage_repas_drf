from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, SellerProfile, DeliveryProfile, UserAddress


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['email', 'full_name', 'role', 'email_verified', 'verification_status', 'is_active', 'created_at']
    list_filter = ['role', 'email_verified', 'verification_status', 'is_active']
    search_fields = ['email', 'first_name', 'last_name']
    ordering = ['-created_at']
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'phone_number', 'bio', 'avatar')}),
        ('Role & Status', {'fields': ('role', 'email_verified', 'phone_verified', 'verification_status', 'is_active')}),
        ('Location', {'fields': ('address', 'city', 'country', 'location')}),
        ('Permissions', {'fields': ('is_staff', 'is_superuser', 'groups', 'user_permissions')}),
    )
    add_fieldsets = (
        (None, {'classes': ('wide',), 'fields': ('email', 'first_name', 'last_name', 'role', 'password1', 'password2')}),
    )


@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'business_name', 'stripe_onboarding_complete', 'total_orders_fulfilled']
    search_fields = ['user__email', 'business_name']


@admin.register(DeliveryProfile)
class DeliveryProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'vehicle_type', 'is_available', 'total_deliveries']
    list_filter = ['vehicle_type', 'is_available']


@admin.register(UserAddress)
class UserAddressAdmin(admin.ModelAdmin):
    list_display = ['user', 'label', 'city', 'is_default']
    list_filter = ['is_default']
