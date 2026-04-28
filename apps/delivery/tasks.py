from celery import shared_task
import logging

logger = logging.getLogger('apps.delivery')


@shared_task(name='apps.delivery.tasks.check_delivery_timeouts')
def check_delivery_timeouts():
    """
    Cancel deliveries that have been unaccepted for more than 10 minutes.
    """
    from django.utils import timezone
    from datetime import timedelta
    from .models import DeliveryAssignment, DeliveryStatus

    timeout_threshold = timezone.now() - timedelta(minutes=10)
    timed_out = DeliveryAssignment.objects.filter(
        status=DeliveryStatus.ASSIGNED,
        created_at__lt=timeout_threshold,
    )
    count = timed_out.count()
    for assignment in timed_out:
        assignment.status = DeliveryStatus.REJECTED
        assignment.rejection_reason = "Timeout - pas de réponse du livreur."
        assignment.save(update_fields=['status', 'rejection_reason'])
        # Try to reassign
        try:
            from .services import DeliveryService
            DeliveryService.assign_delivery(assignment.order)
        except Exception:
            pass

    logger.info("Checked delivery timeouts: %d timed out.", count)
    return count
