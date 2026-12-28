"""Cobertura añadida en 0026: cliente real de #16, v2, caducidad, replay, revocación,
política Service Auth concreta, logs y respuestas sin secretos, TLS obligatorio."""
from __future__ import annotations

import base64
import json
import logging
import sys
import threading
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "enrollment" / "client"))

import axis_enroll as client  # noqa: E402  cliente del PR #16

import app.main as broker  # noqa: E402
from app.main import SCHEME, SCHEME_V2, CreateEnrollment, Settings, create_app  # noqa: E402

ADMIN = "a" * 32
CID, CSECRET = "cid-simulado.access", "csecret-simulado-0123456789abcdef"
V2_VALUES = ["Alfa#1x", "B3ta-Zeta!", "GAMMA_42", "d€lta.Q", "EPSx!9", "Zeta%9w"]


def policy(ref="node-b"):
    return {"decision": "non_identity", "include": [{"service_token": ref}]}


def make(tmp_path, token=None):
    token = token if token is not None else {"auth_client_id": CID, "auth_client_secret": CSECRET, "policy": policy()}
    settings = Settings(database_path=tmp_path / "b.sqlite3", master_key=b"k" * 32, admin_token=ADMIN,
                        service_tokens={"node-b": token})
    app = create_app(settings)
    return TestClient(app), app.state.store, settings


def create(api):
    r = api.post("/v1/enrollments", headers={"Authorization": f"Bearer {ADMIN}"},
                 json={"node_id": "comercia-node-b", "role": "comercia-worker", "service_token_ref": "node-b"})
    assert r.status_code == 201, r.text
    return r.json()


def proof(api, eid, phrase, scheme=SCHEME):
    ch = api.post(f"/v1/enrollments/{eid}/challenge", json={"scheme": scheme}).json()
    key = client.derive_key(phrase, base64.b64decode(ch["salt"]), ch["argon2id"], scheme)
    return ch["challenge_id"], client.proof(key, eid, base64.b64decode(ch["nonce"]), scheme)


def redeem(api, eid, cid, p):
    return api.post(f"/v1/enrollments/{eid}/redeem", json={"challenge_id": cid, "proof": p})


def state(api, eid):
    return api.get(f"/v1/enrollments/{eid}", headers={"Authorization": f"Bearer {ADMIN}"}).json()["state"]


def as_post(api):
    def post(url, body, timeout):
        r = api.post(url.removeprefix("https://broker.test"), json=body)
        if r.status_code != 200:
            raise client.EnrollError(f"HTTP {r.status_code}", client.EXIT_BROKER)
        return r.json()
    return post


class FrozenClock:
    def __init__(self, monkeypatch):
        self.now = broker._utcnow()
        monkeypatch.setattr(broker, "_utcnow", lambda: self.now)

    def advance(self, seconds):
        self.now += timedelta(seconds=seconds)


def test_flujo_completo_con_el_cliente_real_y_normalizacion(tmp_path, monkeypatch):
    api, *_ = make(tmp_path)
    item = create(api)
    monkeypatch.setattr(client, "_post", as_post(api))
    phrase = client.normalize_phrase("  " + "   ".join(w.upper() for w in item["bootstrap_words"]) + " ")
    assert client.redeem("https://broker.test", item["enrollment_id"], phrase, 5) == {
        "auth_client_id": CID, "auth_client_secret": CSECRET}
    assert state(api, item["enrollment_id"]) == "CONSUMED"


def test_verificador_se_borra_al_consumir(tmp_path):
    api, store, _ = make(tmp_path)
    item = create(api)
    eid = item["enrollment_id"]
    cid, p = proof(api, eid, " ".join(item["bootstrap_words"]))
    assert redeem(api, eid, cid, p).status_code == 200
    with store._connect() as conn:
        assert conn.execute("SELECT verifier_cipher FROM enrollments WHERE enrollment_id=?", (eid,)).fetchone()[0] == b""


