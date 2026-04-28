from celery import shared_task
from .services import MealService


@shared_task(name='apps.meals.tasks.activate_last_minute_deals')
def activate_last_minute_deals():
    count = MealService.activate_last_minute_deals()
    MealService.deactivate_expired_last_minute_deals()
    return f"Activated {count} last-minute deals."
