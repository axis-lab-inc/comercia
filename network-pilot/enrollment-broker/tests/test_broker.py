import base64
import hashlib
import hmac
import json
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.main import SCHEME, Settings, create_app, derive_verifier


def make_client(tmp_path):
    settings = Settings(
        database_path=tmp_path / "broker.sqlite3",
        master_key=b"m" * 32,
        admin_token="a" * 32,
        service_tokens={"node-a": {"auth_client_id": "client-id-test", "auth_client_secret": "secret-test",
                                   "policy": {"decision": "non_identity", "include": [{"service_token": "node-a"}]}}},
    )
    return TestClient(create_app(settings)), settings


def create(client):
    response = client.post(
        "/v1/enrollments",
        headers={"Authorization": "Bearer " + "a" * 32},
        json={"node_id": "axis-node-a", "role": "axis-worker", "service_token_ref": "node-a"},
    )
    assert response.status_code == 201
    return response.json()


def proof_for(client, enrollment):
    challenge = client.post(
        f"/v1/enrollments/{enrollment['enrollment_id']}/challenge", json={"scheme": SCHEME}
    ).json()
    verifier = derive_verifier(" ".join(enrollment["bootstrap_words"]), base64.b64decode(challenge["salt"]))
    nonce = base64.b64decode(challenge["nonce"])
    message = f"{SCHEME}|proof|{enrollment['enrollment_id']}|".encode() + nonce
    return challenge, hmac.new(verifier, message, hashlib.sha256).hexdigest()


def test_health_y_admin_obligatorio(tmp_path):
    client, _ = make_client(tmp_path)
    assert client.get("/health/ready").json()["status"] == "ready"
    assert client.post("/v1/enrollments", json={}).status_code == 401


def test_generacion_hash_y_no_persistencia_de_frase(tmp_path):
    client, settings = make_client(tmp_path)
    enrollment = create(client)
    assert len(enrollment["bootstrap_words"]) == 6
    assert len(enrollment["contract_sha256"]) == 64
    status_response = client.get(
        f"/v1/enrollments/{enrollment['enrollment_id']}",
        headers={"Authorization": "Bearer " + "a" * 32},
    ).json()
    canonical = json.dumps(status_response["contract"], ensure_ascii=False, sort_keys=True,
                           separators=(",", ":")).encode()
    assert hashlib.sha256(canonical).hexdigest() == enrollment["contract_sha256"]
    raw_db = settings.database_path.read_bytes()
    for word in enrollment["bootstrap_words"]:
        assert word.encode() not in raw_db


def test_canje_unico_compatible_con_cliente_16(tmp_path):
    client, _ = make_client(tmp_path)
    enrollment = create(client)
    challenge, proof = proof_for(client, enrollment)
    payload = {"challenge_id": challenge["challenge_id"], "proof": proof}
    first = client.post(f"/v1/enrollments/{enrollment['enrollment_id']}/redeem", json=payload)
    assert first.status_code == 200
    assert first.json() == {"auth_client_id": "client-id-test", "auth_client_secret": "secret-test"}
    assert client.post(f"/v1/enrollments/{enrollment['enrollment_id']}/redeem", json=payload).status_code == 409


def test_tres_pruebas_invalidas_revocan(tmp_path):
    client, _ = make_client(tmp_path)
    enrollment = create(client)
    # Cada reto vale un intento (0026): cada prueba inválida usa un reto nuevo.
    for _ in range(3):
        challenge, _ = proof_for(client, enrollment)
        payload = {"challenge_id": challenge["challenge_id"], "proof": "0" * 64}
        assert client.post(f"/v1/enrollments/{enrollment['enrollment_id']}/redeem", json=payload).status_code == 401
    status_response = client.get(
        f"/v1/enrollments/{enrollment['enrollment_id']}",
        headers={"Authorization": "Bearer " + "a" * 32},
    )
    assert status_response.json()["state"] == "REVOKED"


def test_doble_redeem_concurrente_solo_entrega_una_vez(tmp_path):
    client, _ = make_client(tmp_path)
    enrollment = create(client)
    challenge, proof = proof_for(client, enrollment)
    payload = {"challenge_id": challenge["challenge_id"], "proof": proof}

    def redeem():
        return client.post(f"/v1/enrollments/{enrollment['enrollment_id']}/redeem", json=payload).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        codes = sorted(pool.map(lambda _: redeem(), range(2)))
    assert codes == [200, 409]


def test_service_token_desconocido_bloquea(tmp_path):
    client, _ = make_client(tmp_path)
    response = client.post(
        "/v1/enrollments",
        headers={"Authorization": "Bearer " + "a" * 32},
        json={"node_id": "axis-node-b", "role": "axis-worker", "service_token_ref": "missing"},
    )
    assert response.status_code == 409

