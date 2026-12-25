"""Ajustes de axes: sin IP ni agente."""

from dale.registro import escapar


def ip_fija(request) -> str:
    """IP única para todos los intentos: DALE no guarda direcciones.

    Nunca `None`: con `NULL`, la restricción única de axes no se cumple en Postgres
    y dos fallos simultáneos abrirían un hueco sin límite.
    """
    return "0.0.0.0"


def cliente_para_log(username, ip_address, user_agent, path_info, request) -> str:
    """Cadena de axes para los logs: usuario y ruta escapados, sin IP ni agente."""
    if isinstance(path_info, (tuple, list)):
        path_info = path_info[0] if path_info else None
    return f'usuario "{escapar(username or "")}" en {escapar(path_info or "")}'
