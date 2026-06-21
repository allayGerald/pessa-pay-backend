from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler as drf_exception_handler


class DomainError(APIException):
    """Base class for business-rule errors with a stable machine code."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "domain_error"
    default_detail = "Request could not be processed."

    def __init__(self, message=None, code=None, status_code=None):
        self.code = code or self.default_code
        if status_code is not None:
            self.status_code = status_code
        super().__init__(message or self.default_detail)


class InsufficientFunds(DomainError):
    default_code = "insufficient_funds"
    default_detail = "Wallet balance is insufficient for this transaction."


class WalletFrozen(DomainError):
    default_code = "wallet_frozen"
    default_detail = "This wallet is frozen and cannot transact."


def _extract_field_errors(detail):
    """Flatten a DRF serializer error structure into {field: message}."""
    if not isinstance(detail, dict):
        return None
    field_errors = {}
    for field, value in detail.items():
        if isinstance(value, (list, tuple)) and value:
            field_errors[field] = str(value[0])
        else:
            field_errors[field] = str(value)
    return field_errors or None


def envelope_exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    if response is None:
        return None

    code = getattr(exc, "code", None) or getattr(exc, "default_code", "error")
    detail = response.data

    field_errors = _extract_field_errors(detail)
    if field_errors and set(field_errors) - {"detail"}:
        message = "Validation failed."
    elif isinstance(detail, dict) and "detail" in detail:
        message = str(detail["detail"])
        field_errors = None
    else:
        message = str(detail)

    error = {"code": str(code), "message": message}
    if field_errors:
        error["field_errors"] = field_errors

    response.data = {"success": False, "error": error}
    response._envelope_done = True
    return response
