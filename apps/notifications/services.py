import logging
from django.utils import timezone
from apps.notifications.models import Notification, NotificationType

logger = logging.getLogger(__name__)


class NotificationService:
    """Handles in-app notifications and Firebase push notifications."""

    @staticmethod
    def create_notification(user, notification_type: str, title: str, body: str, data: dict = None) -> Notification:
        """Create an in-app notification."""
        notif = Notification.objects.create(
            user=user,
            notification_type=notification_type,
            title=title,
            body=body,
            data=data or {},
        )
        return notif

    @staticmethod
    def send_push(user, title: str, body: str, data: dict = None) -> bool:
        """Send a Firebase push notification."""
        if not user.fcm_token:
            return False

        try:
            import firebase_admin.messaging as fcm_messaging

            message = fcm_messaging.Message(
                notification=fcm_messaging.Notification(title=title, body=body),
                data={k: str(v) for k, v in (data or {}).items()},
                token=user.fcm_token,
                android=fcm_messaging.AndroidConfig(priority='high'),
                apns=fcm_messaging.APNSConfig(
                    payload=fcm_messaging.APNSPayload(
                        aps=fcm_messaging.Aps(sound='default', badge=1)
                    )
                ),
            )
            fcm_messaging.send(message)
            return True
        except Exception as exc:
            logger.warning("Push notification failed for user %s: %s", user.id, exc)
            return False

    @classmethod
    def notify(cls, user, notification_type: str, title: str, body: str, data: dict = None) -> Notification:
        """Create in-app notification AND attempt push."""
        notif = cls.create_notification(user, notification_type, title, body, data)
        push_ok = cls.send_push(user, title, body, data)
        notif.push_sent = push_ok
        if not push_ok:
            notif.push_error = 'Push skipped or failed'
        notif.save(update_fields=['push_sent', 'push_error'])
        return notif

    # --- Typed helpers ---

    @classmethod
    def notify_order_status(cls, order):
        """Notify buyer + seller when an order status changes."""
        messages = {
            'confirmed': ('Commande confirmée', f"Votre commande #{order.reference} a été confirmée."),
            'preparing': ('En préparation', f"#{order.reference} est en cours de préparation."),
            'ready': ('Commande prête', f"#{order.reference} est prête pour le retrait/livraison."),
            'picked_up': ('En livraison', f"#{order.reference} est en route vers vous."),
            'delivered': ('Livrée !', f"#{order.reference} a été livrée. Bon appétit !"),
            'cancelled': ('Annulée', f"La commande #{order.reference} a été annulée."),
        }
        status = order.status
        if status not in messages:
            return

        title, body = messages[status]

        type_map = {
            'confirmed': NotificationType.ORDER_CONFIRMED,
            'preparing': NotificationType.ORDER_PREPARING,
            'ready': NotificationType.ORDER_READY,
            'picked_up': NotificationType.ORDER_PICKED_UP,
            'delivered': NotificationType.ORDER_DELIVERED,
            'cancelled': NotificationType.ORDER_CANCELLED,
        }
        notif_type = type_map.get(status, NotificationType.SYSTEM)
        data = {'order_id': str(order.id), 'order_reference': order.reference}
        cls.notify(order.buyer, notif_type, title, body, data)
