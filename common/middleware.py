# common/middleware.py
from django.http import Http404
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils.deprecation import MiddlewareMixin
from django.utils import timezone

from .responses import err
from .exceptions import DomainError, E_NOT_FOUND, E_FORBIDDEN, E_VALIDATION

class ApiExceptionMiddleware(MiddlewareMixin):
    def process_exception(self, request, exception):
        if isinstance(exception, DomainError):
            return err(exception.code, exception.message, status=exception.status)
        if isinstance(exception, Http404):
            return err(E_NOT_FOUND, "Resource not found", status=404)
        if isinstance(exception, PermissionDenied):
            return err(E_FORBIDDEN, "Permission denied", status=403)
        if isinstance(exception, ValidationError):
            return err(E_VALIDATION, str(exception), status=400)
        # Return None → default Django error (for DEBUG True shows trace)
        return None

class SessionIdleTimeoutMiddleware(MiddlewareMixin):
    """
    Simple idle-timeout: if user is authenticated and idle too long, flush session.
    You can tune the timeout via settings.SESSION_COOKIE_AGE (seconds).
    """
    def process_request(self, request):
        if not request.user.is_authenticated:
            return

        now = timezone.now().timestamp()
        last = request.session.get("_last_touch", now)
        request.session["_last_touch"] = now

        # If idle longer than cookie age, log out
        max_age = request.session.get_session_cookie_age()
        if now - last > max_age:
            request.session.flush()
