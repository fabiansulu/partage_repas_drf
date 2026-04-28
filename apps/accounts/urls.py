from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

router = DefaultRouter()
router.register('addresses', views.UserAddressViewSet, basename='user-address')

urlpatterns = [
    # Auth
    path('auth/register/', views.RegisterView.as_view(), name='register'),
    path('auth/login/', views.LoginView.as_view(), name='login'),
    path('auth/logout/', views.LogoutView.as_view(), name='logout'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('auth/verify-email/', views.EmailVerificationView.as_view(), name='verify-email'),
    path('auth/resend-verification/', views.ResendVerificationEmailView.as_view(), name='resend-verification'),
    path('auth/password/reset/', views.PasswordResetRequestView.as_view(), name='password-reset-request'),
    path('auth/password/reset/confirm/', views.PasswordResetConfirmView.as_view(), name='password-reset-confirm'),
    path('auth/password/change/', views.ChangePasswordView.as_view(), name='change-password'),

    # Profile
    path('users/me/', views.UserProfileView.as_view(), name='user-profile'),
    path('users/<uuid:id>/', views.PublicUserProfileView.as_view(), name='public-profile'),

    # Seller profile
    path('sellers/me/', views.SellerProfileView.as_view(), name='seller-profile'),

    # Delivery profile
    path('delivery/me/', views.DeliveryProfileView.as_view(), name='delivery-profile'),

    # Addresses
    path('users/', include(router.urls)),
]
