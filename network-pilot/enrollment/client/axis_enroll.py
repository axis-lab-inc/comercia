"""Cliente de enrolamiento Axis–ComercIA (contrato provisional v1).

Un solo programa para Linux y Windows; los scripts de `linux/` y `windows/`
solo instalan el Cloudflare One Client, llaman a este programa y verifican.

Reglas que cumple (docs/network/axis-comercia-vpn.md):

- La frase de seis palabras se pide con entrada oculta (`getpass`); nunca se
  recibe por argumento, variable de entorno ni archivo, y nunca se imprime.
- Se normaliza según `axis-comercia-enrollment/v1` (NFKC, minúsculas,
  espacios ASCII simples).
- Al broker no se le envía la frase ni su SHA-256: se le envía una prueba
  HMAC sobre un reto de un solo uso, con una llave derivada por Argon2id.
- Solo habla HTTPS con verificación de certificado; no sigue redirecciones.
- Las credenciales temporales del service token van directo al `mdm.xml`
  (permisos de root/administrador) y nunca a stdout, logs ni argumentos.

El broker `Axis Enrollment` todavía no existe: su URL se recibe como
parámetro obligatorio y no se inventa ninguna por defecto.
"""

from __future__ import annotations

import argparse
import base64
import getpass
import hashlib
import hmac
import json
import math
import os
import re
import ssl
import sys
import tempfile
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from xml.sax.saxutils import escape

SCHEME = "axis-comercia-enrollment/v1"
SCHEME_V2 = "axis-comercia-enrollment/v2"
SCHEMES = (SCHEME, SCHEME_V2)
WORD_RE = re.compile(r"^[a-z]+$")
# v2: seis valores elegidos por el usuario (mayúsculas, dígitos y símbolos),
# sin espacios ni caracteres de control, 1..64 caracteres cada uno.
TOKEN_V2_RE = re.compile(r"^[^\s\x00-\x1f\x7f]{1,64}$")
# Mínimos de v2 (observación de droidark en #17): v2 se aparta del CSPRNG de v1,
# así que se exige fuerza estimada comparable a v1 (72 bits) y valores no triviales.
V2_MIN_LEN = 6
V2_MIN_CLASSES = 2
V2_MIN_BITS = 72
ENROLLMENT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{7,63}$")
ALIAS_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,62}$")
TEAM_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")

# Límites de los parámetros de Argon2id que acepta el cliente. El broker los
# propone; el cliente rechaza los que estén por debajo del piso (segundo perfil
# de RFC 9106: t=3, p=4, m=64 MiB) o por encima de lo que un nodo pequeño aguanta.
ARGON2_MIN = {"time_cost": 3, "memory_kib": 64 * 1024, "parallelism": 1}
ARGON2_MAX = {"time_cost": 10, "memory_kib": 1024 * 1024, "parallelism": 8}

USER_AGENT = "axis-enroll/1.0 (+https://github.com/droidark/comercia)"

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_BROKER = 3
EXIT_LOCAL = 4


class EnrollError(Exception):
    def __init__(self, message: str, code: int = EXIT_LOCAL) -> None:
        super().__init__(message)
        self.code = code


# --- frase -----------------------------------------------------------------

def normalize_phrase(raw: str) -> str:
    """Normaliza la frase y exige exactamente seis palabras de letras a-z."""
    text = unicodedata.normalize("NFKC", raw).lower()
    words = text.split()
    if len(words) != 6:
        raise EnrollError("la frase debe tener exactamente seis palabras", EXIT_USAGE)
    if not all(WORD_RE.match(w) for w in words):
        raise EnrollError("cada palabra debe tener solo letras a-z sin acentos", EXIT_USAGE)
    return " ".join(words)


