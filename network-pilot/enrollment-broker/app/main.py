"""Broker de enrolamiento Axis-ComercIA, contrato v1.

Las seis palabras son un bootstrap de un solo uso. Cloudflare nunca las recibe:
el broker valida una prueba Argon2id + HMAC y entrega temporalmente las
credenciales del service token concreto asignado al nodo.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import stat
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from argon2.low_level import Type, hash_secret_raw
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

SCHEME = "axis-comercia-enrollment/v1"
# v2 (decisión del usuario, 0026): seis valores propios en un archivo numerado
# 1:…6:, importados en local por el admin (app.admin); NFKC sin minúsculas.
SCHEME_V2 = "axis-comercia-enrollment/v2"
SCHEMES = (SCHEME, SCHEME_V2)
GENERATOR = "axis-comercia-words/v1"
ARGON2 = {"time_cost": 3, "memory_kib": 65536, "parallelism": 4}
MAX_ATTEMPTS = 3

# 16 * 16 * 16 = 4096 tokens pronunciables; seis selecciones independientes
# producen 72 bits. El algoritmo y sus componentes quedan versionados.
_ONSET = tuple("bcdfghjklmnprstv")
_MIDDLE = ("a", "e", "i", "o", "u", "ai", "ei", "oi", "au", "ia", "ie", "io", "ua", "ue", "uo", "ea")
_ENDING = ("ba", "ca", "da", "fa", "ga", "ja", "ka", "la", "ma", "na", "pa", "ra", "sa", "ta", "va", "za")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _canonical(value: dict[str, Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def generate_words() -> tuple[str, ...]:
    words: list[str] = []
    for _ in range(6):
        index = secrets.randbelow(4096)
        onset = _ONSET[index >> 8]
        middle = _MIDDLE[(index >> 4) & 15]
        ending = _ENDING[index & 15]
        words.append(onset + middle + ending)
    return tuple(words)


def normalize_phrase(words: list[str] | tuple[str, ...]) -> str:
    if len(words) != 6:
        raise ValueError("se requieren exactamente seis palabras")
    phrase = " ".join(word.strip().lower() for word in words)
    if any(not word.isascii() or not word.isalpha() for word in phrase.split()):
        raise ValueError("las palabras deben contener solo letras ASCII")
    return phrase


def derive_verifier(phrase: str, salt: bytes, scheme: str = SCHEME) -> bytes:
    return hash_secret_raw(
        secret=f"{scheme}|{phrase}".encode(),
        salt=salt,
        time_cost=ARGON2["time_cost"],
        memory_cost=ARGON2["memory_kib"],
        parallelism=ARGON2["parallelism"],
        hash_len=32,
        type=Type.ID,
    )


@dataclass(frozen=True)
class Settings:
    database_path: Path
    master_key: bytes
    admin_token: str
    service_tokens: dict[str, dict[str, str]]
    # Con False, las rutas de administración no existen por HTTP (404): el admin
    # se hace en local con `python -m app.admin`. Obligatorio si el broker se
    # publica por un túnel (AXIS_BROKER_ADMIN_HTTP=0).
    admin_http: bool = True
    enrollment_ttl_seconds: int = 600
    challenge_ttl_seconds: int = 60

    @classmethod
    def from_env(cls) -> "Settings":
        try:
            key = base64.urlsafe_b64decode(os.environ["AXIS_BROKER_MASTER_KEY"] + "===")
            tokens = _load_tokens()
            admin = os.environ["AXIS_BROKER_ADMIN_TOKEN"]
        except (KeyError, ValueError, json.JSONDecodeError) as exc:
            raise RuntimeError("faltan secretos obligatorios del broker") from exc
        if len(key) != 32 or len(admin) < 32:
            raise RuntimeError("master key o admin token inválido")
        admin_http = os.getenv("AXIS_BROKER_ADMIN_HTTP", "1") not in ("0", "false", "no")
        return cls(Path(os.getenv("AXIS_BROKER_DB", "axis-enrollment.sqlite3")), key, admin, tokens, admin_http)


def _load_tokens() -> dict:
    """Service tokens desde AXIS_SERVICE_TOKENS_FILE (archivo 0600, preferido) o
    AXIS_SERVICE_TOKENS_JSON. Forma: {ref: {auth_client_id, auth_client_secret, policy}}."""
    path = os.getenv("AXIS_SERVICE_TOKENS_FILE")
    if path:
        if os.name == "posix" and stat.S_IMODE(os.stat(path).st_mode) & 0o077:
            raise RuntimeError("AXIS_SERVICE_TOKENS_FILE debe ser 0600")
        return json.loads(Path(path).read_text(encoding="utf-8"))
    return json.loads(os.environ["AXIS_SERVICE_TOKENS_JSON"])


def check_policy(token_ref: str, policy: dict | None) -> None:
    """La política Service Auth debe seleccionar exactamente ese token; si no, BLOCKED."""
    reason = None
    if not policy:
        reason = "sin política Service Auth"
    elif policy.get("decision") != "non_identity":
        reason = "la política no es Service Auth (decision=non_identity)"
    elif any(rule.get("any_valid_service_token") is not None for rule in policy.get("include") or []):
        reason = "la política acepta cualquier service token"
    elif (policy.get("include") or []) != [{"service_token": token_ref}]:
        reason = "la política no está ligada solo a ese token"
    if reason:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, f"BLOCKED: {reason}")


class CreateEnrollment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    node_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{2,62}$")
    role: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{2,62}$")
    service_token_ref: str = Field(pattern=r"^[a-zA-Z0-9_.-]{1,100}$")


class ChallengeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scheme: str

    @field_validator("scheme")
    @classmethod
    def valid_scheme(cls, value: str) -> str:
        if value not in SCHEMES:
            raise ValueError("scheme no soportado")
        return value


class RedeemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    challenge_id: str = Field(pattern=r"^chl-[a-f0-9]{32}$")
    proof: str = Field(pattern=r"^[a-f0-9]{64}$")


class BrokerStore:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._aes = AESGCM(settings.master_key)
        self._schema_lock = threading.Lock()
        self._init_schema()

    @contextmanager
    def _connect(self):
        """Conexión por operación: commit/rollback al salir y siempre se cierra."""
        conn = sqlite3.connect(self.settings.database_path, timeout=10, isolation_level=None)
        try:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA foreign_keys=ON")
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        self.settings.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._schema_lock, self._connect() as conn:  # noqa: SIM117
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS enrollments (
                    enrollment_id TEXT PRIMARY KEY,
                    contract_sha256 TEXT NOT NULL UNIQUE,
                    public_json TEXT NOT NULL,
                    verifier_cipher BLOB NOT NULL,
                    salt BLOB NOT NULL,
                    state TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    node_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    service_token_ref TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    consumed_at TEXT,
                    scheme TEXT NOT NULL DEFAULT 'axis-comercia-enrollment/v1'
                );
                CREATE TABLE IF NOT EXISTS challenges (
                    challenge_id TEXT PRIMARY KEY,
                    enrollment_id TEXT NOT NULL REFERENCES enrollments(enrollment_id),
                    nonce BLOB NOT NULL,
                    expires_at TEXT NOT NULL,
                    used INTEGER NOT NULL DEFAULT 0
                );
                """
            )

    def _encrypt(self, enrollment_id: str, verifier: bytes) -> bytes:
        nonce = secrets.token_bytes(12)
        return nonce + self._aes.encrypt(nonce, verifier, enrollment_id.encode())

    def _decrypt(self, enrollment_id: str, payload: bytes) -> bytes:
        return self._aes.decrypt(payload[:12], payload[12:], enrollment_id.encode())

    def create(self, request: CreateEnrollment, imported_phrase: str | None = None) -> dict[str, Any]:
        """v1: genera las palabras y las devuelve una vez. v2: `imported_phrase`, ya
        normalizada por app.admin en local; no se devuelve."""
        if request.service_token_ref not in self.settings.service_tokens:
            raise HTTPException(status.HTTP_409_CONFLICT, "service token no aprovisionado")
        scheme = SCHEME_V2 if imported_phrase is not None else SCHEME
        words = generate_words() if imported_phrase is None else ()
        phrase = normalize_phrase(words) if imported_phrase is None else imported_phrase
        salt = secrets.token_bytes(16)
        now = _utcnow()
        expires = now + timedelta(seconds=self.settings.enrollment_ttl_seconds)
        public = {
            "created_at": _iso(now),
            "expires_at": _iso(expires),
            "generator": GENERATOR,
            "node_id": request.node_id,
            "request_nonce": secrets.token_hex(16),
            "role": request.role,
            "schema": scheme,
            "service_token_ref": request.service_token_ref,
        }
        digest = hashlib.sha256(_canonical(public)).hexdigest()
        enrollment_id = f"enr-{digest[:24]}"
        verifier = derive_verifier(phrase, salt, scheme)
        del phrase
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO enrollments VALUES (?, ?, ?, ?, ?, 'CREATED', 0, ?, ?, ?, ?, NULL, ?)",
                (enrollment_id, digest, _canonical(public).decode(), self._encrypt(enrollment_id, verifier),
                 salt, request.node_id, request.role, request.service_token_ref, _iso(expires), scheme),
            )
        out = {
            "schema": scheme,
            "enrollment_id": enrollment_id,
            "contract_sha256": digest,
            "expires_at": _iso(expires),
        }
        if imported_phrase is None:
            out["bootstrap_words"] = list(words)
        return out

    @staticmethod
    def _expired(value: str) -> bool:
        return datetime.fromisoformat(value.replace("Z", "+00:00")) <= _utcnow()

    def challenge(self, enrollment_id: str, scheme: str = SCHEME) -> dict[str, Any]:
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM enrollments WHERE enrollment_id=?", (enrollment_id,)).fetchone()
            if row is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, "solicitud no encontrada")
            # El estado va antes que la caducidad: CONSUMED/REVOKED/EXPIRED son finales y
            # una llamada sin autenticar no puede reescribirlos (hallazgo de droidark en #17).
            if row["state"] not in ("CREATED", "CHALLENGED"):
                raise HTTPException(status.HTTP_409_CONFLICT, "solicitud no disponible")
            if self._expired(row["expires_at"]):
                conn.execute("UPDATE enrollments SET state='EXPIRED', verifier_cipher=x'' "
                             "WHERE enrollment_id=? AND state IN ('CREATED', 'CHALLENGED')", (enrollment_id,))
                conn.commit()
                raise HTTPException(status.HTTP_410_GONE, "solicitud expirada")
            if scheme != row["scheme"]:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "el esquema no coincide con la solicitud")
            challenge_id = "chl-" + secrets.token_hex(16)
            nonce = secrets.token_bytes(32)
            expires = _utcnow() + timedelta(seconds=self.settings.challenge_ttl_seconds)
            conn.execute("UPDATE challenges SET used=1 WHERE enrollment_id=? AND used=0", (enrollment_id,))
            conn.execute("INSERT INTO challenges VALUES (?, ?, ?, ?, 0)",
                         (challenge_id, enrollment_id, nonce, _iso(expires)))
            conn.execute("UPDATE enrollments SET state='CHALLENGED' WHERE enrollment_id=?", (enrollment_id,))
            conn.commit()
        return {"challenge_id": challenge_id, "scheme": row["scheme"], "salt": _b64(row["salt"]),
                "nonce": _b64(nonce), "argon2id": ARGON2}

    def redeem(self, enrollment_id: str, request: RedeemRequest) -> dict[str, str]:
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM enrollments WHERE enrollment_id=?", (enrollment_id,)).fetchone()
            challenge = conn.execute(
                "SELECT * FROM challenges WHERE challenge_id=? AND enrollment_id=?",
                (request.challenge_id, enrollment_id),
            ).fetchone()
            if row is None or challenge is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, "solicitud o reto no encontrado")
            if row["state"] == "CHALLENGED" and self._expired(row["expires_at"]):
                conn.execute("UPDATE enrollments SET state='EXPIRED', verifier_cipher=x'' "
                             "WHERE enrollment_id=? AND state='CHALLENGED'", (enrollment_id,))
                conn.commit()
                raise HTTPException(status.HTTP_410_GONE, "solicitud expirada")
            if row["state"] != "CHALLENGED" or challenge["used"] or self._expired(challenge["expires_at"]):
                raise HTTPException(status.HTTP_409_CONFLICT, "reto no disponible")
            # Cada reto vale un solo intento, acierte o no: el siguiente pide un reto nuevo.
            conn.execute("UPDATE challenges SET used=1 WHERE challenge_id=?", (request.challenge_id,))
            verifier = self._decrypt(enrollment_id, row["verifier_cipher"])
            message = f"{row['scheme']}|proof|{enrollment_id}|".encode() + challenge["nonce"]
            expected = hmac.new(verifier, message, hashlib.sha256).hexdigest()
            if not hmac.compare_digest(expected, request.proof):
                attempts = row["attempts"] + 1
                revoked = attempts >= MAX_ATTEMPTS
                conn.execute("UPDATE enrollments SET attempts=?, state=?, verifier_cipher=CASE WHEN ? THEN x'' "
                             "ELSE verifier_cipher END WHERE enrollment_id=?",
                             (attempts, "REVOKED" if revoked else "CHALLENGED", revoked, enrollment_id))
                conn.commit()
                raise HTTPException(status.HTTP_401_UNAUTHORIZED, "prueba inválida")
            credentials = self.settings.service_tokens.get(row["service_token_ref"])
            if not credentials or not credentials.get("auth_client_id") or not credentials.get("auth_client_secret"):
                raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "BLOCKED: credencial no disponible")
            # Sin política concreta no se entrega ni se consume (la transacción se revierte).
            check_policy(row["service_token_ref"], credentials.get("policy"))
            conn.execute("UPDATE enrollments SET state='CONSUMED', consumed_at=?, verifier_cipher=x'' "
                         "WHERE enrollment_id=?", (_iso(_utcnow()), enrollment_id))
            conn.commit()
            return {"auth_client_id": credentials["auth_client_id"],
                    "auth_client_secret": credentials["auth_client_secret"]}

    def revoke(self, enrollment_id: str) -> None:
        with self._connect() as conn:
            changed = conn.execute(
                "UPDATE enrollments SET state='REVOKED', verifier_cipher=x'' "
                "WHERE enrollment_id=? AND state NOT IN ('CONSUMED', 'REVOKED')",
                (enrollment_id,),
            ).rowcount
        if not changed:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "solicitud no revocable")

    def status(self, enrollment_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM enrollments WHERE enrollment_id=?", (enrollment_id,)).fetchone()
        if row is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "solicitud no encontrada")
        return {"enrollment_id": enrollment_id, "contract_sha256": row["contract_sha256"],
                "contract": json.loads(row["public_json"]),
                "state": row["state"], "attempts": row["attempts"],
                "node_id": row["node_id"], "role": row["role"], "expires_at": row["expires_at"]}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    store = BrokerStore(settings)
    app = FastAPI(title="Axis Enrollment", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.store = store

    def require_admin(authorization: str | None = Header(default=None)) -> None:
        if not settings.admin_http:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Not Found")
        prefix = "Bearer "
        supplied = authorization[len(prefix):] if authorization and authorization.startswith(prefix) else ""
        if not hmac.compare_digest(supplied, settings.admin_token):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "administrador no autorizado")

    @app.middleware("http")
    async def no_store(request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/health/ready")
    def health() -> dict[str, str]:
        with store._connect() as conn:
            conn.execute("SELECT 1").fetchone()
        return {"status": "ready", "schema": SCHEME}

    @app.post("/v1/enrollments", status_code=201, dependencies=[Depends(require_admin)])
    def create_enrollment(request: CreateEnrollment) -> dict[str, Any]:
        return store.create(request)

    @app.get("/v1/enrollments/{enrollment_id}", dependencies=[Depends(require_admin)])
    def enrollment_status(enrollment_id: str) -> dict[str, Any]:
        return store.status(enrollment_id)

    @app.post("/v1/enrollments/{enrollment_id}/challenge")
    def challenge(enrollment_id: str, request: ChallengeRequest) -> dict[str, Any]:
        return store.challenge(enrollment_id, request.scheme)

    @app.post("/v1/enrollments/{enrollment_id}/redeem")
    def redeem(enrollment_id: str, request: RedeemRequest) -> dict[str, str]:
        return store.redeem(enrollment_id, request)

    @app.post("/v1/enrollments/{enrollment_id}/revoke", status_code=204,
              dependencies=[Depends(require_admin)])
    def revoke(enrollment_id: str) -> None:
        store.revoke(enrollment_id)

    return app

