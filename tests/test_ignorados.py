import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="hace falta git")

IGNORADOS = (
    "dale.dump",
    "copia.sql",
    "copia.sql.gz",
    ".env",
    ".env.bak",
    ".env~",
    "dale/.env.bak",
    "dale/olvidado.dump",
)


def _ignorado(ruta: str) -> bool:
    r = subprocess.run(["git", "check-ignore", "-q", "--no-index", ruta], cwd=RAIZ)
    assert r.returncode in (0, 1), r
    return r.returncode == 0


@pytest.mark.parametrize("ruta", IGNORADOS)
def test_git_ignora_volcados_y_copias_del_env(ruta):
    assert _ignorado(ruta)


def test_git_no_ignora_env_example():
    assert not _ignorado(".env.example")
