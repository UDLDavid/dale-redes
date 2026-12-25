"""Copias de seguridad: lógica de servidor/copia-base.sh con docker y restic falsos (sin Docker)."""

import os
import re
import shutil
import stat
import subprocess
import time
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent

pytestmark = pytest.mark.skipif(shutil.which("flock") is None, reason="hace falta flock")

SELLO = re.compile(r"^\d{8}-\d{6}$")

DOCKER_FALSO = """#!/bin/sh
echo "docker $*" >> "$FALSO_LOG"
case "$*" in
*pg_dump*)
    case "$FALSO_DOCKER" in
    falla) exit 1 ;;
    vacio) exit 0 ;;
    *) echo VOLCADO-FALSO ;;
    esac ;;
*pg_restore*)
    [ -n "$(cat)" ] || exit 1 ;;
esac
exit 0
"""

RESTIC_FALSO = """#!/bin/sh
echo "restic $*" >> "$FALSO_LOG"
pwd > "$FALSO_LOG.pwd"
[ "${FALSO_RESTIC:-ok}" = falla ] && exit 1
exit 0
"""


def falsos(tmp_path: Path) -> Path:
    """Carpeta `bin` con un `docker` y un `restic` falsos que anotan sus llamadas."""
    bin_ = tmp_path / "bin"
    bin_.mkdir(exist_ok=True)
    for nombre, texto in (("docker", DOCKER_FALSO), ("restic", RESTIC_FALSO)):
        f = bin_ / nombre
        f.write_text(texto)
        f.chmod(0o755)
    (tmp_path / "llamadas.log").touch()
    return bin_


def lanzar(
    tmp_path: Path,
    script: str,
    *args: str,
    conf: dict[str, str],
    docker: str = "ok",
    restic: str = "ok",
) -> subprocess.CompletedProcess:
    dale = tmp_path / "dale"
    dale.mkdir(exist_ok=True)
    if not (dale / ".env").exists():
        (dale / ".env").write_text("POSTGRES_USER=dale\nDJANGO_SECRET_KEY=conocida-123\n")
    valores = {"DALE_DIR": str(dale), "COPIAS_DIR": str(tmp_path / "copias"), **conf}
    fichero = tmp_path / "copias.conf"
    fichero.write_text("".join(f"{k}={v}\n" for k, v in valores.items()))
    entorno = {
        "PATH": f"{falsos(tmp_path)}:{os.environ['PATH']}",
        "HOME": str(tmp_path),
        "DALE_COPIAS_CONF": str(fichero),
        "FALSO_DOCKER": docker,
        "FALSO_RESTIC": restic,
        "FALSO_LOG": str(tmp_path / "llamadas.log"),
    }
    return subprocess.run(
        ["sh", str(RAIZ / "servidor" / script), *args],
        capture_output=True,
        text=True,
        env=entorno,
        timeout=60,
    )


def ejecutar(tmp_path, *args, conf, docker="ok", restic="ok"):
    return lanzar(tmp_path, "copia-base.sh", *args, conf=conf, docker=docker, restic=restic)


def _copias(d: Path) -> list[str]:
    return sorted(p.name for p in d.iterdir() if SELLO.match(p.name))


def _antiguas(tmp_path: Path, n: int = 9) -> None:
    copias = tmp_path / "copias"
    copias.mkdir(exist_ok=True)
    for i in range(1, n + 1):
        c = copias / f"2020010{i}-000000"
        c.mkdir()
        (c / "dale.dump").write_text("viejo")
    (copias / "otra").mkdir()
    (copias / "20200101-000000.parcial").mkdir()


def test_copia_correcta_deja_carpeta_700_y_ficheros_600(tmp_path):
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo"})
    assert r.returncode == 0, r.stderr
    copias = tmp_path / "copias"
    (sello,) = _copias(copias)
    c = copias / sello
    assert stat.S_IMODE(c.stat().st_mode) == 0o700
    for f in ("dale.dump", "dale.env"):
        assert stat.S_IMODE((c / f).stat().st_mode) == 0o600
    assert (c / "dale.dump").read_text().strip() == "VOLCADO-FALSO"
    assert (c / "dale.env").read_bytes() == (tmp_path / "dale/.env").read_bytes()
    assert not list(copias.glob("*.parcial"))


