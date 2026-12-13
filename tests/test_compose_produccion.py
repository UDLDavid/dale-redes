import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent

pytestmark = pytest.mark.skipif(shutil.which("docker") is None, reason="hace falta docker")


@pytest.fixture
def config(tmp_path, monkeypatch):
    """`docker compose config` de los dos archivos, en una copia temporal.

    `.env` se copia de `.env.example` dentro de tmp_path: el repo no recibe ningún `.env`.
    """
    for nombre in ("compose.yaml", "compose.produccion.yaml"):
        shutil.copy(RAIZ / nombre, tmp_path / nombre)
    shutil.copy(RAIZ / ".env.example", tmp_path / ".env")
    monkeypatch.delenv("COMPOSE_FILE", raising=False)
    r = subprocess.run(
        [
            "docker",
            "compose",
            "-f",
            "compose.yaml",
            "-f",
            "compose.produccion.yaml",
            "config",
            "--format",
            "json",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_web_en_la_red_de_caddy_sin_puertos_y_db_aislada(config):
    web = config["services"]["web"]
    assert not web.get("ports")
    assert set(web["networks"]) == {"default", "web"}
    assert "dale-web" in web["networks"]["web"]["aliases"]
    assert config["networks"]["web"]["external"] is True
    assert config["networks"]["web"]["name"] == "web"
    assert set(config["services"]["db"].get("networks", {"default": None})) == {"default"}
