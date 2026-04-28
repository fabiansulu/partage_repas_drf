from drf_spectacular.utils import extend_schema
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone

from .models import Review
from .serializers import ReviewSerializer, CreateReviewSerializer, SellerResponseSerializer


@extend_schema(tags=['reviews'])
class ReviewViewSet(viewsets.ModelViewSet):
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['target', 'meal', 'reviewed_user', 'shop', 'rating']
    ordering_fields = ['rating', 'created_at']
    ordering = ['-created_at']

    def get_queryset(self):
        return Review.objects.filter(is_visible=True).select_related('reviewer', 'meal', 'reviewed_user', 'shop')

    def get_serializer_class(self):
        if self.action == 'create':
            return CreateReviewSerializer
        return ReviewSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def respond(self, request, pk=None):
        """Seller responds to a review about their meal."""
        review = self.get_object()
        if review.meal and review.meal.seller != request.user:
            return Response({'error': {'message': "Permission refusée."}}, status=status.HTTP_403_FORBIDDEN)
        serializer = SellerResponseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review.seller_response = serializer.validated_data['seller_response']
        review.seller_responded_at = timezone.now()
        review.save(update_fields=['seller_response', 'seller_responded_at'])
        return Response(ReviewSerializer(review).data)
