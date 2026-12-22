# Piloto REST de salud Axis–ComercIA

Este piloto ejecuta el mismo servicio FastAPI en dos computadoras o contenedores. La identidad se configura explícitamente mediante variables de entorno; nunca se publica el hostname real.

## Contratos

- `GET /health`: identidad lógica, rol, versión y estado.
- `GET /health/live`: confirma que el proceso responde.
- `GET /health/ready`: confirma que `NODE_ID` y `NODE_ROLE` están configurados.
- `GET /peer/health`: consulta el `/health` del otro nodo y devuelve latencia y SHA-256 del payload recibido.

El hash `identity_sha256` identifica de manera reproducible la combinación de esquema, alias, rol y versión. No autentica al nodo y no reemplaza mTLS ni las políticas de Cloudflare.

## Prueba local de las dos instancias

```bash
docker compose -f network-pilot/docker-compose.yml up --build
```

En otra terminal:

```bash
curl http://127.0.0.1:8101/health
curl http://127.0.0.1:8102/health
curl http://127.0.0.1:8101/peer/health
curl http://127.0.0.1:8102/peer/health
```

## Ejecución en dos computadoras

Antes, enrola cada computadora en la red privada con `network-pilot/enrollment/` (instrucciones en `network-pilot/enrollment/README.md`).


Cada computadora construye la misma imagen, pero usa alias y rol distintos.

Computadora A:

```bash
docker build -t axis-health network-pilot/health-service
docker run --rm --name axis-health \
  -e NODE_ID=axis-node-a \
  -e NODE_ROLE=axis-controller \
  -e PEER_URL=http://MESH_IP_B:8000 \
  -p MESH_IP_A:8000:8000 axis-health
```

Computadora B:

```bash
docker build -t axis-health network-pilot/health-service
docker run --rm --name axis-health \
  -e NODE_ID=node-droidark \
  -e NODE_ROLE=comercia-worker \
  -e PEER_URL=http://MESH_IP_A:8000 \
  -p MESH_IP_B:8000:8000 axis-health
```

`MESH_IP_A` y `MESH_IP_B` son las direcciones privadas asignadas por Cloudflare. Docker enlaza el puerto únicamente a esa interfaz. Además se debe aplicar una política o firewall que permita TCP 8000 solo entre los dos nodos. No se debe abrir `8000` a Internet.

## Pruebas unitarias

```bash
cd network-pilot/health-service
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
pytest
```

## Criterio inicial de aceptación

1. Ambos `/health/ready` responden `200`.
2. Cada nodo reporta el alias y rol esperados.
3. Ambos `/peer/health` responden `reachable: true`.
4. Ningún puerto queda expuesto a Internet.
5. Las respuestas no contienen frases, tokens, hostname, IP pública ni secretos.