def normalize_phrase_v2(values: list[str]) -> str:
    """v2: NFKC sin pasar a minúsculas; exactamente seis valores sin espacios."""
    tokens = [unicodedata.normalize("NFKC", v).strip() for v in values]
    if len(tokens) != 6:
        raise EnrollError("se esperan exactamente seis valores", EXIT_USAGE)
    if not all(TOKEN_V2_RE.match(t) for t in tokens):
        raise EnrollError("cada valor: 1..64 caracteres, sin espacios ni control", EXIT_USAGE)
    if len(set(tokens)) != 6:
        raise EnrollError("los seis valores deben ser distintos", EXIT_USAGE)
    if any(len(t) < V2_MIN_LEN or _classes(t) < V2_MIN_CLASSES for t in tokens):
        raise EnrollError(f"cada valor: al menos {V2_MIN_LEN} caracteres y {V2_MIN_CLASSES} tipos "
                          "(minúsculas, mayúsculas, dígitos, símbolos)", EXIT_USAGE)
    if sum(_estimated_bits(t) for t in tokens) < V2_MIN_BITS:
        raise EnrollError(f"fuerza estimada menor a {V2_MIN_BITS} bits", EXIT_USAGE)
    return " ".join(tokens)


def _classes(value: str) -> int:
    return sum((any(c.islower() for c in value), any(c.isupper() for c in value),
                any(c.isdigit() for c in value), any(not c.isalnum() for c in value)))


def _estimated_bits(value: str) -> float:
    """Cota superior simple (longitud × log2 del alfabeto usado). No mide patrones humanos."""
    pool = sum(size for present, size in (
        (any(c.islower() for c in value), 26), (any(c.isupper() for c in value), 26),
        (any(c.isdigit() for c in value), 10), (any(not c.isalnum() for c in value), 33)) if present)
    return len(value) * math.log2(pool) if pool else 0.0


def read_numbered_file(path: str) -> list[str]:
    """Lee `1:valor` … `6:valor` (o `n=valor`) en orden de número. No imprime nada."""
    if os.name == "posix":
        st = os.stat(path)
        if st.st_mode & 0o077:
            raise EnrollError("el archivo de la frase debe ser 0600 (solo su dueño)", EXIT_USAGE)
    entries = {}
    with open(path, encoding="utf-8-sig") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            match = re.match(r"^(\d+)\s*[:=]\s*(.*)$", line)
            if not match:
                raise EnrollError("línea sin formato número:valor", EXIT_USAGE)
            number = int(match.group(1))
            if number in entries:
                raise EnrollError("número repetido en el archivo de la frase", EXIT_USAGE)
            entries[number] = match.group(2).strip().strip('"\'')
    if sorted(entries) != [1, 2, 3, 4, 5, 6]:
        raise EnrollError("el archivo debe tener los números 1 a 6", EXIT_USAGE)
    return [entries[n] for n in range(1, 7)]


def canonical_string(phrase: str, scheme: str = SCHEME) -> str:
    return f"{scheme}|{phrase}"


def phrase_sha256(phrase: str, scheme: str = SCHEME) -> str:
    """Verificador del contrato. Solo se usa en pruebas: nunca se envía ni se imprime."""
    return hashlib.sha256(canonical_string(phrase, scheme).encode("utf-8")).hexdigest()


# --- prueba de posesión ---------------------------------------------------

def check_argon2_params(params: dict) -> dict:
    out = {}
    for key in ("time_cost", "memory_kib", "parallelism"):
        value = params.get(key)
        if not isinstance(value, int) or isinstance(value, bool):
            raise EnrollError(f"parámetro Argon2id inválido: {key}", EXIT_BROKER)
        if not ARGON2_MIN[key] <= value <= ARGON2_MAX[key]:
            raise EnrollError(f"parámetro Argon2id fuera de límites: {key}={value}", EXIT_BROKER)
        out[key] = value
    return out


def derive_key(phrase: str, salt: bytes, params: dict, scheme: str = SCHEME) -> bytes:
    try:
        from argon2.low_level import Type, hash_secret_raw
    except ImportError as exc:  # pragma: no cover - depende del entorno
        raise EnrollError("falta argon2-cffi (instala client/requirements.txt)") from exc
    if len(salt) < 16:
        raise EnrollError("el salt del reto debe tener al menos 128 bits", EXIT_BROKER)
    p = check_argon2_params(params)
    return hash_secret_raw(
        secret=canonical_string(phrase, scheme).encode("utf-8"),
        salt=salt,
        time_cost=p["time_cost"],
        memory_cost=p["memory_kib"],
        parallelism=p["parallelism"],
        hash_len=32,
        type=Type.ID,
    )


