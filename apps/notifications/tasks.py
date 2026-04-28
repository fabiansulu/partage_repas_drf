import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60, queue='notifications')
def notify_order_status_change(self, order_id: str):
    """Notify buyer (and optionally seller) of order status change."""
    try:
        from apps.orders.models import Order
        from apps.notifications.services import NotificationService

        order = Order.objects.select_related('buyer').get(id=order_id)
        NotificationService.notify_order_status(order)
    except Exception as exc:
        logger.error("notify_order_status_change failed for order %s: %s", order_id, exc)
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60, queue='notifications')
def send_push_notification_task(self, user_id: str, title: str, body: str, data: dict = None):
    """Send a push notification to a single user."""
    try:
        from django.contrib.auth import get_user_model
        from apps.notifications.services import NotificationService

        User = get_user_model()
        user = User.objects.get(id=user_id)
        NotificationService.send_push(user, title, body, data or {})
    except Exception as exc:
        logger.error("send_push_notification_task failed for user %s: %s", user_id, exc)
        raise self.retry(exc=exc)


@shared_task(queue='emails')
def send_email_task(subject: str, template_name: str, context: dict, recipient_list: list):
    """Async email sending via Django's email backend."""
    try:
        from django.core.mail import EmailMultiAlternatives
        from django.template.loader import render_to_string
        from django.conf import settings

        html_body = render_to_string(f'emails/{template_name}.html', context)
        text_body = render_to_string(f'emails/{template_name}.txt', context)

        email = EmailMultiAlternatives(
            subject=subject,
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=recipient_list,
        )
        email.attach_alternative(html_body, 'text/html')
        email.send()
    except Exception as exc:
        logger.error("send_email_task failed: %s", exc)
        raise
