from decimal import Decimal
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.promotions.models import LoyaltyAccount, PromoCode
from apps.promotions.serializers import (
    LoyaltyAccountSerializer,
    PromoCodeSerializer,
    ValidatePromoCodeSerializer,
)
from apps.promotions.services import PromoService
from core.pagination import StandardResultsSetPagination
from core.permissions import IsAdmin


class ValidatePromoCodeView(APIView):
    """POST /promotions/promo-codes/validate/ — check code and preview discount."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ValidatePromoCodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data['code']
        amount = serializer.validated_data['order_amount']
        discount = PromoService.calculate_discount(code, amount, request.user)
        valid = discount > Decimal('0')
        return Response({
            'valid': valid,
            'code': code.upper(),
            'discount_amount': str(discount),
        })


class MyLoyaltyAccountView(generics.RetrieveAPIView):
    """GET /promotions/loyalty/ — current user's points balance and history."""
    serializer_class = LoyaltyAccountSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        account, _ = LoyaltyAccount.objects.get_or_create(user=self.request.user)
        return account


# --- Admin-only views ---

class PromoCodeListCreateView(generics.ListCreateAPIView):
    """Admin: create and list promo codes."""
    serializer_class = PromoCodeSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    pagination_class = StandardResultsSetPagination
    queryset = PromoCode.objects.all().order_by('-created_at')


class PromoCodeDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Admin: retrieve/update/delete a promo code."""
    serializer_class = PromoCodeSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    queryset = PromoCode.objects.all()
