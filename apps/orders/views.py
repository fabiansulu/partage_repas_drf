from drf_spectacular.utils import extend_schema
from rest_framework import viewsets, generics, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter

from core.permissions import IsBuyer, IsSeller, IsOrderParticipant, IsEmailVerified
from core.exceptions import ServiceError
from .models import Cart, Order
from .serializers import (
    CartSerializer, CartItemSerializer, AddToCartSerializer,
    OrderSerializer, CreateOrderSerializer, UpdateOrderStatusSerializer,
)
from .services import CartService, OrderService
from .constants import OrderStatus


@extend_schema(tags=['orders'])
class CartView(generics.RetrieveAPIView):
    """Get the current user's cart."""
    serializer_class = CartSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return CartService.get_or_create_cart(self.request.user)


@extend_schema(tags=['orders'])
class CartItemView(generics.GenericAPIView):
    """Add, update, remove items from cart."""
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    @extend_schema(request=AddToCartSerializer, responses={200: CartSerializer})
    def post(self, request):
        """Add a meal to the cart."""
        serializer = AddToCartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from apps.meals.models import Meal
        try:
            meal = Meal.objects.get(pk=serializer.validated_data['meal_id'])
            CartService.add_item(
                user=request.user,
                meal=meal,
                quantity=serializer.validated_data['quantity'],
                special_instructions=serializer.validated_data.get('special_instructions', ''),
            )
            cart = CartService.get_or_create_cart(request.user)
            return Response(CartSerializer(cart).data)
        except (ServiceError, ValueError) as e:
            return Response({'error': {'message': str(e)}}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, meal_id=None):
        """Remove a meal from the cart."""
        CartService.remove_item(request.user, meal_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=['orders'])
class CartClearView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request):
        CartService.clear_cart(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=['orders'])
class OrderViewSet(viewsets.GenericViewSet):
    """Order management."""
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['status', 'order_type']
    ordering_fields = ['created_at', 'total']
    ordering = ['-created_at']

    def get_queryset(self):
        user = self.request.user
        qs = Order.objects.select_related(
            'buyer', 'seller', 'delivery_address', 'promo_code'
        ).prefetch_related('items__meal', 'status_history')

        if user.role == 'buyer':
            return qs.filter(buyer=user)
        elif user.role == 'seller':
            return qs.filter(seller=user)
        elif user.role == 'delivery':
            return qs.filter(delivery_assignment__delivery_person=user)
        elif user.role == 'admin':
            return qs.all()
        return qs.none()

    @extend_schema(request=CreateOrderSerializer, responses={201: OrderSerializer})
    @action(detail=False, methods=['post'])
    def checkout(self, request):
        """Create an order from the current cart."""
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        delivery_address = None
        if data.get('delivery_address_id'):
            from apps.accounts.models import UserAddress
            try:
                delivery_address = UserAddress.objects.get(pk=data['delivery_address_id'], user=request.user)
            except UserAddress.DoesNotExist:
                return Response({'error': {'message': "Adresse introuvable."}}, status=status.HTTP_400_BAD_REQUEST)

        promo_code = None
        if data.get('promo_code'):
            from apps.promotions.models import PromoCode
            try:
                promo_code = PromoCode.objects.get(code=data['promo_code'], is_active=True)
            except PromoCode.DoesNotExist:
                return Response({'error': {'message': "Code promo invalide."}}, status=status.HTTP_400_BAD_REQUEST)

        try:
            order = OrderService.create_order_from_cart(
                user=request.user,
                delivery_address=delivery_address,
                order_type=data.get('order_type', 'delivery'),
                promo_code=promo_code,
                delivery_instructions=data.get('delivery_instructions', ''),
            )
            return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
        except (ServiceError, ValueError) as e:
            return Response({'error': {'message': str(e)}}, status=status.HTTP_400_BAD_REQUEST)

    def list(self, request):
        qs = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(OrderSerializer(page, many=True).data)

    def retrieve(self, request, pk=None):
        order = self.get_object()
        return Response(OrderSerializer(order).data)

    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """Update order status (seller/delivery/admin)."""
        order = self.get_object()
        serializer = UpdateOrderStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            order = OrderService.transition_status(
                order=order,
                new_status=serializer.validated_data['status'],
                changed_by=request.user,
                note=serializer.validated_data.get('note', ''),
            )
            return Response(OrderSerializer(order).data)
        except ServiceError as e:
            return Response({'error': {'message': e.message}}, status=status.HTTP_409_CONFLICT)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel an order."""
        order = self.get_object()
        reason = request.data.get('reason', '')
        try:
            order = OrderService.transition_status(
                order=order,
                new_status=OrderStatus.CANCELLED,
                changed_by=request.user,
                note=reason,
            )
            return Response(OrderSerializer(order).data)
        except ServiceError as e:
            return Response({'error': {'message': e.message}}, status=status.HTTP_409_CONFLICT)
