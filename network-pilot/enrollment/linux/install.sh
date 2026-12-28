#!/usr/bin/env bash
# Enrolamiento de un nodo Linux (Debian/Ubuntu) en la red privada Axis–ComercIA
# como "headless client device" del Cloudflare One Client (service token + mdm.xml).
#
# Uso (como root, desde una terminal interactiva):
#   sudo ./install.sh --env-file ../enrollment.env --enrollment-id <id> --broker-url https://<broker>
#
# La frase de seis palabras la pide client/axis_enroll.py con entrada oculta.
# Nunca va en argumentos, variables, archivos ni salida.
set -euo pipefail
umask 077

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLIENT_DIR="$(cd "$SCRIPT_DIR/../client" && pwd)"
readonly SCRIPT_DIR CLIENT_DIR
readonly MDM_PATH="/var/lib/cloudflare-warp/mdm.xml"
readonly VENV="/opt/axis-enroll/venv"
readonly KEYRING="/usr/share/keyrings/cloudflare-warp-archive-keyring.gpg"
readonly APT_LIST="/etc/apt/sources.list.d/cloudflare-client.list"
readonly MESH_RANGE="100.96.0.0/12"

# Códigos de salida: 0 OK, 2 uso, 3 broker, 4 local, 10 BLOCKED (falta dependencia externa).
ENROLLMENT_ID="" BROKER_URL="" TEAM="" ALIAS="" ROLE="" AUTO_CONNECT="1" HEALTH_PORT="8000"
SKIP_INSTALL=0 CREDENTIALS_WRITTEN=0 PHRASE_FILE="" KEEP_PHRASE_FILE=0 BROKER_CA="" ACCESS_FILE=""

log() { printf '[axis-enroll] %s\n' "$*" >&2; }
die() { log "ERROR: $2"; exit "$1"; }

usage() {
  cat >&2 <<'EOF'
Uso: sudo install.sh --enrollment-id ID --broker-url https://HOST [opciones]
  --env-file F       lee AXIS_* de un archivo (ver ../enrollment.env.example)
  --team T           organización técnica de Cloudflare One (AXIS_TEAM)
  --alias A          alias lógico del nodo (AXIS_NODE_ALIAS)
  --role R           rol del nodo (AXIS_NODE_ROLE)
  --auto-connect N   0..1440 (AXIS_AUTO_CONNECT, por defecto 1)
  --health-port P    puerto del piloto health (AXIS_HEALTH_PORT, por defecto 8000)
  --skip-install     no instala ni actualiza el cliente
  --broker-ca F      CA privada del broker (AXIS_BROKER_CA), PEM
  --access-file F    llave de Cloudflare Access de la URL del broker (AXIS_ACCESS_FILE), 0600
  --phrase-file F    contrato v2: archivo numerado 1:valor … 6:valor, 0600 de root;
                     se borra al consumir el enrolamiento salvo --keep-phrase-file
EOF
  exit 2
}

load_env_file() {
  local file="$1" key value
  [[ -f "$file" ]] || die 2 "no existe $file"
  while IFS='=' read -r key value || [[ -n "$key" ]]; do
    [[ -z "$key" || "$key" == \#* ]] && continue
    value="${value%\"}"; value="${value#\"}"
    case "$key" in
      AXIS_ENROLLMENT_ID) ENROLLMENT_ID="$value" ;;
      AXIS_BROKER_URL) BROKER_URL="$value" ;;
      AXIS_TEAM) TEAM="$value" ;;
      AXIS_NODE_ALIAS) ALIAS="$value" ;;
      AXIS_NODE_ROLE) ROLE="$value" ;;
      AXIS_AUTO_CONNECT) AUTO_CONNECT="$value" ;;
      AXIS_HEALTH_PORT) HEALTH_PORT="$value" ;;
      AXIS_BROKER_CA) BROKER_CA="$value" ;;
      AXIS_ACCESS_FILE) ACCESS_FILE="$value" ;;
      *) die 2 "clave no admitida en $file: $key (el archivo no lleva secretos)" ;;
    esac
  done < "$file"
}

