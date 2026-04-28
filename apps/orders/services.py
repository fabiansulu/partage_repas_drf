from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from django.conf import settings
from core.utils import generate_order_reference, calculate_platform_fee, calculate_delivery_fee
from core.exceptions import InsufficientStockError, OrderStateError
from .models import Cart, CartItem, Order, OrderItem, OrderStatusHistory
from .constants import OrderStatus, ORDER_STATUS_TRANSITIONS, OrderType
import logging

logger = logging.getLogger('apps.orders')


class CartService:

    @staticmethod
    def get_or_create_cart(user) -> Cart:
        cart, _ = Cart.objects.get_or_create(buyer=user)
        return cart

    @staticmethod
    def add_item(user, meal, quantity: int, special_instructions: str = '') -> CartItem:
        from apps.meals.models import Meal as MealModel
        from apps.meals.constants import MealStatus

        if meal.status != MealStatus.ACTIVE:
            raise ValueError("Ce repas n'est pas disponible.")
        if meal.available_quantity < quantity:
            raise InsufficientStockError(f"Stock insuffisant ({meal.available_quantity} disponibles).")

        cart = CartService.get_or_create_cart(user)

        # Cart can only hold items from one seller
        if cart.seller and cart.seller != meal.seller:
            raise ValueError("Votre panier contient des articles d'un autre vendeur. Videz-le d'abord.")

        cart.seller = meal.seller
        cart.save(update_fields=['seller'])

        item, created = CartItem.objects.get_or_create(
            cart=cart,
            meal=meal,
            defaults={
                'quantity': quantity,
                'unit_price': meal.effective_price,
                'special_instructions': special_instructions,
            }
        )
        if not created:
            item.quantity += quantity
            item.unit_price = meal.effective_price  # Update price
            item.save(update_fields=['quantity', 'unit_price'])

        return item

    @staticmethod
    def remove_item(user, meal_id: str) -> None:
        CartItem.objects.filter(cart__buyer=user, meal_id=meal_id).delete()

    @staticmethod
    def clear_cart(user) -> None:
        Cart.objects.filter(buyer=user).update(seller=None)
        CartItem.objects.filter(cart__buyer=user).delete()

    @staticmethod
    def update_item_quantity(user, meal_id: str, quantity: int) -> CartItem:
        item = CartItem.objects.get(cart__buyer=user, meal_id=meal_id)
        if quantity <= 0:
            item.delete()
            return None
        item.quantity = quantity
        item.save(update_fields=['quantity'])
        return item


class OrderService:

    @staticmethod
    @transaction.atomic
    def create_order_from_cart(
        user,
        delivery_address=None,
        order_type: str = OrderType.DELIVERY,
        promo_code=None,
        delivery_instructions: str = '',
    ) -> Order:
        """Create a confirmed order from the user's cart."""
        cart = Cart.objects.select_related('seller').prefetch_related('items__meal').get(buyer=user)

        if not cart.items.exists():
            raise ValueError("Le panier est vide.")

        # Calculate pricing
        subtotal = Decimal('0.00')
        items_data = []
        for cart_item in cart.items.all():
            meal = cart_item.meal
            if meal.available_quantity < cart_item.quantity:
                raise InsufficientStockError(f"Stock insuffisant pour {meal.name}.")
            subtotal += cart_item.unit_price * cart_item.quantity
            items_data.append(cart_item)

        delivery_fee = Decimal('0.00')
        if order_type == OrderType.DELIVERY and delivery_address:
            from apps.meals.models import Meal
            seller_location = cart.seller.location
            if seller_location and delivery_address.location:
                from django.contrib.gis.measure import Distance as GisDistance
                dist = seller_location.distance(delivery_address.location)
                dist_km = dist * 100  # rough conversion
                delivery_fee = calculate_delivery_fee(dist_km, settings.DELIVERY_FEE_BASE)

        platform_fee = calculate_platform_fee(subtotal, settings.PLATFORM_COMMISSION_RATE)

        discount_amount = Decimal('0.00')
        if promo_code:
            discount_amount = OrderService._apply_promo(promo_code, subtotal, user)

        total = subtotal + delivery_fee - discount_amount

        order = Order.objects.create(
            reference=generate_order_reference(),
            buyer=user,
            seller=cart.seller,
            status=OrderStatus.PENDING,
            order_type=order_type,
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            platform_fee=platform_fee,
            discount_amount=discount_amount,
            total=total,
            delivery_address=delivery_address,
            delivery_location=delivery_address.location if delivery_address else None,
            delivery_instructions=delivery_instructions,
            promo_code=promo_code,
        )

        # Create order items + decrement stock
        for cart_item in items_data:
            OrderItem.objects.create(
                order=order,
                meal=cart_item.meal,
                meal_name=cart_item.meal.name,  # Snapshot
                quantity=cart_item.quantity,
                unit_price=cart_item.unit_price,
                special_instructions=cart_item.special_instructions,
            )
            # Decrement stock
            cart_item.meal.__class__.objects.filter(pk=cart_item.meal.pk).update(
                available_quantity=cart_item.meal.available_quantity - cart_item.quantity
            )

        # Clear cart
        CartService.clear_cart(user)

        # Record status history
        OrderStatusHistory.objects.create(
            order=order,
            from_status=None,
            to_status=OrderStatus.PENDING,
            changed_by=user,
            note='Commande créée.',
        )

        # Award loyalty points
        from apps.promotions.services import LoyaltyService
        LoyaltyService.award_points_for_order(user, order)

        logger.info("Order %s created by %s.", order.reference, user.email)
        return order

    @staticmethod
    @transaction.atomic
    def transition_status(order: Order, new_status: str, changed_by, note: str = '') -> Order:
        """Validate and apply a status transition."""
        current_status = OrderStatus(order.status)
        new_status_enum = OrderStatus(new_status)

        if new_status_enum not in ORDER_STATUS_TRANSITIONS.get(current_status, []):
            raise OrderStateError(
                f"Transition invalide: {current_status} → {new_status}."
            )

        old_status = order.status
        order.status = new_status

        # Set timestamp for status
        now = timezone.now()
        timestamp_map = {
            OrderStatus.CONFIRMED: 'confirmed_at',
            OrderStatus.PREPARING: 'preparing_at',
            OrderStatus.READY: 'ready_at',
            OrderStatus.PICKED_UP: 'picked_up_at',
            OrderStatus.DELIVERED: 'delivered_at',
        }
        if new_status_enum in timestamp_map:
            setattr(order, timestamp_map[new_status_enum], now)

        if new_status_enum == OrderStatus.CANCELLED:
            order.cancelled_by = changed_by
            order.cancelled_at = now
            order.cancellation_reason = note
            # Restore stock
            for item in order.items.select_related('meal').all():
                item.meal.__class__.objects.filter(pk=item.meal.pk).update(
                    available_quantity=item.meal.available_quantity + item.quantity
                )

        order.save()

        OrderStatusHistory.objects.create(
            order=order,
            from_status=old_status,
            to_status=new_status,
            changed_by=changed_by,
            note=note,
        )

        # Trigger notifications
        from apps.notifications.tasks import notify_order_status_change
        notify_order_status_change.delay(str(order.id), new_status)

        return order

    @staticmethod
    def _apply_promo(promo_code, subtotal: Decimal, user) -> Decimal:
        """Apply promo code and return discount amount."""
        from apps.promotions.services import PromoService
        return PromoService.calculate_discount(promo_code, subtotal, user)
