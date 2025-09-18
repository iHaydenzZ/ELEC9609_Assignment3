# common/http.py
from django.http import HttpRequest
from typing import Optional

def get_int(request: HttpRequest, key: str, default: int,
            lo: Optional[int] = None, hi: Optional[int] = None) -> int:
    """Parse int query param with bounds."""
    try:
        v = int(request.GET.get(key, default))
    except (TypeError, ValueError):
        v = default
    if lo is not None: v = max(lo, v)
    if hi is not None: v = min(hi, v)
    return v

def get_str(request: HttpRequest, key: str, default: str = "") -> str:
    """Parse str query param, strip spaces."""
    return (request.GET.get(key, default) or "").strip()

def paginate_qs(qs, page: int, page_size: int):
    """Slice queryset and return (items, meta)."""
    total = qs.count()
    start = (page - 1) * page_size
    end = start + page_size
    return qs[start:end], {"page": page, "page_size": page_size, "total": total}
