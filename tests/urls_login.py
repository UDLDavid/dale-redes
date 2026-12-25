"""URLconf de pruebas: el admin y un `LoginView` propio, para probar el límite en ambos."""

from django.contrib import admin
from django.contrib.auth.views import LoginView
from django.urls import path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("entrar/", LoginView.as_view(template_name="admin/login.html")),
]
