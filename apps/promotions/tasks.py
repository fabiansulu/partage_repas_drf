import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(queue='default')
def expire_loyalty_points():
    """Expire loyalty points that are past their expiry date. Scheduled daily."""
    from apps.promotions.services import LoyaltyService
    LoyaltyService.expire_old_points()
    logger.info("Loyalty points expiry task completed.")


@shared_task(queue='emails')
def send_weekly_subscription_reminder():
    """
    Remind buyers of their active weekly subscriptions.
    Scheduled every Monday at 09:00 (see config/celery.py).
    """
    from apps.meals.models import WeeklySubscription
    from apps.notifications.services import NotificationService
    from apps.notifications.models import NotificationType

    active = WeeklySubscription.objects.filter(is_active=True).select_related('buyer', 'seller')
    count = 0
    for sub in active:
        NotificationService.notify(
            user=sub.buyer,
            notification_type=NotificationType.SYSTEM,
            title='Rappel abonnement hebdomadaire',
            body=f'Votre abonnement repas avec {sub.seller.full_name} reprend cette semaine !',
            data={'subscription_id': str(sub.id)},
        )
        count += 1
    logger.info("Weekly subscription reminders sent: %d", count)
