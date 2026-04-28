import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework.exceptions import (
    AuthenticationFailed, NotAuthenticated, PermissionDenied,
    NotFound, ValidationError, Throttled,
)

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Custom exception handler that returns consistent JSON error responses.
    Format: {"error": {"code": "...", "message": "...", "details": {...}}}
    """
    # Convert Django exceptions to DRF exceptions
    if isinstance(exc, DjangoValidationError):
        exc = ValidationError(detail=exc.message_dict if hasattr(exc, 'message_dict') else exc.messages)

    if isinstance(exc, Http404):
        exc = NotFound()

    response = exception_handler(exc, context)

    if response is not None:
        error_code = _get_error_code(exc)
        error_message = _get_error_message(exc, response)

        response.data = {
            'error': {
                'code': error_code,
                'message': error_message,
                'details': _get_details(exc, response),
                'status_code': response.status_code,
            }
        }
        logger.warning(
            "API Error: %s | %s | %s",
            error_code, error_message, context.get('request', {})
        )

    return response


def _get_error_code(exc):
    code_map = {
        AuthenticationFailed: 'authentication_failed',
        NotAuthenticated: 'not_authenticated',
        PermissionDenied: 'permission_denied',
        NotFound: 'not_found',
        ValidationError: 'validation_error',
        Throttled: 'throttled',
    }
    for exc_class, code in code_map.items():
        if isinstance(exc, exc_class):
            return code
    return getattr(exc, 'default_code', 'error')


def _get_error_message(exc, response):
    if isinstance(exc, ValidationError):
        return 'Les données fournies sont invalides.'
    if hasattr(exc, 'detail'):
        detail = exc.detail
        if isinstance(detail, list) and len(detail) > 0:
            return str(detail[0])
        if isinstance(detail, str):
            return detail
    return 'Une erreur est survenue.'


def _get_details(exc, response):
    if isinstance(exc, ValidationError):
        return exc.detail
    if isinstance(exc, Throttled):
        return {'wait': exc.wait}
    return {}


class ServiceError(Exception):
    """Base exception for business logic errors."""
    def __init__(self, message: str, code: str = 'service_error', status_code: int = 400):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(message)


class PaymentError(ServiceError):
    def __init__(self, message: str, code: str = 'payment_error'):
        super().__init__(message, code, status_code=402)


class InsufficientStockError(ServiceError):
    def __init__(self, message: str = 'Stock insuffisant.'):
        super().__init__(message, 'insufficient_stock', status_code=409)


class OrderStateError(ServiceError):
    def __init__(self, message: str):
        super().__init__(message, 'order_state_error', status_code=409)


class DeliveryUnavailableError(ServiceError):
    def __init__(self, message: str = 'Aucun livreur disponible.'):
        super().__init__(message, 'delivery_unavailable', status_code=503)
