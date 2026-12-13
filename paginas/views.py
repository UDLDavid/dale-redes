from django.conf import settings
from django.contrib.auth.decorators import login_not_required
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_safe


@login_not_required
@csrf_exempt  # solo lectura: así un POST da 405 y no 403
@require_safe  # el rastreador de Meta puede pedir la página con HEAD
def privacidad(request) -> HttpResponse:
    return render(
        request,
        "paginas/privacidad.html",
        {"contacto": settings.DALE_CONTACTO_PRIVACIDAD},
    )
