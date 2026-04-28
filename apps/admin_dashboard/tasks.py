import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(queue='default')
def generate_daily_report():
    """
    Generate and email a daily KPI report to admins.
    Scheduled at 06:00 every day (see config/celery.py).
    """
    from django.utils import timezone
    from django.contrib.auth import get_user_model
    from django.db.models import Count, Sum
    from django.conf import settings
    from apps.orders.models import Order
    from apps.orders.constants import OrderStatus
    from apps.accounts.constants import UserRole
    from apps.notifications.tasks import send_email_task

    User = get_user_model()
    yesterday = timezone.now().date() - timezone.timedelta(days=1)
    yesterday_start = timezone.datetime.combine(yesterday, timezone.datetime.min.time()).replace(tzinfo=timezone.utc)
    yesterday_end = timezone.datetime.combine(yesterday, timezone.datetime.max.time()).replace(tzinfo=timezone.utc)

    orders_qs = Order.objects.filter(created_at__range=(yesterday_start, yesterday_end))
    stats = orders_qs.aggregate(
        total_orders=Count('id'),
        total_revenue=Sum('total_amount'),
        total_platform_fees=Sum('platform_fee'),
    )

    new_users = User.objects.filter(created_at__range=(yesterday_start, yesterday_end)).count()
    new_sellers = User.objects.filter(
        created_at__range=(yesterday_start, yesterday_end), role=UserRole.SELLER
    ).count()

    admin_emails = list(User.objects.filter(role=UserRole.ADMIN, is_active=True).values_list('email', flat=True))
    if not admin_emails:
        logger.warning("No admin emails found for daily report.")
        return

    send_email_task.delay(
        subject=f'[Partage Repas] Rapport quotidien — {yesterday}',
        template_name='admin_daily_report',
        context={
            'date': str(yesterday),
            'total_orders': stats['total_orders'] or 0,
            'total_revenue': str(stats['total_revenue'] or 0),
            'platform_fees': str(stats['total_platform_fees'] or 0),
            'new_users': new_users,
            'new_sellers': new_sellers,
        },
        recipient_list=admin_emails,
    )
    logger.info("Daily report sent to %d admins for %s", len(admin_emails), yesterday)
