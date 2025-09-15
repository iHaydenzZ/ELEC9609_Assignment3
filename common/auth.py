# common/auth.py
from functools import wraps
from django.http import HttpRequest
from common.responses import err
from common.exceptions import E_AUTH_REQUIRED, E_FORBIDDEN

def require_auth(view):
    """ Decorator to require authentication; returns 401 if not authenticated. """
    @wraps(view)
    def _wrap(request: HttpRequest, *args, **kwargs):
        if not request.user.is_authenticated:
            return err(E_AUTH_REQUIRED, "Login required", status=401)
        return view(request, *args, **kwargs)
    return _wrap

def require_role(*roles: str):
    """ Decorator to require user role; returns 403 if not authorized. """
    def deco(view):
        @wraps(view)
        def _wrap(request: HttpRequest, *args, **kwargs):
            if not request.user.is_authenticated:
                return err(E_AUTH_REQUIRED, "Login required", status=401)
            user_role = getattr(request.user, "role", None)
            if user_role not in roles:
                return err(E_FORBIDDEN, "Forbidden", status=403)
            return view(request, *args, **kwargs)
        return _wrap
    return deco

# convenience wrappers
def require_patient(view):
    return require_role("PATIENT")(view)

def require_doctor(view):
    return require_role("DOCTOR")(view)