def test_retencion_local_guarda_las_7_mas_recientes(tmp_path):
    _antiguas(tmp_path)
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo"})
    assert r.returncode == 0, r.stderr
    quedan = _copias(tmp_path / "copias")
    assert len(quedan) == 7 and quedan[:6] == [f"2020010{i}-000000" for i in range(4, 10)]
    assert (tmp_path / "copias/otra").is_dir()
    assert not list((tmp_path / "copias").glob("*.parcial"))


@pytest.mark.parametrize("modo", ["falla", "vacio"])
def test_volcado_que_falla_o_sale_vacio_no_deja_copia_ni_borra(tmp_path, modo):
    _antiguas(tmp_path)
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo"}, docker=modo)
    assert r.returncode not in (0, 3)
    assert len(_copias(tmp_path / "copias")) == 9
    # la .parcial vieja no es de esta ejecución: solo se limpia al completar una copia
    assert [p.name for p in (tmp_path / "copias").glob("*.parcial")] == ["20200101-000000.parcial"]
    assert "restic" not in (tmp_path / "llamadas.log").read_text()


def test_cerrojo_tomado_no_toca_nada(tmp_path):
    copias = tmp_path / "copias"
    copias.mkdir()
    (copias / "20991231-000000.parcial").mkdir()
    cerrojo = copias / ".cerrojo"
    cerrojo.touch()
    otro = subprocess.Popen(["flock", str(cerrojo), "sleep", "30"])
    try:
        time.sleep(0.5)
        r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo", "COPIA_ESPERA_CERROJO": "1"})
    finally:
        otro.kill()
        otro.wait()
    assert r.returncode not in (0, 3)
    assert "otra copia" in r.stdout + r.stderr
    assert (copias / "20991231-000000.parcial").is_dir()
    assert _copias(copias) == []


def test_sin_env_termina_con_error(tmp_path):
    # una DALE_DIR sin .env
    r = ejecutar(tmp_path, conf={"DALE_DIR": str(tmp_path / "vacia")})
    assert r.returncode not in (0, 3)
    assert ".env" in r.stdout + r.stderr


def test_no_escribe_en_dale_dir(tmp_path):
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo"})
    assert r.returncode == 0, r.stderr
    assert [p.name for p in (tmp_path / "dale").iterdir()] == [".env"]


def _restic(tmp_path) -> list[str]:
    log = (tmp_path / "llamadas.log").read_text().splitlines()
    return [linea for linea in log if linea.startswith("restic ")]


def test_sin_destino_copia_local_y_codigo_3(tmp_path):
    r = ejecutar(tmp_path, conf={})
    assert r.returncode == 3
    assert "RESTIC_REPOSITORY" in r.stdout + r.stderr
    assert len(_copias(tmp_path / "copias")) == 1 and _restic(tmp_path) == []


def test_con_destino_sube_y_aplica_retencion(tmp_path):
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo"})
    assert r.returncode == 0, r.stderr
    (sello,) = _copias(tmp_path / "copias")
    backup, forget = _restic(tmp_path)
    assert backup == f"restic backup --host dale --tag dale {sello}"
    assert forget == (
        "restic forget --tag dale --group-by host,tags --prune "
        "--keep-daily 7 --keep-weekly 5 --keep-monthly 12"
    )
    assert (tmp_path / "llamadas.log.pwd").read_text().strip() == str(tmp_path / "copias")


def test_retencion_vacia_no_llama_a_forget(tmp_path):
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo", "RESTIC_RETENCION": ""})
    assert r.returncode == 0, r.stderr
    assert [linea.split()[1] for linea in _restic(tmp_path)] == ["backup"]


def test_restic_que_falla_da_error_y_conserva_la_copia(tmp_path):
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo"}, restic="falla")
    assert r.returncode not in (0, 3)
    assert len(_copias(tmp_path / "copias")) == 1


def test_iniciar_llama_a_restic_init(tmp_path):
    r = ejecutar(tmp_path, "iniciar", conf={"RESTIC_REPOSITORY": "/repo"})
    assert r.returncode == 0, r.stderr
    assert _restic(tmp_path) == ["restic init"]
    assert not (tmp_path / "copias").exists() or _copias(tmp_path / "copias") == []


