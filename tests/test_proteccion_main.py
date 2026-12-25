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
