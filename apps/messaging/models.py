import uuid
from django.db import models
from core.models import TimeStampedModel


class Conversation(TimeStampedModel):
    """A chat thread between two users (buyer ↔ seller or buyer ↔ delivery)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    participants = models.ManyToManyField('accounts.User', related_name='conversations')
    order = models.ForeignKey(
        'orders.Order', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='conversations'
    )
    # For quick un-read count
    last_message_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'conversations'
        ordering = ['-last_message_at']

    def __str__(self):
        return f"Conversation {self.id}"


class Message(TimeStampedModel):
    """A single chat message within a conversation."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='sent_messages')
    content = models.TextField()
    # Optional image attachment
    attachment = models.ImageField(upload_to='messages/', null=True, blank=True)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        db_table = 'messages'
        ordering = ['created_at']

    def __str__(self):
        return f"Message from {self.sender.email} at {self.created_at}"


class MessageReadStatus(TimeStampedModel):
    """Tracks per-user read position in a conversation."""
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE)
    last_read_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'message_read_status'
        unique_together = ('user', 'conversation')
