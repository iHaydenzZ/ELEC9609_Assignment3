# accounts/views.py
from django.views.decorators.http import require_GET, require_POST
from common.responses import ok, err
from common.exceptions import E_NOT_IMPLEMENTED

@require_GET
def ping(request):
    return ok({"service": "dental", "version": "0.1"})

@require_POST
def login_placeholder(request):
    return err(E_NOT_IMPLEMENTED, "Auth not implemented yet", status=501)

@require_POST
def register_placeholder(request):
    return err(E_NOT_IMPLEMENTED, "Registration not implemented yet", status=501)