def proof(key: bytes, enrollment_id: str, nonce: bytes, scheme: str = SCHEME) -> str:
    message = f"{scheme}|proof|{enrollment_id}|".encode("utf-8") + nonce
    return hmac.new(key, message, hashlib.sha256).hexdigest()


# --- broker ----------------------------------------------------------------

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: D401
        return None


def check_broker_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise EnrollError("la URL del broker debe ser https://<host>", EXIT_USAGE)
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise EnrollError("la URL del broker no lleva usuario, consulta ni fragmento", EXIT_USAGE)
    return url.rstrip("/")


_CA_FILE: str | None = None  # CA privada del broker (fijada con --ca-file)
# Cabeceras del service token de Cloudflare Access que protege la URL del broker
# (llave de la puerta, distinta de los tokens de Device enrollment de WARP).
_ACCESS_HEADERS: dict[str, str] = {}


def read_access_file(path: str) -> dict[str, str]:
    """Lee CF_ACCESS_CLIENT_ID / CF_ACCESS_CLIENT_SECRET de un archivo protegido. No imprime nada."""
    if os.name == "posix" and os.stat(path).st_mode & 0o077:
        raise EnrollError("el archivo de Access debe ser 0600 (solo su dueño)", EXIT_USAGE)
    values = {}
    with open(path, encoding="utf-8-sig") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip('"\'')
    client_id, secret = values.get("CF_ACCESS_CLIENT_ID"), values.get("CF_ACCESS_CLIENT_SECRET")
    if not client_id or not secret:
        raise EnrollError("el archivo de Access necesita CF_ACCESS_CLIENT_ID y CF_ACCESS_CLIENT_SECRET", EXIT_USAGE)
    return {"CF-Access-Client-Id": client_id, "CF-Access-Client-Secret": secret}


def _post(url: str, body: dict, timeout: float) -> dict:
    data = json.dumps(body).encode("utf-8")
    request = urllib.request.Request(
        url, data=data, method="POST",
        # User-Agent propio: Cloudflare bloquea el de urllib por defecto (error 1010).
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "User-Agent": USER_AGENT, **_ACCESS_HEADERS},
    )
    context = ssl.create_default_context(cafile=_CA_FILE) if _CA_FILE else ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    opener = urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=context))
    try:
        with opener.open(request, timeout=timeout) as response:
            return json.loads(response.read(64 * 1024).decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise EnrollError(f"el broker respondió HTTP {exc.code}", EXIT_BROKER) from None
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise EnrollError(f"sin respuesta válida del broker: {type(exc).__name__}", EXIT_BROKER) from None


def _b64(value: object, name: str) -> bytes:
    if not isinstance(value, str):
        raise EnrollError(f"el reto no trae {name}", EXIT_BROKER)
    try:
        return base64.b64decode(value, validate=True)
    except ValueError:
        raise EnrollError(f"{name} no es base64", EXIT_BROKER) from None


def redeem(broker: str, enrollment_id: str, phrase: str, timeout: float, scheme: str = SCHEME) -> dict:
    """Pide el reto, responde la prueba y devuelve las credenciales temporales."""
    if scheme not in SCHEMES:
        raise EnrollError("esquema no soportado", EXIT_USAGE)
    base = f"{broker}/v1/enrollments/{enrollment_id}"
    challenge = _post(f"{base}/challenge", {"scheme": scheme}, timeout)
    salt = _b64(challenge.get("salt"), "salt")
    nonce = _b64(challenge.get("nonce"), "nonce")
    key = derive_key(phrase, salt, challenge.get("argon2id") or {}, scheme)
    answer = _post(
        f"{base}/redeem",
        {"challenge_id": challenge.get("challenge_id"), "proof": proof(key, enrollment_id, nonce, scheme)},
        timeout,
    )
    client_id = answer.get("auth_client_id")
    client_secret = answer.get("auth_client_secret")
    if not (isinstance(client_id, str) and isinstance(client_secret, str) and client_id and client_secret):
        raise EnrollError("el broker no entregó credenciales", EXIT_BROKER)
    return {"auth_client_id": client_id, "auth_client_secret": client_secret}


# --- mdm.xml ---------------------------------------------------------------

def render_mdm(team: str, auto_connect: int, credentials: dict | None) -> str:
    if not TEAM_RE.match(team):
        raise EnrollError("nombre técnico de organización inválido", EXIT_USAGE)
    if not 0 <= auto_connect <= 1440:
        raise EnrollError("auto_connect debe estar entre 0 y 1440", EXIT_USAGE)
    lines = ["<dict>",
             "  <key>organization</key>", f"  <string>{escape(team)}</string>",
             "  <key>service_mode</key>", "  <string>warp</string>",
             "  <key>auto_connect</key>", f"  <integer>{auto_connect}</integer>",
             "  <key>onboarding</key>", "  <false/>"]
    if credentials:
        lines += ["  <key>auth_client_id</key>", f"  <string>{escape(credentials['auth_client_id'])}</string>",
                  "  <key>auth_client_secret</key>", f"  <string>{escape(credentials['auth_client_secret'])}</string>"]
    lines.append("</dict>")
    return "\n".join(lines) + "\n"


def write_protected(path: str, content: str, tmp_dir: str | None = None) -> None:
    """Escritura atómica; en POSIX queda 0600.

    En Windows el temporal se escribe en `tmp_dir` (carpeta ya restringida a
    Administradores y SYSTEM, misma unidad) y el script fija la ACL del destino.
    """
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".mdm-", dir=tmp_dir or directory)
    try:
        if os.name == "posix":
            os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


