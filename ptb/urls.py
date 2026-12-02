from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from . import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", views.health, name="health"),
    path("", include("catalog.urls")),
]

if settings.DEBUG and hasattr(settings, "MEDIA_URL"):
    # On a laptop, serve uploaded covers from ./media. On AWS they come from S3.
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
