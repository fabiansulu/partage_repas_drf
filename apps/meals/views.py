from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets, generics, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from core.permissions import IsSeller, IsOwnerOrAdmin, IsEmailVerified
from .models import Meal, MealImage, Category, Favorite, WeeklySubscription
from .serializers import (
    MealListSerializer, MealDetailSerializer, MealCreateUpdateSerializer,
    MealImageSerializer, CategorySerializer, FavoriteSerializer,
    WeeklySubscriptionSerializer,
)
from .filters import MealFilter
from core.pagination import StandardResultsSetPagination, SmallResultsSetPagination


@extend_schema(tags=['meals'])
class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """List all categories (public)."""
    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]
    queryset = Category.objects.filter(is_active=True, parent__isnull=True).prefetch_related('subcategories')
    pagination_class = None


@extend_schema(tags=['meals'])
class MealViewSet(viewsets.ModelViewSet):
    """
    Full CRUD for meals.
    - Public: list, retrieve
    - Seller: create, update, delete (own meals only)
    """
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = MealFilter
    search_fields = ['name', 'description', 'ingredients', 'seller__first_name', 'seller__last_name']
    ordering_fields = ['price', 'average_rating', 'created_at', 'total_orders', 'preparation_time']
    ordering = ['-created_at']
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        qs = Meal.objects.select_related('seller', 'category').prefetch_related('images')
        if self.action in ('list', 'retrieve'):
            # Public: only active meals
            qs = qs.filter(status='active')
        elif self.action in ('update', 'partial_update', 'destroy'):
            # Seller: own meals
            qs = qs.filter(seller=self.request.user)
        elif hasattr(self.request, 'user') and self.request.user.is_authenticated:
            if self.request.user.role == 'seller':
                qs = qs.filter(seller=self.request.user)
        return qs

    def get_serializer_class(self):
        if self.action == 'list':
            return MealListSerializer
        if self.action in ('create', 'update', 'partial_update'):
            return MealCreateUpdateSerializer
        return MealDetailSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.AllowAny()]
        if self.action == 'create':
            return [permissions.IsAuthenticated(), IsSeller(), IsEmailVerified()]
        return [permissions.IsAuthenticated(), IsOwnerOrAdmin()]

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated, IsSeller])
    def activate(self, request, pk=None):
        meal = self.get_object()
        meal.status = 'active'
        meal.save(update_fields=['status'])
        return Response({'message': "Repas activé."})

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated, IsSeller])
    def pause(self, request, pk=None):
        meal = self.get_object()
        meal.status = 'paused'
        meal.save(update_fields=['status'])
        return Response({'message': "Repas mis en pause."})

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated, IsSeller])
    def my_meals(self, request):
        """Get all meals by the authenticated seller."""
        meals = Meal.objects.filter(seller=request.user).select_related('category').prefetch_related('images')
        page = self.paginate_queryset(meals)
        serializer = MealDetailSerializer(page, many=True, context={'request': request})
        return self.get_paginated_response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def last_minute(self, request):
        """Get last-minute deals."""
        from django.utils import timezone
        meals = Meal.objects.filter(
            status='active', is_last_minute=True,
            last_minute_expires_at__gt=timezone.now()
        ).select_related('seller', 'category').prefetch_related('images')
        serializer = MealListSerializer(meals, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def solidarity(self, request):
        """Get solidarity meals."""
        meals = Meal.objects.filter(
            status='active', is_solidarity=True, solidarity_quantity__gt=0
        ).select_related('seller', 'category').prefetch_related('images')
        serializer = MealListSerializer(meals, many=True, context={'request': request})
        return Response(serializer.data)


@extend_schema(tags=['meals'])
class MealImageViewSet(viewsets.ModelViewSet):
    """Manage images for a meal (seller only, max 5)."""
    serializer_class = MealImageSerializer
    permission_classes = [permissions.IsAuthenticated, IsSeller]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return MealImage.objects.filter(meal__seller=self.request.user, meal_id=self.kwargs['meal_pk'])

    def perform_create(self, serializer):
        from .models import Meal
        meal = Meal.objects.get(pk=self.kwargs['meal_pk'], seller=self.request.user)
        serializer.save(meal=meal)


@extend_schema(tags=['meals'])
class FavoriteViewSet(viewsets.ModelViewSet):
    """Manage user's favorite meals."""
    serializer_class = FavoriteSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'post', 'delete']

    def get_queryset(self):
        return Favorite.objects.filter(user=self.request.user).select_related('meal__seller', 'meal__category').prefetch_related('meal__images')

    def create(self, request, *args, **kwargs):
        meal_id = request.data.get('meal_id')
        if not meal_id:
            return Response({'error': {'message': 'meal_id requis.'}}, status=status.HTTP_400_BAD_REQUEST)
        try:
            meal = Meal.objects.get(pk=meal_id, status='active')
        except Meal.DoesNotExist:
            return Response({'error': {'message': 'Repas introuvable.'}}, status=status.HTTP_404_NOT_FOUND)
        fav, created = Favorite.objects.get_or_create(user=request.user, meal=meal)
        return Response(
            FavoriteSerializer(fav, context={'request': request}).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )

    @action(detail=False, methods=['delete'])
    def remove_by_meal(self, request):
        """Remove a meal from favorites by meal_id."""
        meal_id = request.data.get('meal_id')
        Favorite.objects.filter(user=request.user, meal_id=meal_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=['meals'])
class WeeklySubscriptionViewSet(viewsets.ModelViewSet):
    """Weekly meal subscription management."""
    serializer_class = WeeklySubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get_queryset(self):
        return WeeklySubscription.objects.filter(buyer=self.request.user).select_related('seller')
