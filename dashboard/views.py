# dashboard/views.py
from django.shortcuts import render
from django.http import HttpResponse

def index(request):
    # Placeholder: later replace with a real user-facing admin panel (NOT Django admin)
    return HttpResponse("Dashboard placeholder (user-facing admin panel will be here).")
