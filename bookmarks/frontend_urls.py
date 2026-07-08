"""The human-facing single-page front end (kept separate from the API).

`ensure_csrf_cookie` guarantees Django sets the CSRF cookie so the page's
fetch() POST/PATCH/DELETE calls carry a valid token.
"""
from django.urls import path
from django.views.decorators.csrf import ensure_csrf_cookie
from django.shortcuts import render

from .models import Bookmark


@ensure_csrf_cookie
def dashboard(request):
    return render(request, 'bookmarks/index.html', {
        'statuses': Bookmark.Status.choices,
    })


urlpatterns = [
    path('', dashboard, name='dashboard'),
]
