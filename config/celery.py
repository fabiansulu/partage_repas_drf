import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.prod')

app = Celery('partage_repas')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()


# ============================================================
# Periodic Tasks (scheduled)
# ============================================================
app.conf.beat_schedule = {
    # Activate last-minute deals 2h before expiry
    'activate-last-minute-deals': {
        'task': 'apps.meals.tasks.activate_last_minute_deals',
        'schedule': crontab(minute='*/30'),
    },
    # Send weekly subscription reminders every Monday 9h
    'weekly-subscription-reminder': {
        'task': 'apps.promotions.tasks.send_weekly_subscription_reminder',
        'schedule': crontab(hour=9, minute=0, day_of_week='monday'),
    },
    # Loyalty points expiry check daily at midnight
    'loyalty-points-expiry': {
        'task': 'apps.promotions.tasks.expire_loyalty_points',
        'schedule': crontab(hour=0, minute=0),
    },
    # Delivery timeouts check every 5 minutes
    'delivery-timeout-check': {
        'task': 'apps.delivery.tasks.check_delivery_timeouts',
        'schedule': crontab(minute='*/5'),
    },
    # Generate daily admin reports at 6h
    'daily-admin-report': {
        'task': 'apps.admin_dashboard.tasks.generate_daily_report',
        'schedule': crontab(hour=6, minute=0),
    },
}


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