def test_solicitud_caducada(tmp_path, monkeypatch):
    clock = FrozenClock(monkeypatch)
    api, *_ = make(tmp_path)
    item = create(api)
    clock.advance(601)
    assert api.post(f"/v1/enrollments/{item['enrollment_id']}/challenge", json={"scheme": SCHEME}).status_code == 410
    assert state(api, item["enrollment_id"]) == "EXPIRED"


def test_solicitud_caduca_entre_reto_y_redeem(tmp_path, monkeypatch):
    clock = FrozenClock(monkeypatch)
    api, *_ = make(tmp_path)
    item = create(api)
    eid = item["enrollment_id"]
    clock.advance(590)
    cid, p = proof(api, eid, " ".join(item["bootstrap_words"]))
    clock.advance(15)
    assert redeem(api, eid, cid, p).status_code == 410 and state(api, eid) == "EXPIRED"


def test_reto_caducado(tmp_path, monkeypatch):
    clock = FrozenClock(monkeypatch)
    api, *_ = make(tmp_path)
    item = create(api)
    cid, p = proof(api, item["enrollment_id"], " ".join(item["bootstrap_words"]))
    clock.advance(61)
    assert redeem(api, item["enrollment_id"], cid, p).status_code == 409


def test_un_reto_un_intento_y_replay(tmp_path):
    api, *_ = make(tmp_path)
    item = create(api)
    eid = item["enrollment_id"]
    cid, p = proof(api, eid, " ".join(item["bootstrap_words"]))
    assert redeem(api, eid, cid, "f" * 64).status_code == 401
    # Ese reto ya no sirve, ni con la prueba buena.
    assert redeem(api, eid, cid, p).status_code == 409
    cid2, p2 = proof(api, eid, " ".join(item["bootstrap_words"]))
    assert redeem(api, eid, cid2, p2).status_code == 200


def test_reto_nuevo_invalida_el_anterior(tmp_path):
    api, *_ = make(tmp_path)
    item = create(api)
    eid = item["enrollment_id"]
    old, p_old = proof(api, eid, " ".join(item["bootstrap_words"]))
    proof(api, eid, " ".join(item["bootstrap_words"]))
    assert redeem(api, eid, old, p_old).status_code == 409


def test_revocacion(tmp_path):
    api, *_ = make(tmp_path)
    item = create(api)
    eid = item["enrollment_id"]
    cid, p = proof(api, eid, " ".join(item["bootstrap_words"]))
    assert api.post(f"/v1/enrollments/{eid}/revoke", headers={"Authorization": f"Bearer {ADMIN}"}).status_code == 204
    assert redeem(api, eid, cid, p).status_code == 409 and state(api, eid) == "REVOKED"
    assert api.post(f"/v1/enrollments/{eid}/revoke", headers={"Authorization": f"Bearer {ADMIN}"}).status_code == 404


