from rest_framework import serializers
from apps.messaging.models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.full_name', read_only=True)
    sender_id = serializers.UUIDField(source='sender.id', read_only=True)

    class Meta:
        model = Message
        fields = ['id', 'sender_id', 'sender_name', 'content', 'attachment', 'created_at']
        read_only_fields = ['id', 'sender_id', 'sender_name', 'created_at']


class ConversationSerializer(serializers.ModelSerializer):
    participants = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = ['id', 'participants', 'order', 'last_message_at', 'unread_count', 'last_message', 'created_at']
        read_only_fields = fields

    def get_participants(self, obj):
        return [
            {'id': str(u.id), 'full_name': u.full_name, 'avatar': u.avatar.url if u.avatar else None}
            for u in obj.participants.all()
        ]

    def get_unread_count(self, obj):
        user = self.context['request'].user
        from apps.messaging.models import MessageReadStatus
        try:
            read_status = MessageReadStatus.objects.get(user=user, conversation=obj)
            return obj.messages.filter(created_at__gt=read_status.last_read_at).exclude(sender=user).count()
        except MessageReadStatus.DoesNotExist:
            return obj.messages.exclude(sender=user).count()

    def get_last_message(self, obj):
        msg = obj.messages.last()
        if msg:
            return {'content': msg.content, 'sender_id': str(msg.sender_id), 'created_at': msg.created_at.isoformat()}
        return None


class StartConversationSerializer(serializers.Serializer):
    recipient_id = serializers.UUIDField()
    order_id = serializers.UUIDField(required=False, allow_null=True)
    initial_message = serializers.CharField(max_length=2000)