parse_args() {
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --env-file) load_env_file "${2:?}"; shift 2 ;;
      --enrollment-id) ENROLLMENT_ID="${2:?}"; shift 2 ;;
      --broker-url) BROKER_URL="${2:?}"; shift 2 ;;
      --team) TEAM="${2:?}"; shift 2 ;;
      --alias) ALIAS="${2:?}"; shift 2 ;;
      --role) ROLE="${2:?}"; shift 2 ;;
      --auto-connect) AUTO_CONNECT="${2:?}"; shift 2 ;;
      --health-port) HEALTH_PORT="${2:?}"; shift 2 ;;
      --skip-install) SKIP_INSTALL=1; shift ;;
      --phrase-file) PHRASE_FILE="${2:?}"; shift 2 ;;
      --broker-ca) BROKER_CA="${2:?}"; shift 2 ;;
      --access-file) ACCESS_FILE="${2:?}"; shift 2 ;;
      --keep-phrase-file) KEEP_PHRASE_FILE=1; shift ;;
      -h|--help) usage ;;
      *) log "argumento desconocido: $1"; usage ;;
    esac
  done
  [[ -n "$ENROLLMENT_ID" ]] || die 2 "falta --enrollment-id"
  [[ -n "$TEAM" && -n "$ALIAS" && -n "$ROLE" ]] || die 2 "faltan --team, --alias o --role"
  [[ "$HEALTH_PORT" =~ ^[0-9]{1,5}$ ]] || die 2 "--health-port inválido"
  if [[ -z "$BROKER_URL" ]]; then
    die 10 "BLOCKED: no hay URL del broker Axis Enrollment (servicio pendiente; no se inventa)"
  fi
}

# Si algo falla después de escribir las credenciales, se quitan igual.
cleanup() {
  local rc=$?
  if [[ "$CREDENTIALS_WRITTEN" == 1 ]] && grep -q 'auth_client_secret' "$MDM_PATH" 2>/dev/null; then
    "$VENV/bin/python" -I "$CLIENT_DIR/axis_enroll.py" strip-credentials \
      --mdm-path "$MDM_PATH" --team "$TEAM" --auto-connect "$AUTO_CONNECT" >/dev/null || true
    log "credenciales temporales retiradas del mdm.xml (salida $rc)"
  fi
  exit "$rc"
}
trap cleanup EXIT

install_client() {
  [[ "$SKIP_INSTALL" == 1 ]] && { log "se omite la instalación del cliente"; return; }
  # shellcheck source=/dev/null
  . /etc/os-release
  [[ "${ID:-}" == "debian" || "${ID:-}" == "ubuntu" || "${ID_LIKE:-}" == *debian* ]] \
    || die 4 "solo Debian/Ubuntu en este piloto (ID=${ID:-?})"
  apt-get update -qq
  apt-get install -y -qq curl gpg python3 python3-venv ca-certificates >/dev/null
  curl --proto '=https' --tlsv1.2 -fsSL https://pkg.cloudflareclient.com/pubkey.gpg \
    | gpg --yes --dearmor -o "$KEYRING"
  echo "deb [signed-by=$KEYRING] https://pkg.cloudflareclient.com/ ${VERSION_CODENAME:?} main" > "$APT_LIST"
  apt-get update -qq
  apt-get install -y -qq cloudflare-warp >/dev/null
}

install_helper() {
  if [[ ! -x "$VENV/bin/python" ]]; then
    python3 -m venv "$VENV"
  fi
  "$VENV/bin/pip" install -q --disable-pip-version-check --require-hashes -r "$CLIENT_DIR/requirements.txt"
}

warp() { warp-cli --accept-tos "$@"; }

wait_connected() {
  local _
  for _ in $(seq 1 30); do
    if warp status 2>/dev/null | grep -q 'Connected' && warp registration show >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}

