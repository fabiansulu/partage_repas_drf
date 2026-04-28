import time
import logging
import json
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger('apps.audit')
request_logger = logging.getLogger('apps.requests')


class RequestLoggingMiddleware(MiddlewareMixin):
    """Log all API requests with timing information."""

    def process_request(self, request):
        request._start_time = time.monotonic()

    def process_response(self, request, response):
        if request.path.startswith('/api/'):
            duration_ms = (time.monotonic() - getattr(request, '_start_time', time.monotonic())) * 1000
            request_logger.info(
                '%(method)s %(path)s %(status)s %(duration).1fms %(user)s',
                {
                    'method': request.method,
                    'path': request.path,
                    'status': response.status_code,
                    'duration': duration_ms,
                    'user': getattr(request.user, 'id', 'anon'),
                }
            )
        return response


class AuditLogMiddleware(MiddlewareMixin):
    """
    Write audit log for write operations on sensitive endpoints.
    Stored in DB via AuditLog model.
    """
    SENSITIVE_PATHS = ['/api/v1/auth/', '/api/v1/admin/', '/api/v1/payments/']
    WRITE_METHODS = ('POST', 'PUT', 'PATCH', 'DELETE')

    def process_response(self, request, response):
        from apps.admin_dashboard.models import AuditLog  # lazy import
        if (
            request.method in self.WRITE_METHODS
            and any(request.path.startswith(p) for p in self.SENSITIVE_PATHS)
            and hasattr(request, 'user')
            and request.user.is_authenticated
        ):
            try:
                AuditLog.objects.create(
                    user=request.user,
                    action=request.method,
                    resource=request.path,
                    ip_address=_get_client_ip(request),
                    status_code=response.status_code,
                )
            except Exception:
                pass  # Never break the request because of audit logging
        return response


def _get_client_ip(request) -> str:
    """Extract real client IP (handle reverse proxies)."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '')
