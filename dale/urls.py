from django.contrib import admin
from django.urls import path

from salud.views import salud

urlpatterns = [
    path("salud/", salud, name="salud"),
    path("admin/", admin.site.urls),
]
