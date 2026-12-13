from django.contrib import admin
from django.urls import path

from paginas.views import privacidad
from salud.views import salud

urlpatterns = [
    path("salud/", salud, name="salud"),
    path("privacidad/", privacidad, name="privacidad"),
    path("admin/", admin.site.urls),
]
