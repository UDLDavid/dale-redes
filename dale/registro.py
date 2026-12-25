"""Registro de accesos."""

import logging
import time

logger = logging.getLogger("dale.accesos")


def _escapar(valor: str) -> str:
    """Escapa saltos de línea y no ASCII, como `django.utils.log.log_response`."""
    return valor.encode("unicode_escape").decode("ascii")


class RegistroDeAccesos:
    """Una línea por petición: sin IP, agente ni cadena de consulta, como Caddy."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        inicio = time.monotonic()
        response = self.get_response(request)
        if request.path != "/salud/":
            ms = int((time.monotonic() - inicio) * 1000)
            logger.info(
                "%s %s %s %dms",
                _escapar(request.method),
                _escapar(request.path),
                response.status_code,
                ms,
            )
        return response
