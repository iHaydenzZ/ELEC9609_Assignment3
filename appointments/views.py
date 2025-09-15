# appointments/views.py
from django.views.decorators.http import require_http_methods
from common.responses import ok, err
from common.exceptions import E_NOT_IMPLEMENTED

@require_http_methods(["POST"])
def create_appointment(request):
    return err(E_NOT_IMPLEMENTED, "Appointment creation not implemented yet", status=501)

@require_http_methods(["GET"])
def list_my_appointments(request):
    return ok(data=[], meta={"page": 1, "page_size": 10, "total": 0})
