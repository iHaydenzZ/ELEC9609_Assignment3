# common/responses.py
from django.http import JsonResponse

def ok(data=None, meta=None, status=200):
    payload = {"ok": True, "data": data if data is not None else {}}
    if meta:
        payload["meta"] = meta
    return JsonResponse(payload, status=status)

def err(code: str, message: str, status: int = 400):
    return JsonResponse({"ok": False, "error": {"code": code, "message": message}}, status=status)
