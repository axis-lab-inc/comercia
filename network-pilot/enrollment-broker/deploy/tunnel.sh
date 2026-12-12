#!/usr/bin/env bash
# Túnel con nombre de Cloudflare para publicar el broker durante el enrolamiento
# de nodos que todavía no están en la VPN. cloudflared corre en Docker (versión fijada).
#
#   tunnel.sh login                                   # interactivo: abre la URL en el navegador
#   tunnel.sh up --data ~/axis-enrollment --hostname enroll.<dominio>
#   tunnel.sh down
#
# El túnel solo deja pasar /health/ready y /v1/enrollments/<id>/(challenge|redeem);
# todo lo demás responde 404 en Cloudflare. La administración del broker es solo local.
set -euo pipefail
umask 077

IMAGE="cloudflare/cloudflared:2026.12.0@sha256:cfe98613e211b393c5dd7dfd7adc4d302a16d87d7601b5f193edf343cc1e0254"
CF_DIR="${CF_DIR:-$HOME/.cloudflared}"
TUNNEL_NAME="axis-enrollment"
CONTAINER="axis-enrollment-tunnel"
NETWORK="axis-enroll"
BROKER="axis-enrollment-broker"

cf() { docker run --rm --user "$(id -u):$(id -g)" -e HOME=/cf -v "$CF_DIR:/cf" "$IMAGE" --origincert /cf/cert.pem "$@"; }

cmd="${1:-}"; shift || true
case "$cmd" in
  login)
    mkdir -p "$CF_DIR"; chmod 700 "$CF_DIR"
    docker run --rm -it --user "$(id -u):$(id -g)" -e HOME=/cf -v "$CF_DIR:/cf" "$IMAGE" tunnel login
    # Con HOME=/cf, cloudflared deja el certificado en /cf/.cloudflared/cert.pem: se sube a $CF_DIR.
    if [[ -f "$CF_DIR/.cloudflared/cert.pem" ]]; then
      mv "$CF_DIR/.cloudflared/cert.pem" "$CF_DIR/cert.pem"
      rmdir "$CF_DIR/.cloudflared" 2>/dev/null || true
    fi
    [[ -f "$CF_DIR/cert.pem" ]] || { echo "no se generó cert.pem" >&2; exit 4; }
    chmod 600 "$CF_DIR/cert.pem"; echo '{"step":"logged-in"}'
    ;;
  up)
    DATA="" HOSTNAME_=""
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --data) DATA="${2:?}"; shift 2 ;;
        --hostname) HOSTNAME_="${2:?}"; shift 2 ;;
        *) echo "argumento desconocido: $1" >&2; exit 2 ;;
      esac
    done
    [[ -n "$DATA" && -n "$HOSTNAME_" ]] || { echo "uso: tunnel.sh up --data DIR --hostname H" >&2; exit 2; }
    [[ -f "$CF_DIR/cert.pem" ]] || { echo "BLOCKED: falta 'tunnel.sh login'" >&2; exit 10; }
    if ! cf tunnel list -o json 2>/dev/null | grep -q "\"name\":\"$TUNNEL_NAME\""; then
      cf tunnel create "$TUNNEL_NAME" >/dev/null
    fi
    TID="$(cf tunnel list -o json | python3 -c "import json,sys; print(next(t['id'] for t in json.load(sys.stdin) if t['name']=='$TUNNEL_NAME'))")"
    cf tunnel route dns --overwrite-dns "$TUNNEL_NAME" "$HOSTNAME_" >/dev/null
    cp "$DATA/tls/ca.pem" "$CF_DIR/broker-ca.pem"
    cat > "$CF_DIR/config.yml" <<CFG
tunnel: $TID
credentials-file: /cf/$TID.json
no-autoupdate: true
ingress:
  - hostname: $HOSTNAME_
    path: ^/(health/ready|v1/enrollments/enr-[a-f0-9]{24}/(challenge|redeem))$
    service: https://$BROKER:8443
    originRequest:
      caPool: /cf/broker-ca.pem
      originServerName: $BROKER
      noTLSVerify: false
  - service: http_status:404
CFG
    chmod 600 "$CF_DIR"/*.json "$CF_DIR/config.yml"
    docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
    docker run -d --name "$CONTAINER" --network "$NETWORK" --restart unless-stopped --user "$(id -u):$(id -g)" \
      --read-only --cap-drop ALL --security-opt no-new-privileges -e HOME=/cf -v "$CF_DIR:/cf:ro" \
      "$IMAGE" tunnel --config /cf/config.yml run >/dev/null
    for _ in $(seq 1 30); do
      if curl -sf "https://$HOSTNAME_/health/ready" >/dev/null 2>&1; then break; fi
      sleep 2
    done
    printf '{"tunnel":"%s","hostname":"%s","health":%s,"admin_por_tunel":%s}\n' "$TUNNEL_NAME" "$HOSTNAME_" \
      "$(curl -sf "https://$HOSTNAME_/health/ready" || echo null)" \
      "$(curl -s -o /dev/null -w '%{http_code}' -X POST "https://$HOSTNAME_/v1/enrollments")"
    ;;
  down)
    docker rm -f "$CONTAINER" >/dev/null 2>&1 || true; echo '{"step":"tunnel-down"}'
    ;;
  *) echo "uso: tunnel.sh login | up --data DIR --hostname H | down" >&2; exit 2 ;;
esac
