"""Ajustes de axes: sin IP ni agente."""


def ip_fija(request) -> str:
    """IP única para todos los intentos: DALE no guarda direcciones.

    Nunca `None`: con `NULL`, la restricción única de axes no se cumple en Postgres
    y dos fallos simultáneos abrirían un hueco sin límite.
    """
    return "0.0.0.0"