def test_iniciar_sin_destino_es_error(tmp_path):
    r = ejecutar(tmp_path, "iniciar", conf={})
    assert r.returncode not in (0, 3) and "RESTIC_REPOSITORY" in r.stdout + r.stderr


def test_argumento_desconocido_es_error_de_uso(tmp_path):
    assert ejecutar(tmp_path, "otra", conf={}).returncode == 2


def ensayar(tmp_path, *args, conf=None):
    return lanzar(tmp_path, "ensayar-restauracion.sh", *args, conf=conf or {})


def test_ensayo_remoto_y_ruta_a_la_vez_es_error_de_uso(tmp_path):
    assert ensayar(tmp_path, "--remoto", "x.dump").returncode == 2


def test_ensayo_con_opcion_desconocida_es_error_de_uso(tmp_path):
    assert ensayar(tmp_path, "--otra").returncode == 2


def test_ensayo_sin_copias_locales_da_error(tmp_path):
    r = ensayar(tmp_path)  # COPIAS_DIR vacío
    assert r.returncode not in (0, 2) and "copia" in r.stdout + r.stderr
    assert "docker run" not in (tmp_path / "llamadas.log").read_text()


def test_imagen_del_ensayo_es_la_de_db():
    imagen = re.search(r"^\s+image:\s*(postgres:\S+)", (RAIZ / "compose.yaml").read_text(), re.M)[1]
    assert f"IMAGEN_POSTGRES:-{imagen}}}" in (RAIZ / "servidor/ensayar-restauracion.sh").read_text()


def test_temporizador_diario_y_persistente():
    t = (RAIZ / "servidor/dale-copia.timer").read_text()
    assert "OnCalendar=*-*-* 03:30:00" in t and "Persistent=true" in t
    assert "RandomizedDelaySec=15min" in t


def test_servicio_ejecuta_la_copia_como_el_usuario():
    s = (RAIZ / "servidor/dale-copia.service").read_text()
    assert "Type=oneshot" in s and "User=@USUARIO@" in s
    assert "ExecStart=@DALE_DIR@/servidor/copia-base.sh" in s
    assert "Nice=" not in s and "IOScheduling" not in s


def test_ejemplo_de_configuracion_sin_secretos():
    c = (RAIZ / "servidor/copias.conf.ejemplo").read_text()
    assert re.search(r"^RESTIC_PASSWORD=$", c, re.M)
    assert re.search(r"^RESTIC_REPOSITORY=$", c, re.M)


def test_instalador_sin_root_se_niega():
    if os.geteuid() == 0:
        pytest.skip("se ejecuta como root")
    r = subprocess.run(
        ["sh", str(RAIZ / "servidor/instalar-copias.sh")], capture_output=True, text=True
    )
    assert r.returncode != 0 and "sudo" in r.stdout + r.stderr


def test_ejemplo_descomentado_se_puede_cargar_con_el_shell(tmp_path):
    lineas = (RAIZ / "servidor/copias.conf.ejemplo").read_text().splitlines()
    activas = []
    for linea in lineas:
        if re.match(r"^RESTIC_RETENCION=$", linea.lstrip("#")):
            continue  # la variante vacía anularía a la de los valores
        activas.append(re.sub(r"^#(?=[A-Z][A-Z0-9_]*=)", "", linea))
    fichero = tmp_path / "ejemplo.conf"
    fichero.write_text("\n".join(activas) + "\n")
    r = subprocess.run(
        ["sh", "-c", 'set -eu; set -a; . "$1"; set +a; printf %s "$RESTIC_RETENCION"', "x"]
        + [str(fichero)],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    assert r.stdout == "--keep-daily 7 --keep-weekly 5 --keep-monthly 12"


def test_servicio_espera_a_la_red():
    s = (RAIZ / "servidor/dale-copia.service").read_text()
    assert "Wants=docker.service network-online.target" in s or "Wants=network-online.target" in s


@pytest.mark.parametrize("valor", ["0", "-1", "siete"])
def test_retencion_local_invalida_es_error_y_no_borra_nada(tmp_path, valor):
    _antiguas(tmp_path)
    r = ejecutar(tmp_path, conf={"RESTIC_REPOSITORY": "/repo", "RETENCION_LOCAL": valor})
    assert r.returncode not in (0, 3)
    assert "RETENCION_LOCAL" in r.stdout + r.stderr
    assert len(_copias(tmp_path / "copias")) == 9