def test_doble_redeem_con_retos_distintos(tmp_path):
    api, store, _ = make(tmp_path)
    item = create(api)
    eid = item["enrollment_id"]
    phrase = " ".join(item["bootstrap_words"])
    # Dos retos válidos: el segundo invalida el primero, así que se obtiene uno y se
    # lanza el canje en paralelo contra la misma solicitud desde dos hilos.
    cid, p = proof(api, eid, phrase)
    barrier, codes = threading.Barrier(2), []

    def go():
        barrier.wait()
        codes.append(redeem(api, eid, cid, p).status_code)

    threads = [threading.Thread(target=go) for _ in range(2)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(codes) == [200, 409]


@pytest.mark.parametrize("token", [
    {"auth_client_id": CID, "auth_client_secret": CSECRET},
    {"auth_client_id": CID, "auth_client_secret": CSECRET, "policy": {"decision": "non_identity", "include": [{"any_valid_service_token": {}}]}},
    {"auth_client_id": CID, "auth_client_secret": CSECRET, "policy": {"decision": "allow", "include": [{"service_token": "node-b"}]}},
    {"auth_client_id": CID, "auth_client_secret": CSECRET, "policy": {"decision": "non_identity", "include": [{"service_token": "node-b"}, {"service_token": "otro"}]}},
    {"auth_client_id": CID, "auth_client_secret": "", "policy": policy()},
])
def test_sin_politica_concreta_es_blocked_y_no_consume(tmp_path, token):
    api, *_ = make(tmp_path, token)
    item = create(api)
    eid = item["enrollment_id"]
    cid, p = proof(api, eid, " ".join(item["bootstrap_words"]))
    r = redeem(api, eid, cid, p)
    assert r.status_code == 503 and r.json()["detail"].startswith("BLOCKED")
    assert state(api, eid) == "CHALLENGED"


def test_tokens_desde_archivo_0600(tmp_path, monkeypatch):
    f = tmp_path / "tokens.json"
    f.write_text(json.dumps({"node-b": {"auth_client_id": CID, "auth_client_secret": CSECRET, "policy": policy()}}))
    monkeypatch.setenv("AXIS_BROKER_MASTER_KEY", base64.urlsafe_b64encode(b"k" * 32).decode())
    monkeypatch.setenv("AXIS_BROKER_ADMIN_TOKEN", ADMIN)
    monkeypatch.setenv("AXIS_SERVICE_TOKENS_FILE", str(f))
    monkeypatch.delenv("AXIS_SERVICE_TOKENS_JSON", raising=False)
    f.chmod(0o644)
    with pytest.raises(RuntimeError):
        Settings.from_env()
    f.chmod(0o600)
    assert Settings.from_env().service_tokens["node-b"]["auth_client_id"] == CID


def test_cliente_rechaza_argon2_debil_y_url_invalida():
    with pytest.raises(client.EnrollError):
        client.derive_key("a b c d e f", b"s" * 16, {"time_cost": 1, "memory_kib": 8, "parallelism": 1})
    for url in ("http://broker.test", "https://u:p@broker.test", "https://broker.test/?x=1"):
        with pytest.raises(client.EnrollError):
            client.check_broker_url(url)


def test_cliente_no_sigue_redirecciones():
    import http.server

    class Redirect(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            self.send_response(302)
            self.send_header("Location", "http://evil.test/steal")
            self.end_headers()

        def log_message(self, *a):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Redirect)
    threading.Thread(target=server.handle_request, daemon=True).start()
    with pytest.raises(client.EnrollError) as exc:
        client._post(f"http://127.0.0.1:{server.server_port}/x", {}, 5)
    assert "302" in str(exc.value)
    server.server_close()


def test_logs_y_respuestas_sin_secretos(tmp_path, caplog):
    caplog.set_level(logging.DEBUG)
    api, *_ = make(tmp_path)
    item = create(api)
    eid = item["enrollment_id"]
    phrase = " ".join(item["bootstrap_words"])
    cid, _ = proof(api, eid, phrase)
    redeem(api, eid, cid, "0" * 64)
    cid, p = proof(api, eid, phrase)
    redeem(api, eid, cid, p)
    status = api.get(f"/v1/enrollments/{eid}", headers={"Authorization": f"Bearer {ADMIN}"})
    health = api.get("/health/ready")
    text = caplog.text + status.text + health.text
    for secret in [*item["bootstrap_words"], CID, CSECRET, ADMIN, p]:
        assert secret not in text, secret
    assert health.headers["cache-control"] == "no-store"
    assert api.get("/docs").status_code == 404 and api.get("/openapi.json").status_code == 404


def test_serve_no_arranca_sin_tls(tmp_path, capsys):
    from app import serve
    assert serve.main(["--cert", str(tmp_path / "c.pem"), "--key", str(tmp_path / "k.pem")]) == 2
    assert "falta" in capsys.readouterr().err


# --- v2: seis valores propios en archivo numerado ----------------------------------

def v2_file(tmp_path, values=V2_VALUES, mode=0o600):
    f = tmp_path / ".env"
    f.write_text("\r\n".join(f"{i}:{v}" for i, v in enumerate(values, 1)) + "\r\n", encoding="utf-8", newline="")
    f.chmod(mode)
    return f


def test_v2_admin_importa_y_el_nodo_redime_con_el_archivo(tmp_path, monkeypatch, capsys):
    api, store, settings = make(tmp_path)
    from app import admin
    f = v2_file(tmp_path)
    assert admin.main(["import", "--phrase-file", str(f), "--node-id", "comercia-node-b", "--role", "comercia-worker",
                       "--service-token-ref", "node-b"], settings=settings) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["schema"] == SCHEME_V2 and "bootstrap_words" not in out
    monkeypatch.setattr(client, "_post", as_post(api))
    rc = client.main(["enroll", "--mdm-path", str(tmp_path / "mdm.xml"), "--team", "lingering-moon-097c",
                      "--enrollment-id", out["enrollment_id"], "--broker-url", "https://broker.test",
                      "--phrase-file", str(f)])
    printed = capsys.readouterr()
    assert rc == 0 and state(api, out["enrollment_id"]) == "CONSUMED"
    assert CSECRET in (tmp_path / "mdm.xml").read_text()
    raw_db = settings.database_path.read_bytes()
    for v in V2_VALUES:
        assert v not in printed.out + printed.err and v.encode() not in raw_db


def test_v2_respeta_mayusculas_y_no_mezcla_esquemas(tmp_path):
    api, store, _ = make(tmp_path)
    phrase = client.normalize_phrase_v2(V2_VALUES)
    req = CreateEnrollment(node_id="comercia-node-b", role="comercia-worker", service_token_ref="node-b")
    eid = store.create(req, imported_phrase=phrase)["enrollment_id"]
    assert api.post(f"/v1/enrollments/{eid}/challenge", json={"scheme": SCHEME}).status_code == 400
    cid, bad = proof(api, eid, phrase.lower(), SCHEME_V2)
    assert redeem(api, eid, cid, bad).status_code == 401
    cid, good = proof(api, eid, phrase, SCHEME_V2)
    assert redeem(api, eid, cid, good).status_code == 200


@pytest.mark.parametrize("content", ["1:a\n2:b\n3:c\n4:d\n5:e\n", "1:a\n1:b\n3:c\n4:d\n5:e\n6:f\n",
                                     "1:a\n2:b b\n3:c\n4:d\n5:e\n6:f\n", "a\nb\nc\nd\ne\nf\n"])
def test_v2_archivo_invalido(tmp_path, content):
    f = tmp_path / ".env"
    f.write_text(content)
    f.chmod(0o600)
    with pytest.raises(client.EnrollError):
        client.normalize_phrase_v2(client.read_numbered_file(str(f)))


def test_v2_archivo_legible_por_otros_se_rechaza(tmp_path):
    with pytest.raises(client.EnrollError):
        client.read_numbered_file(str(v2_file(tmp_path, mode=0o644)))


def test_admin_http_apagado_y_cli_local(tmp_path, capsys):
    settings = Settings(database_path=tmp_path / "b.sqlite3", master_key=b"k" * 32, admin_token=ADMIN,
                        service_tokens={"node-b": {"auth_client_id": CID, "auth_client_secret": CSECRET, "policy": policy()}},
                        admin_http=False)
    api = TestClient(create_app(settings))
    h = {"Authorization": f"Bearer {ADMIN}"}
    assert api.post("/v1/enrollments", headers=h, json={"node_id": "comercia-node-b", "role": "comercia-worker",
                                                        "service_token_ref": "node-b"}).status_code == 404
    from app import admin
    assert admin.main(["import", "--phrase-file", str(v2_file(tmp_path)), "--node-id", "comercia-node-b",
                       "--role", "comercia-worker", "--service-token-ref", "node-b"], settings=settings) == 0
    eid = json.loads(capsys.readouterr().out)["enrollment_id"]
    assert api.get(f"/v1/enrollments/{eid}", headers=h).status_code == 404
    assert api.post(f"/v1/enrollments/{eid}/revoke", headers=h).status_code == 404
    assert api.post(f"/v1/enrollments/{eid}/challenge", json={"scheme": SCHEME_V2}).status_code == 200
    assert admin.main(["status", "--enrollment-id", eid], settings=settings) == 0
    assert json.loads(capsys.readouterr().out)["state"] == "CHALLENGED"
    assert admin.main(["revoke", "--enrollment-id", eid], settings=settings) == 0
    assert json.loads(capsys.readouterr().out)["state"] == "REVOKED"



@pytest.mark.parametrize("final", ["consume", "revoke", "max-attempts"])
def test_challenge_no_reescribe_estados_finales(tmp_path, monkeypatch, final):
    clock = FrozenClock(monkeypatch)
    api, store, _ = make(tmp_path)
    item = create(api)
    eid = item["enrollment_id"]
    phrase = " ".join(item["bootstrap_words"])
    if final == "consume":
        cid, p = proof(api, eid, phrase)
        assert redeem(api, eid, cid, p).status_code == 200
        expected = "CONSUMED"
    elif final == "revoke":
        assert api.post(f"/v1/enrollments/{eid}/revoke", headers={"Authorization": f"Bearer {ADMIN}"}).status_code == 204
        expected = "REVOKED"
    else:
        for _ in range(3):
            cid, _p = proof(api, eid, phrase)
            redeem(api, eid, cid, "0" * 64)
        expected = "REVOKED"
    clock.advance(601)
    assert api.post(f"/v1/enrollments/{eid}/challenge", json={"scheme": SCHEME}).status_code == 409
    assert state(api, eid) == expected


@pytest.mark.parametrize("values,why", [
    (["a"] * 6, "repetidos y cortos"),
    (["abcdef", "bcdefg", "cdefgh", "defghi", "efghij", "fghijk"], "un solo tipo de caracteres"),
    (["Ab1", "Cd2", "Ef3", "Gh4", "Ij5", "Kl6"], "cortos"),
    (["Alfa#1x", "Alfa#1x", "GAMMA_42", "d€lta.Q", "EPSx!9", "Zeta%9w"], "valor repetido"),
])
def test_v2_minimos_de_fuerza(values, why):
    with pytest.raises(client.EnrollError):
        client.normalize_phrase_v2(values)


def test_conexiones_sqlite_se_cierran(tmp_path):
    api, store, _ = make(tmp_path)
    with store._connect() as conn:
        pass
    with pytest.raises(Exception):
        conn.execute("SELECT 1")


def test_cliente_manda_la_llave_de_access_sin_imprimirla(tmp_path, monkeypatch, capsys):
    f = tmp_path / "access.env"
    f.write_text("CF_ACCESS_CLIENT_ID=gate-id.access\nCF_ACCESS_CLIENT_SECRET=gate-secret-0123456789\n")
    f.chmod(0o644)
    with pytest.raises(client.EnrollError):
        client.read_access_file(str(f))
    f.chmod(0o600)
    seen = []

    class Resp:
        def __init__(self, body):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n):
            return self.body

    class Opener:
        def open(self, request, timeout):
            seen.append(dict(request.header_items()))
            raise client.urllib.error.HTTPError(request.full_url, 403, "Forbidden", {}, None)

    monkeypatch.setattr(client.urllib.request, "build_opener", lambda *a, **k: Opener())
    v2 = v2_file(tmp_path)
    rc = client.main(["enroll", "--mdm-path", str(tmp_path / "m.xml"), "--team", "lingering-moon-097c",
                      "--enrollment-id", "enr-0123456789abcdef01234567", "--broker-url", "https://broker.test",
                      "--phrase-file", str(v2), "--access-file", str(f)])
    out = capsys.readouterr()
    assert rc == client.EXIT_BROKER
    headers = {k.lower(): v for k, v in seen[0].items()}
    assert headers["cf-access-client-id"] == "gate-id.access"
    assert headers["cf-access-client-secret"] == "gate-secret-0123456789"
    assert headers["user-agent"].startswith("axis-enroll/")
    assert "gate-secret" not in out.out + out.err
