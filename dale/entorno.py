"""Lectura de variables de entorno."""

import os

from django.core.exceptions import ImproperlyConfigured

_VERDADEROS = {"1", "true", "si", "sí", "on"}
_FALSOS = {"0", "false", "no", "off"}


def leer_bool(nombre: str, defecto: bool = False) -> bool:
    """Lee una variable booleana: 1/0, true/false, si/no, on/off (sin mayúsculas)."""
    crudo = os.environ.get(nombre)
    if crudo is None or crudo.strip() == "":
        return defecto
    valor = crudo.strip().lower()
    if valor in _VERDADEROS:
        return True
    if valor in _FALSOS:
        return False
    raise ImproperlyConfigured(
        f"{nombre}={crudo!r} no es un valor booleano válido (usa 1/0, true/false, si/no, on/off)"
    )


def leer_lista(nombre: str, defecto: str = "") -> list[str]:
    """Lee una lista separada por comas, sin espacios ni elementos vacíos."""
    crudo = os.environ.get(nombre, defecto)
    return [elemento.strip() for elemento in crudo.split(",") if elemento.strip()]
