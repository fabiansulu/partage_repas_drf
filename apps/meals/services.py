from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from django.conf import settings
from .models import Meal, MealStatus
import logging

logger = logging.getLogger('apps.meals')


class MealService:

    @staticmethod
    def activate_last_minute_deals():
        """
        SCHEDULED TASK: Auto-apply last-minute discount to meals
        that are nearing their availability window end.
        Triggered every 30 minutes by Celery beat.
        """
        if not settings.ENABLE_LAST_MINUTE_DEALS:
            return 0

        now = timezone.now()
        discount_pct = settings.LAST_MINUTE_DISCOUNT_PERCENT
        # Find meals available today but closing in < 2 hours
        target_time = (now + timezone.timedelta(hours=2)).time()
        meals = Meal.objects.filter(
            status=MealStatus.ACTIVE,
            is_last_minute=False,
            available_quantity__gt=0,
            available_until__lte=target_time,
            available_until__gte=now.time(),
        )
        count = 0
        for meal in meals:
            with transaction.atomic():
                meal.is_last_minute = True
                meal.last_minute_original_price = meal.price
                meal.last_minute_discount_percent = discount_pct
                meal.last_minute_expires_at = timezone.make_aware(
                    timezone.datetime.combine(now.date(), meal.available_until)
                )
                meal.save(update_fields=[
                    'is_last_minute', 'last_minute_original_price',
                    'last_minute_discount_percent', 'last_minute_expires_at',
                ])
                count += 1
        logger.info("Activated %d last-minute deals.", count)
        return count

    @staticmethod
    def deactivate_expired_last_minute_deals():
        """Clean up expired last-minute deals."""
        expired = Meal.objects.filter(
            is_last_minute=True,
            last_minute_expires_at__lt=timezone.now()
        )
        count = expired.update(
            is_last_minute=False,
            last_minute_discount_percent=0,
            last_minute_expires_at=None,
        )
        return count

    @staticmethod
    def update_meal_stats(meal: Meal, new_rating: Decimal = None, increment_orders: bool = False):
        """Update denormalized meal stats."""
        update_fields = []
        if increment_orders:
            Meal.objects.filter(pk=meal.pk).update(total_orders=Meal.objects.filter(pk=meal.pk).values('total_orders')[0]['total_orders'] + 1)
            update_fields.append('total_orders')
        if new_rating:
            # Incremental average
            n = meal.total_ratings
            meal.average_rating = (meal.average_rating * n + new_rating) / (n + 1)
            meal.total_ratings = n + 1
            meal.save(update_fields=['average_rating', 'total_ratings'])