mesh_ip() {
  # Solo para uso local (bind y health). Nunca se imprime ni se reporta.
  ip -o -4 addr show 2>/dev/null | awk '{print $4}' | cut -d/ -f1 | while read -r addr; do
    python3 -I -c 'import ipaddress,sys; sys.exit(0 if ipaddress.ip_address(sys.argv[1]) in ipaddress.ip_network(sys.argv[2]) else 1)' \
      "$addr" "$MESH_RANGE" && { echo "$addr"; break; }
  done
}

health_check() {
  local ip="$1" path body code sha
  for path in /health/ready /peer/health; do
    body="$(curl -s -m 5 -w '\n%{http_code}' "http://$ip:$HEALTH_PORT$path" || true)"
    code="${body##*$'\n'}"; body="${body%$'\n'*}"
    sha="$(printf '%s' "$body" | sha256sum | cut -d' ' -f1)"
    printf '{"path":"%s","http":"%s","payload_sha256":"%s"}' "$path" "${code:-000}" "$sha"
    [[ "$path" == /health/ready ]] && printf ','
  done
}

main() {
  parse_args "$@"
  [[ "$(id -u)" == 0 ]] || die 4 "ejecuta como root (sudo)"
  if [[ -n "$PHRASE_FILE" ]]; then
    [[ -f "$PHRASE_FILE" ]] || die 2 "no existe el archivo de la frase"
    [[ "$(stat -c '%u %a' "$PHRASE_FILE")" =~ ^0\ [46]00$ ]] || die 2 "el archivo de la frase debe ser de root y 0600 (chmod 600)"
  else
    [[ -t 0 ]] || die 2 "se necesita una terminal interactiva para la frase"
  fi

  log "1/6 cliente Cloudflare One"; install_client
  log "2/6 cliente de enrolamiento"; install_helper

  log "3/6 reto con el broker y mdm.xml temporal"
  CREDENTIALS_WRITTEN=1
  local phrase_args=()
  [[ -n "$PHRASE_FILE" ]] && phrase_args=(--phrase-file "$PHRASE_FILE")
  [[ -n "$BROKER_CA" ]] && phrase_args+=(--ca-file "$BROKER_CA")
  [[ -n "$ACCESS_FILE" ]] && phrase_args+=(--access-file "$ACCESS_FILE")
  "$VENV/bin/python" -I "$CLIENT_DIR/axis_enroll.py" enroll --mdm-path "$MDM_PATH" --team "$TEAM" \
    --auto-connect "$AUTO_CONNECT" --enrollment-id "$ENROLLMENT_ID" --broker-url "$BROKER_URL" \
    "${phrase_args[@]}" >/dev/null
  # La frase ya quedó consumida en el broker: el archivo no sirve más.
  if [[ -n "$PHRASE_FILE" && "$KEEP_PHRASE_FILE" == 0 ]]; then
    shred -u "$PHRASE_FILE" 2>/dev/null || rm -f "$PHRASE_FILE"
    log "archivo de la frase borrado (consumida)"
  fi

  log "4/6 registro y conexión"
  systemctl restart warp-svc
  wait_connected || die 4 "el cliente no quedó registrado y conectado en 60 s"

  log "5/6 se retiran las credenciales temporales"
  "$VENV/bin/python" -I "$CLIENT_DIR/axis_enroll.py" strip-credentials \
    --mdm-path "$MDM_PATH" --team "$TEAM" --auto-connect "$AUTO_CONNECT" >/dev/null
  CREDENTIALS_WRITTEN=0
  sleep 10
  wait_connected || die 10 "BLOCKED: el registro se perdió al quitar las credenciales (ver README, R1)"

  log "6/6 health del piloto"
  local ip checks state="ENROLLED"
  ip="$(mesh_ip)"
  if [[ -z "$ip" ]]; then
    checks='{"path":"/health/ready","http":"000","payload_sha256":null}'; state="ENROLLED_NO_MESH_IP"
  else
    checks="$(health_check "$ip")"
  fi
  printf '{"schema":"axis-comercia.enrollment-report/v1","enrollment_id":"%s","node_id":"%s","role":"%s","state":"%s","checks":[%s]}\n' \
    "$ENROLLMENT_ID" "$ALIAS" "$ROLE" "$state" "$checks"
}

main "$@"
