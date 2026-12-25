"""URLconf de pruebas con una vista que falla y otra que responde bien."""

from django.http import HttpResponse
from django.urls import path


def rota(request):
    raise RuntimeError("fallo-de-prueba")


def bien(request):
    return HttpResponse("ok")


urlpatterns = [
    path("rota/", rota),
    path("bien/", bien),
]
