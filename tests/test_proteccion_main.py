import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
GITHUB = RAIZ / ".github"


def jobs_del_ci() -> set[str]:
    texto = (GITHUB / "workflows" / "ci.yml").read_text()
    tras_jobs = texto.split("\njobs:", 1)[1]
    return set(re.findall(r"^  ([A-Za-z0-9_-]+):\s*$", tras_jobs, re.M))


def test_jobs_del_ci_lee_los_jobs():
    assert jobs_del_ci() == {"pruebas", "docker"}


def test_ruleset_protege_la_rama_por_defecto():
    r = json.loads((GITHUB / "proteger-main.json").read_text())
    assert r["name"] == "proteger-main"
    assert r["target"] == "branch"
    assert r["enforcement"] == "active"
    assert r["conditions"]["ref_name"]["include"] == ["~DEFAULT_BRANCH"]
    assert r["bypass_actors"] == []
    tipos = [x["type"] for x in r["rules"]]
    assert sorted(tipos) == ["deletion", "non_fast_forward", "pull_request"]
    pr = next(x for x in r["rules"] if x["type"] == "pull_request")["parameters"]
    assert pr["required_approving_review_count"] == 0
    assert not any(v for k, v in pr.items() if k != "required_approving_review_count")


def test_checks_exigidos_son_jobs_del_ci():
    ci = json.loads((GITHUB / "proteger-main-ci.json").read_text())
    assert ci["type"] == "required_status_checks"
    p = ci["parameters"]
    assert p["strict_required_status_checks_policy"] is False
    assert {c["integration_id"] for c in p["required_status_checks"]} == {15368}
    contextos = {c["context"] for c in p["required_status_checks"]}
    assert contextos == {"pruebas", "docker"}
    assert contextos <= jobs_del_ci()


necesita_jq = pytest.mark.skipif(shutil.which("jq") is None, reason="hace falta jq")


def cuerpo(*args, path_extra=None):
    entorno = None
    if path_extra is not None:
        import os

        entorno = {**os.environ, "PATH": f"{path_extra}:{os.environ['PATH']}"}
    return subprocess.run(
        ["sh", ".github/proteger-main.sh", "--cuerpo", *args],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        env=entorno,
    )


def reglas(r):
    return json.loads(r.stdout)["rules"]


def tipos(r):
    return [x["type"] for x in reglas(r)]


CONTEXTOS = {"pruebas", "docker"}


@necesita_jq
def test_cuerpo_nuevo_sin_ci():
    r = cuerpo("nuevo")
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["enforcement"] == "active"
    assert set(tipos(r)) == {"deletion", "non_fast_forward", "pull_request"}


@necesita_jq
def test_cuerpo_conserva_ci():
    r = cuerpo("con-ci")
    assert r.returncode == 0, r.stderr
    ci = next(x for x in reglas(r) if x["type"] == "required_status_checks")
    assert {c["context"] for c in ci["parameters"]["required_status_checks"]} == CONTEXTOS
    assert json.loads(r.stdout)["enforcement"] == "active"


@necesita_jq
def test_cuerpo_conserva_sin_ci():
    assert "required_status_checks" not in tipos(cuerpo("sin-ci"))


@necesita_jq
def test_cuerpo_con_ci_lo_anade():
    assert tipos(cuerpo("sin-ci", "--con-ci")).count("required_status_checks") == 1


@necesita_jq
def test_cuerpo_con_ci_no_lo_duplica():
    assert tipos(cuerpo("con-ci", "--con-ci")).count("required_status_checks") == 1


@necesita_jq
def test_cuerpo_sin_ci_lo_quita():
    t = tipos(cuerpo("con-ci", "--sin-ci"))
    assert "required_status_checks" not in t
    assert set(t) == {"deletion", "non_fast_forward", "pull_request"}


@necesita_jq
def test_cuerpo_desactivar_conserva_ci():
    r = cuerpo("con-ci", "--desactivar")
    assert json.loads(r.stdout)["enforcement"] == "disabled"
    assert "required_status_checks" in tipos(r)


@necesita_jq
def test_cuerpo_opciones_incompatibles():
    r = cuerpo("nuevo", "--con-ci", "--sin-ci")
    assert r.returncode == 2
    assert r.stdout == ""


@necesita_jq
def test_cuerpo_actual_desconocido():
    r = cuerpo("raro")
    assert r.returncode == 2
    assert r.stdout == ""


@necesita_jq
def test_cuerpo_no_llama_a_gh(tmp_path):
    gh = tmp_path / "gh"
    gh.write_text(f"#!/bin/sh\ntouch {tmp_path}/llamado\nexit 99\n")
    gh.chmod(0o755)
    r = cuerpo("con-ci", path_extra=str(tmp_path))
    assert r.returncode == 0, r.stderr
    assert not (tmp_path / "llamado").exists()


def test_comprobar_sin_reglas_no_empuja(tmp_path):
    import os

    bin_ = tmp_path / "bin"
    bin_.mkdir()
    gh = bin_ / "gh"
    gh.write_text(
        '#!/bin/sh\nif [ "$1 $2" = "repo view" ]; then echo UDLDavid/dale-redes; '
        "else echo '[]'; fi\n"
    )
    git = bin_ / "git"
    git.write_text(f'#!/bin/sh\necho "$*" >> {tmp_path}/git.log\nexit 0\n')
    gh.chmod(0o755)
    git.chmod(0o755)
    r = subprocess.run(
        ["sh", "tests/comprobar_proteccion.sh", "--en-vivo"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        env={**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}"},
    )
    assert r.returncode == 1
    log = tmp_path / "git.log"
    llamadas = log.read_text() if log.exists() else ""
    assert "push" not in llamadas
    assert "no se ha empujado nada" in r.stdout + r.stderr


ORDENES_README = (
    "sh .github/proteger-main.sh",
    "sh .github/proteger-main.sh --desactivar",
    "sh .github/proteger-main.sh --con-ci",
    "sh tests/comprobar_proteccion.sh --en-vivo",
)


@pytest.mark.parametrize("orden", ORDENES_README)
def test_readme_documenta_la_orden(orden):
    assert orden in (RAIZ / "README.md").read_text()
