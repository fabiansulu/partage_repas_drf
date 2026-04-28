from drf_spectacular.utils import extend_schema
from rest_framework import viewsets, permissions, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response

from core.permissions import IsDelivery, IsOrderParticipant
from .models import DeliveryAssignment, DeliveryTracking
from .serializers import (
    DeliveryAssignmentSerializer, DeliveryTrackingSerializer,
    UpdateLocationSerializer, ToggleAvailabilitySerializer,
)
from .services import DeliveryService


@extend_schema(tags=['delivery'])
class DeliveryAssignmentViewSet(viewsets.ReadOnlyModelViewSet):
    """Delivery person manages their assignments."""
    serializer_class = DeliveryAssignmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsDelivery]

    def get_queryset(self):
        return DeliveryAssignment.objects.filter(
            delivery_person=self.request.user
        ).select_related('order').prefetch_related('tracking_points').order_by('-created_at')

    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        """Accept a delivery assignment."""
        try:
            assignment = DeliveryService.accept_delivery(pk, request.user)
            return Response(DeliveryAssignmentSerializer(assignment).data)
        except (DeliveryAssignment.DoesNotExist, Exception) as e:
            return Response({'error': {'message': str(e)}}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject a delivery assignment."""
        reason = request.data.get('reason', '')
        try:
            assignment = DeliveryService.reject_delivery(pk, request.user, reason)
            return Response(DeliveryAssignmentSerializer(assignment).data)
        except (DeliveryAssignment.DoesNotExist, Exception) as e:
            return Response({'error': {'message': str(e)}}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def update_location(self, request):
        """Update delivery person's real-time GPS location."""
        serializer = UpdateLocationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        DeliveryService.update_location(request.user, **serializer.validated_data)
        return Response({'message': "Localisation mise à jour."})

    @action(detail=False, methods=['post'])
    def toggle_availability(self, request):
        """Toggle delivery person availability."""
        serializer = ToggleAvailabilitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from apps.accounts.models import DeliveryProfile
        DeliveryProfile.objects.filter(user=request.user).update(
            is_available=serializer.validated_data['is_available']
        )
        return Response({'is_available': serializer.validated_data['is_available']})


@extend_schema(tags=['delivery'])
class OrderTrackingView(generics.RetrieveAPIView):
    """
    Get real-time tracking for an order.
    Accessible by buyer, seller, and delivery person.
    """
    serializer_class = DeliveryAssignmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        order_id = self.kwargs['order_id']
        return DeliveryAssignment.objects.select_related('order', 'delivery_person').prefetch_related('tracking_points').get(order_id=order_id)

    def retrieve(self, request, *args, **kwargs):
        try:
            assignment = self.get_object()
            # Check permission: only order participants
            order = assignment.order
            user = request.user
            if not (
                user.role == 'admin'
                or order.buyer == user
                or order.seller == user
                or assignment.delivery_person == user
            ):
                return Response({'error': {'message': "Accès refusé."}}, status=status.HTTP_403_FORBIDDEN)
            return Response(DeliveryAssignmentSerializer(assignment).data)
        except DeliveryAssignment.DoesNotExist:
            return Response({'error': {'message': "Livraison introuvable."}}, status=status.HTTP_404_NOT_FOUND)
