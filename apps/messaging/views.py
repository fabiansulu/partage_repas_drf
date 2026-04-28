from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.messaging.models import Conversation, Message, MessageReadStatus
from apps.messaging.serializers import (
    ConversationSerializer,
    MessageSerializer,
    StartConversationSerializer,
)
from core.pagination import MessageCursorPagination

User = get_user_model()


class ConversationListView(generics.ListAPIView):
    """GET /messaging/conversations/ — list the user's conversations."""
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Conversation.objects
            .filter(participants=self.request.user)
            .prefetch_related('participants', 'messages')
            .order_by('-last_message_at')
        )


class ConversationStartView(APIView):
    """POST /messaging/conversations/ — create or retrieve a conversation."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = StartConversationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        recipient = get_object_or_404(User, id=data['recipient_id'])
        if recipient == request.user:
            return Response({'detail': 'Cannot start a conversation with yourself.'}, status=400)

        order_id = data.get('order_id')
        order = None
        if order_id:
            from apps.orders.models import Order
            order = get_object_or_404(Order, id=order_id)

        # Find existing conversation between the two users (optionally for the same order)
        convo_qs = Conversation.objects.filter(participants=request.user).filter(participants=recipient)
        if order:
            convo_qs = convo_qs.filter(order=order)
        convo = convo_qs.first()

        if not convo:
            convo = Conversation.objects.create(order=order)
            convo.participants.add(request.user, recipient)

        # Always send the initial message
        Message.objects.create(conversation=convo, sender=request.user, content=data['initial_message'])
        convo.last_message_at = timezone.now()
        convo.save(update_fields=['last_message_at'])

        return Response(ConversationSerializer(convo, context={'request': request}).data, status=201)


class MessageListView(generics.ListAPIView):
    """GET /messaging/conversations/<id>/messages/ — paginated message history."""
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = MessageCursorPagination

    def get_queryset(self):
        convo_id = self.kwargs['conversation_id']
        convo = get_object_or_404(Conversation, id=convo_id, participants=self.request.user)
        # Mark as read
        MessageReadStatus.objects.update_or_create(
            user=self.request.user, conversation=convo,
            defaults={'last_read_at': timezone.now()}
        )
        return Message.objects.filter(conversation=convo, is_deleted=False).select_related('sender')
