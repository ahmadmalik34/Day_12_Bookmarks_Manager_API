"""Root URL configuration for the Bookmarks Manager API project.

The whole API lives under /api/ (see bookmarks/urls.py, wired by a router).
`/` serves the dashboard front end that consumes that API, and DRF's
login/logout views power the browsable API session.
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('bookmarks.urls')),
    path('api-auth/', include('rest_framework.urls')),  # browsable-API login
    path('', include('bookmarks.frontend_urls')),
]
