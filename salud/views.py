import logging

from django.contrib.auth.decorators import login_not_required
from django.core.exceptions import ImproperlyConfigured
from django.db import Error, connection, transaction
from django.http import JsonResponse
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)


def comprobar_base(consulta: str = "SELECT 1", espera_ms: int = 3000) -> bool:
    """Ejecuta una consulta trivial con tiempo de espera; False si la base falla o se cuelga.

    El tiempo de espera es local a la transacción (`SET LOCAL`): no afecta a migraciones
    ni a otras consultas. Una configuración de base incompleta también cuenta como fallo.
    """
    try:
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(f"SET LOCAL statement_timeout = {int(espera_ms)}")
            cursor.execute(consulta)
            cursor.fetchone()
    except (Error, ImproperlyConfigured) as exc:
        # ImproperlyConfigured: configuración de la base incompleta (p. ej. POSTGRES_DB vacío)
        logger.warning("La base no responde: %s: %s", type(exc).__name__, exc)
        return False
    return True


@login_not_required
@require_GET
def salud(request):
    if comprobar_base():
        return JsonResponse({"ok": True})
    return JsonResponse({"ok": False}, status=503)
