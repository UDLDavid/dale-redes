"""Qué recibe Docker al construir: ni volcados ni copias del .env, y sí todo el código de la web."""

import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent

# Misma lista que tests/comprobar_imagen.sh: si cambia una, cambia la otra.
TRAMPAS = (
    "dale.dump",
    "copia.sql",
    ".env",
    ".env.bak",
    ".env~",
    "dale/olvidado.dump",
    "dale/.env.bak",
    "dale/copia.backup",
    "paginas/datos.tar",
    "paginas/templates/x.sql.gz",
    "docker/dump.sql",
    "dale/__pycache__/settings.cpython-312.pyc",
)
ENTRAN_AUNQUE_SEAN_NUEVOS = ("paginas/migrations/0001_prueba.py",)
FUERA_DE_LA_IMAGEN = (
    "docs/",
    "tests/",
    ".github/",
    ".claude/",
    ".dockerignore",
    ".gitignore",
    ".env.example",
    "AGENTS.md",
    "README.md",
    "LICENSE",
    "Dockerfile",
    "compose.yaml",
    "compose.produccion.yaml",
    "servidor/",
)


def _responde(*orden: str) -> bool:
    try:
        r = subprocess.run(orden, capture_output=True)
    except FileNotFoundError:
        return False
    return r.returncode == 0


pytestmark = pytest.mark.skipif(
    not (_responde("docker", "info") and _responde("docker", "buildx", "version")),
    reason="hace falta el daemon de docker con BuildKit",
)


def _seguidos() -> list[str]:
    r = subprocess.run(["git", "ls-files", "-z"], cwd=RAIZ, capture_output=True, check=True)
    return [f for f in r.stdout.decode().split("\0") if f and (RAIZ / f).is_file()]


@pytest.fixture(scope="module")
def contexto(tmp_path_factory) -> set[str]:
    """Rutas (POSIX, relativas) que Docker recibe al construir una copia con trampas."""
    base = tmp_path_factory.mktemp("contexto")
    copia, salida = base / "copia", base / "salida"
    for f in _seguidos():
        destino = copia / f
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(RAIZ / f, destino)
    for f in TRAMPAS + ENTRAN_AUNQUE_SEAN_NUEVOS:
        destino = copia / f
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.touch()
    subprocess.run(
        ["docker", "build", "-q", "-f", "-", "--output", f"type=local,dest={salida}", str(copia)],
        input=b"FROM scratch\nCOPY . /\n",
        check=True,
        capture_output=True,
    )
    return {p.relative_to(salida).as_posix() for p in salida.rglob("*") if p.is_file()}


def test_ninguna_trampa_entra_en_la_imagen(contexto):
    assert contexto.isdisjoint(TRAMPAS)


def test_entra_justo_lo_que_sigue_git_salvo_lo_que_no_va(contexto):
    esperados = {f for f in _seguidos() if not f.startswith(FUERA_DE_LA_IMAGEN)}
    assert contexto == esperados | set(ENTRAN_AUNQUE_SEAN_NUEVOS)
