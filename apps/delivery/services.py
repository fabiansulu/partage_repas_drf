from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from django.contrib.gis.geos import Point
from django.contrib.gis.measure import Distance
from .models import DeliveryAssignment, DeliveryTracking, DeliveryStatus
from core.exceptions import DeliveryUnavailableError, OrderStateError
import logging

logger = logging.getLogger('apps.delivery')


class DeliveryService:

    @staticmethod
    def find_available_delivery_person(order):
        """
        Find the nearest available delivery person to the seller.
        Returns the first available one within 10km.
        """
        from apps.accounts.models import DeliveryProfile
        from django.contrib.gis.db.models.functions import Distance as DistanceFunc

        seller_location = order.seller.location
        if not seller_location:
            raise DeliveryUnavailableError("Localisation du vendeur inconnue.")

        available = (
            DeliveryProfile.objects.filter(is_available=True, current_location__isnull=False)
            .select_related('user')
            .annotate(distance=DistanceFunc('current_location', seller_location))
            .filter(current_location__distance_lte=(seller_location, Distance(km=10)))
            .order_by('distance')
        )
        if not available.exists():
            raise DeliveryUnavailableError()
        return available.first().user

    @staticmethod
    @transaction.atomic
    def assign_delivery(order, delivery_person=None) -> DeliveryAssignment:
        """Assign an order to a delivery person."""
        if delivery_person is None:
            delivery_person = DeliveryService.find_available_delivery_person(order)

        assignment = DeliveryAssignment.objects.create(
            order=order,
            delivery_person=delivery_person,
            delivery_fee=order.delivery_fee,
        )
        # Mark delivery person as unavailable
        from apps.accounts.models import DeliveryProfile
        DeliveryProfile.objects.filter(user=delivery_person).update(is_available=False)

        # Push notification to delivery person
        from apps.notifications.tasks import send_push_notification_task
        send_push_notification_task.delay(
            user_id=str(delivery_person.id),
            title="Nouvelle livraison disponible!",
            body=f"Commande #{order.reference} à récupérer.",
            data={'type': 'delivery_assigned', 'assignment_id': str(assignment.id)},
        )

        logger.info("Order %s assigned to delivery person %s.", order.reference, delivery_person.email)
        return assignment

    @staticmethod
    @transaction.atomic
    def accept_delivery(assignment_id: str, delivery_person) -> DeliveryAssignment:
        assignment = DeliveryAssignment.objects.select_related('order').get(
            pk=assignment_id,
            delivery_person=delivery_person,
            status=DeliveryStatus.PENDING,
        )
        assignment.status = DeliveryStatus.ACCEPTED
        assignment.accepted_at = timezone.now()
        assignment.save(update_fields=['status', 'accepted_at'])

        # Transition order to picked_up when delivery person arrives
        return assignment

    @staticmethod
    @transaction.atomic
    def reject_delivery(assignment_id: str, delivery_person, reason: str = '') -> DeliveryAssignment:
        assignment = DeliveryAssignment.objects.get(
            pk=assignment_id, delivery_person=delivery_person, status=DeliveryStatus.PENDING
        )
        assignment.status = DeliveryStatus.REJECTED
        assignment.rejected_at = timezone.now()
        assignment.rejection_reason = reason
        assignment.save(update_fields=['status', 'rejected_at', 'rejection_reason'])

        # Mark delivery person available again
        from apps.accounts.models import DeliveryProfile
        DeliveryProfile.objects.filter(user=delivery_person).update(is_available=True)

        # Try to find another delivery person
        try:
            DeliveryService.assign_delivery(assignment.order)
        except DeliveryUnavailableError:
            pass

        return assignment

    @staticmethod
    def update_location(delivery_person, lat: float, lng: float, **kwargs) -> None:
        """Update delivery person's real-time location."""
        from apps.accounts.models import DeliveryProfile
        from django.utils import timezone as tz

        point = Point(lng, lat, srid=4326)
        DeliveryProfile.objects.filter(user=delivery_person).update(
            current_location=point,
            last_location_update=tz.now(),
        )
        delivery_person.location = point
        delivery_person.save(update_fields=['location'])

        # Store tracking point if actively delivering
        active_assignment = DeliveryAssignment.objects.filter(
            delivery_person=delivery_person,
            status__in=[DeliveryStatus.ACCEPTED, DeliveryStatus.EN_ROUTE_PICKUP,
                        DeliveryStatus.PICKED_UP, DeliveryStatus.EN_ROUTE_DELIVERY]
        ).first()

        if active_assignment:
            DeliveryTracking.objects.create(
                assignment=active_assignment,
                location=point,
                speed_kmh=kwargs.get('speed_kmh'),
                heading_degrees=kwargs.get('heading'),
                accuracy_meters=kwargs.get('accuracy'),
            )
            # Broadcast via WebSocket
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            channel_layer = get_channel_layer()
            async_to_sync(channel_layer.group_send)(
                f"order_{active_assignment.order_id}",
                {
                    'type': 'delivery_location_update',
                    'lat': lat,
                    'lng': lng,
                    'assignment_id': str(active_assignment.id),
                }
            )
