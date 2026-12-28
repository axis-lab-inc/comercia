"""Validadores estáticos de los scripts: reglas de seguridad que no deben romperse."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = [ROOT / "linux/install.sh", ROOT / "linux/uninstall.sh",
           ROOT / "windows/install.ps1", ROOT / "windows/uninstall.ps1"]
# Solo direcciones documentales: el rango Mesh, el comodín y loopback.
ALLOWED_IPS = {"100.96.0.0", "0.0.0.0", "127.0.0.1"}


def text(p):
    return p.read_text(encoding="utf-8-sig")


def test_sin_secretos_ni_ips_reales():
    for p in SCRIPTS + [ROOT / "enrollment.env.example", ROOT / "README.md"]:
        t = text(p)
        ips = set(re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", t))
        assert ips <= ALLOWED_IPS, (p, ips - ALLOWED_IPS)
        assert not re.search(r"(?i)(client_secret|secret)\s*[=:]\s*['\"]?[A-Za-z0-9]{16,}", t), p


def test_la_frase_no_pasa_por_argumentos_ni_variables():
    for p in SCRIPTS:
        t = text(p).lower()
        # Solo se admite la RUTA del archivo numerado (v2), nunca el valor.
        assert not re.search(r"--phrase(?!-file)", t) and "axis_phrase" not in t and "read -s" not in t, p


def test_bash_estricto_y_sin_traza():
    for p in (ROOT / "linux/install.sh", ROOT / "linux/uninstall.sh"):
        t = text(p)
        assert "set -euo pipefail" in t and "set -x" not in t, p
    assert "trap cleanup EXIT" in text(ROOT / "linux/install.sh")


def test_powershell_estricto_y_limpieza_en_finally():
    t = text(ROOT / "windows/install.ps1")
    assert "Set-StrictMode -Version Latest" in t and "$ErrorActionPreference = 'Stop'" in t
    assert re.search(r"finally\s*\{[^}]*strip-credentials", t, re.S)
    assert "Start-Transcript" not in t


def test_broker_sin_url_inventada():
    env = text(ROOT / "enrollment.env.example")
    assert re.search(r"^AXIS_BROKER_URL=$", env, re.M)
    for p in SCRIPTS:
        assert not re.search(r"https://[a-z0-9.-]*(axis|enroll)[a-z0-9.-]*\.", text(p)), p
    assert "BLOCKED" in text(ROOT / "linux/install.sh") and "BLOCKED" in text(ROOT / "windows/install.ps1")


def test_reporte_sin_ip():
    for p in (ROOT / "linux/install.sh", ROOT / "windows/install.ps1"):
        report = text(p).split("enrollment-report/v1", 1)[1][:600]
        assert "ip" not in re.findall(r'"([a-z_]+)"', report) and "mesh_ip" not in report.lower(), p


def test_env_example_solo_claves_admitidas():
    keys = {l.split("=", 1)[0] for l in text(ROOT / "enrollment.env.example").splitlines()
            if l and not l.startswith("#")}
    assert keys == {"AXIS_ENROLLMENT_ID", "AXIS_BROKER_URL", "AXIS_TEAM", "AXIS_NODE_ALIAS",
                    "AXIS_NODE_ROLE", "AXIS_AUTO_CONNECT", "AXIS_HEALTH_PORT", "AXIS_BROKER_CA", "AXIS_ACCESS_FILE"}


def test_requirements_con_hashes():
    req = text(ROOT / "client/requirements.txt")
    assert "--hash=sha256:" in req and "argon2-cffi==" in req
