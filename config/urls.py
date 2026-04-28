from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView

api_v1 = [
    # Auth & accounts
    path('', include('apps.accounts.urls')),
    # Meals catalogue
    path('', include('apps.meals.urls')),
    # Orders & cart
    path('', include('apps.orders.urls')),
    # Payments (Stripe)
    path('', include('apps.payments.urls')),
    # Delivery & tracking
    path('', include('apps.delivery.urls')),
    # Shops
    path('', include('apps.shops.urls')),
    # Reviews
    path('', include('apps.reviews.urls')),
    # Notifications
    path('', include('apps.notifications.urls')),
    # Messaging (REST endpoints; WebSocket is handled by ASGI)
    path('', include('apps.messaging.urls')),
    # Promotions & loyalty
    path('', include('apps.promotions.urls')),
    # Admin dashboard & disputes
    path('', include('apps.admin_dashboard.urls')),
]

urlpatterns = [
    path('django-admin/', admin.site.urls),

    # API v1
    path('api/v1/', include(api_v1)),

    # OpenAPI schema
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

# Social auth (OAuth2: Google, Facebook, Apple)
urlpatterns += [
    path('auth/', include('social_django.urls', namespace='social')),
]

# Serve media in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
