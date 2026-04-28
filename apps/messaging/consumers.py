import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone

logger = logging.getLogger(__name__)


class ChatConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for real-time chat.
    URL pattern: ws/chat/<conversation_id>/
    """

    async def connect(self):
        self.conversation_id = self.scope['url_route']['kwargs']['conversation_id']
        self.room_group_name = f'chat_{self.conversation_id}'
        user = self.scope.get('user')

        if not user or not user.is_authenticated:
            await self.close(code=4001)
            return

        # Verify the user is a participant
        is_participant = await self._is_participant(user, self.conversation_id)
        if not is_participant:
            await self.close(code=4003)
            return

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()
        await self._update_read_status(user, self.conversation_id)

    async def disconnect(self, code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        try:
            data = json.loads(text_data)
        except (json.JSONDecodeError, TypeError):
            await self.send(text_data=json.dumps({'error': 'Invalid JSON'}))
            return

        message_type = data.get('type')
        user = self.scope['user']

        if message_type == 'chat.message':
            content = str(data.get('content', '')).strip()
            if not content:
                return
            message = await self._save_message(user, self.conversation_id, content)
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'chat_message',
                    'message_id': str(message.id),
                    'sender_id': str(user.id),
                    'sender_name': user.full_name,
                    'content': content,
                    'created_at': message.created_at.isoformat(),
                }
            )
        elif message_type == 'chat.read':
            await self._update_read_status(user, self.conversation_id)

    async def chat_message(self, event):
        """Broadcast a chat message to WebSocket clients."""
        await self.send(text_data=json.dumps({
            'type': 'chat.message',
            'message_id': event['message_id'],
            'sender_id': event['sender_id'],
            'sender_name': event['sender_name'],
            'content': event['content'],
            'created_at': event['created_at'],
        }))

    # --- DB helpers (sync → async via database_sync_to_async) ---

    @database_sync_to_async
    def _is_participant(self, user, conversation_id):
        from apps.messaging.models import Conversation
        return Conversation.objects.filter(id=conversation_id, participants=user).exists()

    @database_sync_to_async
    def _save_message(self, user, conversation_id, content):
        from apps.messaging.models import Conversation, Message
        convo = Conversation.objects.get(id=conversation_id)
        msg = Message.objects.create(conversation=convo, sender=user, content=content)
        convo.last_message_at = timezone.now()
        convo.save(update_fields=['last_message_at'])
        return msg

    @database_sync_to_async
    def _update_read_status(self, user, conversation_id):
        from apps.messaging.models import MessageReadStatus, Conversation
        try:
            convo = Conversation.objects.get(id=conversation_id)
            MessageReadStatus.objects.update_or_create(
                user=user, conversation=convo,
                defaults={'last_read_at': timezone.now()}
            )
        except Exception as exc:
            logger.warning("_update_read_status error: %s", exc)