# --- comandos --------------------------------------------------------------

def _read_phrase(phrase_file: str | None) -> tuple[str, str]:
    """Devuelve (frase normalizada, esquema). Con archivo numerado: v2; si no, v1 por terminal."""
    if phrase_file:
        return normalize_phrase_v2(read_numbered_file(phrase_file)), SCHEME_V2
    if not sys.stdin.isatty():
        raise EnrollError("la frase solo se acepta desde una terminal interactiva", EXIT_USAGE)
    return normalize_phrase(getpass.getpass("Seis palabras de enrolamiento (no se muestran): ")), SCHEME


def cmd_enroll(args: argparse.Namespace) -> int:
    if not ENROLLMENT_ID_RE.match(args.enrollment_id):
        raise EnrollError("enrollment_id inválido", EXIT_USAGE)
    broker = check_broker_url(args.broker_url)
    global _CA_FILE, _ACCESS_HEADERS
    if args.access_file:
        _ACCESS_HEADERS = read_access_file(args.access_file)
    if args.ca_file:
        if not os.path.isfile(args.ca_file):
            raise EnrollError("no existe el archivo de la CA del broker", EXIT_USAGE)
        _CA_FILE = args.ca_file
    phrase, scheme = _read_phrase(args.phrase_file)
    credentials = redeem(broker, args.enrollment_id, phrase, args.timeout, scheme)
    del phrase
    write_protected(args.mdm_path, render_mdm(args.team, args.auto_connect, credentials), args.tmp_dir)
    print(json.dumps({"enrollment_id": args.enrollment_id, "step": "mdm-written", "credentials": "temporary"}))
    return EXIT_OK


def cmd_strip(args: argparse.Namespace) -> int:
    write_protected(args.mdm_path, render_mdm(args.team, args.auto_connect, None), args.tmp_dir)
    print(json.dumps({"step": "credentials-removed"}))
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--mdm-path", required=True)
    common.add_argument("--team", required=True)
    common.add_argument("--auto-connect", type=int, default=1)
    common.add_argument("--tmp-dir", default=None)
    enroll = sub.add_parser("enroll", parents=[common])
    enroll.add_argument("--enrollment-id", required=True)
    enroll.add_argument("--broker-url", required=True)
    enroll.add_argument("--timeout", type=float, default=15.0)
    # Ruta (no valor) de un archivo numerado 1:…6: protegido; activa el contrato v2.
    enroll.add_argument("--phrase-file", default=None)
    # CA privada que firmó el certificado del broker (solo se confía en ella además del sistema).
    enroll.add_argument("--ca-file", default=None)
    # Ruta (no valores) del archivo 0600 con la llave de Cloudflare Access de la URL del broker.
    enroll.add_argument("--access-file", default=None)
    enroll.set_defaults(func=cmd_enroll)
    strip = sub.add_parser("strip-credentials", parents=[common])
    strip.set_defaults(func=cmd_strip)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except EnrollError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return exc.code


if __name__ == "__main__":
    sys.exit(main())
