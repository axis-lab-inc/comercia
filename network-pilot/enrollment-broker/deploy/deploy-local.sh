#!/usr/bin/env bash
# Despliegue del broker Axis Enrollment en un nodo con Docker. Idempotente.
#
#   deploy-local.sh --data ~/axis-enrollment --san IP:192.168.1.10,DNS:nodo [--port 8443] [--bind 0.0.0.0]
#
# Crea, solo si faltan y con permisos 0600 dentro de una carpeta 0700:
#   tls/ca.key, tls/ca.pem      CA privada del piloto (ca.pem es pública: se entrega a los nodos)
#   tls/server.key, server.pem  certificado del broker firmado por esa CA, con los SAN dados
#   broker.env                  AXIS_BROKER_MASTER_KEY y AXIS_BROKER_ADMIN_TOKEN (aleatorios)
#   tokens.json                 service tokens {ref: {auth_client_id, auth_client_secret, policy}};
#                               se crea vacío ({}): sin token y política reales, redeem da BLOCKED
# Después construye la imagen y (re)crea el contenedor `axis-enrollment-broker`.
# Nunca imprime secretos: solo rutas, huellas SHA-256 de la CA y el estado.
set -euo pipefail
umask 077

DATA="" SAN="" PORT=8443 BIND="0.0.0.0" NAME="axis-enrollment-broker"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --data) DATA="${2:?}"; shift 2 ;;
    --san) SAN="${2:?}"; shift 2 ;;
    --port) PORT="${2:?}"; shift 2 ;;
    --bind) BIND="${2:?}"; shift 2 ;;
    *) echo "argumento desconocido: $1" >&2; exit 2 ;;
  esac
done
[[ -n "$DATA" && -n "$SAN" ]] || { echo "uso: deploy-local.sh --data DIR --san IP:x,DNS:y" >&2; exit 2; }
# El túnel (deploy/tunnel.sh) llega al broker por la red Docker con este nombre.
NETWORK="axis-enroll"
SAN="$SAN,DNS:$NAME"

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONTEXT="$(cd "$HERE/../.." && pwd)"   # network-pilot/
mkdir -p "$DATA/tls" "$DATA/db"
chmod 700 "$DATA" "$DATA/tls" "$DATA/db"

if [[ ! -f "$DATA/tls/ca.key" ]]; then
  openssl ecparam -name prime256v1 -genkey -noout -out "$DATA/tls/ca.key"
  openssl req -x509 -new -key "$DATA/tls/ca.key" -sha256 -days 365 \
    -subj "/CN=Axis Enrollment Pilot CA" -addext "basicConstraints=critical,CA:TRUE,pathlen:0" \
    -addext "keyUsage=critical,keyCertSign,cRLSign" -out "$DATA/tls/ca.pem"
fi
# Se reemite el certificado si cambian los SAN pedidos.
if [[ ! -f "$DATA/tls/server.key" || "$(cat "$DATA/tls/san.txt" 2>/dev/null)" != "$SAN" ]]; then
  openssl ecparam -name prime256v1 -genkey -noout -out "$DATA/tls/server.key"
  openssl req -new -key "$DATA/tls/server.key" -subj "/CN=axis-enrollment" -out "$DATA/tls/server.csr"
  printf 'subjectAltName=%s\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\n' "$SAN" \
    > "$DATA/tls/server.ext"
  openssl x509 -req -in "$DATA/tls/server.csr" -CA "$DATA/tls/ca.pem" -CAkey "$DATA/tls/ca.key" -CAcreateserial \
    -days 90 -sha256 -extfile "$DATA/tls/server.ext" -out "$DATA/tls/server.pem" 2>/dev/null
  rm -f "$DATA/tls/server.csr"
  printf '%s' "$SAN" > "$DATA/tls/san.txt"
fi
chmod 600 "$DATA"/tls/*
chmod 644 "$DATA/tls/ca.pem"

if [[ ! -f "$DATA/broker.env" ]]; then
  {
    printf 'AXIS_BROKER_MASTER_KEY=%s\n' "$(openssl rand 32 | basenc --base64url | tr -d '=\n')"
    printf 'AXIS_BROKER_ADMIN_TOKEN=%s\n' "$(openssl rand -hex 32)"
    printf 'AXIS_BROKER_DB=/srv/axis/db/broker.sqlite3\n'
    printf 'AXIS_SERVICE_TOKENS_FILE=/srv/axis/tokens.json\n'
  } > "$DATA/broker.env"
fi
[[ -f "$DATA/tokens.json" ]] || printf '{}\n' > "$DATA/tokens.json"
# La administración es solo local (python -m app.admin): nunca por la red ni por el túnel.
grep -q '^AXIS_BROKER_ADMIN_HTTP=' "$DATA/broker.env" || printf 'AXIS_BROKER_ADMIN_HTTP=0\n' >> "$DATA/broker.env"
chmod 600 "$DATA/broker.env" "$DATA/tokens.json"

docker build -q -f "$CONTEXT/enrollment-broker/Dockerfile" -t "$NAME:local" "$CONTEXT" >/dev/null
docker network inspect "$NETWORK" >/dev/null 2>&1 || docker network create "$NETWORK" >/dev/null
docker rm -f "$NAME" >/dev/null 2>&1 || true
docker run -d --name "$NAME" --network "$NETWORK" --restart unless-stopped --user "$(id -u):$(id -g)" \
  --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges \
  --env-file "$DATA/broker.env" -v "$DATA:/srv/axis" -p "$BIND:$PORT:8443" "$NAME:local" >/dev/null

# Se verifica por la primera IP del SAN (en WSL mirrored, 127.0.0.1 no llega al puerto publicado).
HEALTH_HOST="$(echo "$SAN" | tr ',' '\n' | sed -n 's/^IP://p' | head -1)"
HEALTH_URL="https://${HEALTH_HOST:-localhost}:$PORT/health/ready"
HEALTH="null"
for _ in $(seq 1 30); do
  if HEALTH="$(curl -sf --cacert "$DATA/tls/ca.pem" "$HEALTH_URL")"; then
    break
  fi
  HEALTH="null"
  sleep 1
done
printf '{"container":"%s","port":%s,"ca_sha256":"%s","health":%s}\n' "$NAME" "$PORT" \
  "$(openssl x509 -in "$DATA/tls/ca.pem" -noout -fingerprint -sha256 | cut -d= -f2 | tr -d ':' | tr 'A-F' 'a-f')" \
  "$HEALTH"
