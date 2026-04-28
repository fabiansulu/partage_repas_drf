from django.urls import path
from apps.promotions.views import (
    ValidatePromoCodeView,
    MyLoyaltyAccountView,
    PromoCodeListCreateView,
    PromoCodeDetailView,
)

urlpatterns = [
    path('promotions/promo-codes/', PromoCodeListCreateView.as_view(), name='promo-code-list'),
    path('promotions/promo-codes/<uuid:pk>/', PromoCodeDetailView.as_view(), name='promo-code-detail'),
    path('promotions/promo-codes/validate/', ValidatePromoCodeView.as_view(), name='promo-code-validate'),
    path('promotions/loyalty/', MyLoyaltyAccountView.as_view(), name='loyalty-account'),
]
