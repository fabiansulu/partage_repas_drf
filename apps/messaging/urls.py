from django.urls import path
from apps.messaging.views import ConversationListView, ConversationStartView, MessageListView

urlpatterns = [
    path('messaging/conversations/', ConversationListView.as_view(), name='conversation-list'),
    path('messaging/conversations/start/', ConversationStartView.as_view(), name='conversation-start'),
    path('messaging/conversations/<uuid:conversation_id>/messages/', MessageListView.as_view(), name='message-list'),
]
