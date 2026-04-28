from rest_framework.pagination import PageNumberPagination, CursorPagination
from rest_framework.response import Response


class StandardResultsSetPagination(PageNumberPagination):
    """Default pagination: 20 items/page, max 100."""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100
    page_query_param = 'page'

    def get_paginated_response(self, data):
        return Response({
            'count': self.page.paginator.count,
            'total_pages': self.page.paginator.num_pages,
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'page': self.page.number,
            'results': data,
        })

    def get_paginated_response_schema(self, schema):
        return {
            'type': 'object',
            'properties': {
                'count': {'type': 'integer'},
                'total_pages': {'type': 'integer'},
                'next': {'type': 'string', 'nullable': True},
                'previous': {'type': 'string', 'nullable': True},
                'page': {'type': 'integer'},
                'results': schema,
            },
        }


class SmallResultsSetPagination(StandardResultsSetPagination):
    page_size = 10


class LargeResultsSetPagination(StandardResultsSetPagination):
    page_size = 50
    max_page_size = 200


class MessageCursorPagination(CursorPagination):
    """Cursor-based pagination for real-time messages (most recent first)."""
    page_size = 30
    ordering = '-created_at'
    cursor_query_param = 'cursor'
