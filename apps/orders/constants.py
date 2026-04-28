from django.db import models


class OrderStatus(models.TextChoices):
    PENDING = 'pending', 'En attente'
    CONFIRMED = 'confirmed', 'Confirmée'
    PREPARING = 'preparing', 'En préparation'
    READY = 'ready', 'Prête'
    PICKED_UP = 'picked_up', 'En cours de livraison'
    DELIVERED = 'delivered', 'Livrée'
    CANCELLED = 'cancelled', 'Annulée'
    REFUNDED = 'refunded', 'Remboursée'


# Valid transitions
ORDER_STATUS_TRANSITIONS = {
    OrderStatus.PENDING: [OrderStatus.CONFIRMED, OrderStatus.CANCELLED],
    OrderStatus.CONFIRMED: [OrderStatus.PREPARING, OrderStatus.CANCELLED],
    OrderStatus.PREPARING: [OrderStatus.READY, OrderStatus.CANCELLED],
    OrderStatus.READY: [OrderStatus.PICKED_UP],
    OrderStatus.PICKED_UP: [OrderStatus.DELIVERED],
    OrderStatus.DELIVERED: [OrderStatus.REFUNDED],
    OrderStatus.CANCELLED: [],
    OrderStatus.REFUNDED: [],
}


class OrderType(models.TextChoices):
    DELIVERY = 'delivery', 'Livraison'
    PICKUP = 'pickup', 'Retrait'
    SOLIDARITY = 'solidarity', 'Solidaire'
