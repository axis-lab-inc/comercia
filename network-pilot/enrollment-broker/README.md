# Axis Enrollment Broker

Continuación del contrato provisional del PR #16. Este servicio convierte seis
palabras de un solo uso en una prueba de posesión y entrega temporalmente el
service token concreto que permite registrar un nodo headless en Cloudflare One.
Cloudflare nunca recibe las palabras.

## Estado

El broker y sus pruebas locales están implementados. La prueba real permanece
`BLOCKED` hasta aprovisionar en `Axis- Lab` un service token por nodo y una
política `Service Auth` que seleccione ese token concreto.

## Seguridad del bootstrap

- Seis tokens pronunciables generados con CSPRNG.
- Espacio de 4096 tokens por posición: 72 bits para seis selecciones.
- Vigencia predeterminada de 10 minutos y máximo tres intentos.
- El SQLite guarda únicamente el verificador Argon2id cifrado con AES-256-GCM.
- El canje usa una transacción `BEGIN IMMEDIATE`: dos canjes concurrentes no
  pueden recibir el secreto.
- Las palabras se devuelven una sola vez al administrador y no se registran.

## Contrato v2: seis valores propios (0026)

Por decisión del usuario, además de las palabras generadas (v1) se aceptan **seis valores propios** en un archivo numerado `1:valor` … `6:valor`. Se normalizan con NFKC sin pasar a minúsculas; cada valor tiene de 1 a 64 caracteres, sin espacios. El admin los importa **en local**, sin red y sin imprimirlos:

```bash
python -m app.admin import --phrase-file /ruta/protegida/frase.env \
  --node-id node-droidark --role comercia-worker --service-token-ref node-droidark
# → {"schema": "axis-comercia-enrollment/v2", "enrollment_id": "enr-…", "contract_sha256": "…", "expires_at": "…"}
```

El nodo enrola con `install.sh --phrase-file` o `install.ps1 -PhraseFile`, como explica `../enrollment/README.md`. Si dos nodos usan los mismos valores, cada uno necesita **su propia** solicitud, porque cada una se consume una sola vez.

## Reglas añadidas en 0026

- **Un reto, un intento.** Cada reto se marca como usado al primer `redeem`, acierte o no. Un reto nuevo invalida el anterior.
- **Caducidad de la solicitud.** `redeem` también revisa que la solicitud no haya caducado (410 y estado `EXPIRED`).
- **Verificador cifrado.** Se borra al consumir, revocar o expirar la solicitud.
- **Política Service Auth concreta.** Cada service token del secret store lleva su `policy`, con `decision: non_identity` y que incluya **exactamente** `[{service_token: <ref>}]`. Si no, la respuesta es `503 BLOCKED`, sin entregar ni consumir. Se rechazan `any_valid_service_token`, otras acciones y políticas con más de un token.
- **Tokens desde un archivo protegido.** `AXIS_SERVICE_TOKENS_FILE` es un archivo `0600` y es la vía preferida sobre `AXIS_SERVICE_TOKENS_JSON`.
- **Solo HTTPS.** Se arranca con `python -m app.serve --cert … --key …`, que no arranca sin certificado. No hay `/docs` ni OpenAPI, y todas las respuestas llevan `Cache-Control: no-store`.
- **Dependencias fijadas.** `requirements.txt` y `requirements-test.txt` usan las versiones de `pyproject.toml` con hashes (`pip --require-hashes`).

## Despliegue en un nodo con Docker (0027)

```bash
network-pilot/enrollment-broker/deploy/deploy-local.sh --data ~/axis-enrollment \
  --san IP:<IP-LAN-del-nodo>,DNS:<alias> [--port 8443]
```

El script es idempotente. Hace lo siguiente:

- **CA privada del piloto:** EC P-256, válida 1 año. Su certificado `tls/ca.pem` es **público** y se entrega a los nodos.
- **Certificado del broker:** 90 días, con los SAN indicados.
- **`broker.env`:** master key y token de admin, aleatorios.
- **`tokens.json`:** todos estos archivos quedan `0600` dentro de una carpeta `0700`.
- **Contenedor `axis-enrollment-broker`:**
  - `--read-only` y `--cap-drop ALL`;
  - `no-new-privileges`, sin root;
  - `--restart unless-stopped`.
- **Verificación:** comprueba `/health/ready` por HTTPS contra la CA.

No imprime secretos: solo la huella SHA-256 de la CA y el health.

En WSL con `networkingMode=mirrored` hace falta una regla de entrada **Hyper-V** para TCP 8443, limitada a la LAN, igual que la regla `AxisNode8750`.

```powershell
$v = (Get-NetFirewallHyperVRule -Name AxisNode8750).VMCreatorId
New-NetFirewallHyperVRule -Name AxisEnroll8443Lan -DisplayName 'Axis Enrollment broker 8443 (LAN)' -Direction Inbound `
  -VMCreatorId $v -Protocol TCP -LocalPorts 8443 -RemoteAddresses <LAN>/24 -Action Allow
```

**Importar una frase v2 dentro del contenedor.** El archivo debe estar en `--data`:

```bash
docker exec axis-enrollment-broker python -m app.admin import --phrase-file /srv/axis/<archivo>.env \
  --node-id <alias> --role <rol> --service-token-ref <ref>
```

**El nodo fija la CA del broker:** `install.sh --broker-ca ca.pem`, `install.ps1 -BrokerCa ca.pem`, o `AXIS_BROKER_CA` en `enrollment.env`. Con CA fijada, el cliente solo confía en esa CA.

## Publicación para nodos fuera de la red: túnel con nombre (0028)

Un nodo que está en otra red y todavía no tiene VPN no alcanza el broker por la LAN o el WiFi. Para ese caso, el broker se publica con un **túnel con nombre de Cloudflare** en la cuenta de `Axis- Lab`. `cloudflared` corre en Docker, versión `2026.12.0` fijada por digest.

```bash
deploy/tunnel.sh login                                            # una vez, interactivo: abre la URL en el navegador
deploy/tunnel.sh up --data ~/axis-enrollment --hostname enroll.<dominio>
deploy/tunnel.sh down                                             # al terminar la ventana de enrolamiento
```

- **Rutas que pasan:** solo `/health/ready` y `/v1/enrollments/enr-<24 hex>/(challenge|redeem)`. Todo lo demás responde `404` desde Cloudflare; se comprobó con `cloudflared tunnel ingress rule`.
- **Administración:** con `AXIS_BROKER_ADMIN_HTTP=0`, el broker tampoco expone la administración por la red. Se hace solo en local, con `docker exec axis-enrollment-broker python -m app.admin import|status|revoke`.
- **Origen:** el túnel llega al broker por la red Docker `axis-enroll` y verifica su certificado con la CA privada (`caPool`, `originServerName`).
- **Nodo:** usa el certificado público de Cloudflare, así que por el túnel **no** necesita `--broker-ca`.

## Configuración

```bash
export AXIS_BROKER_DB=/var/lib/axis-enrollment/broker.sqlite3
export AXIS_BROKER_ADMIN_TOKEN='<32 caracteres aleatorios o más>'
export AXIS_BROKER_MASTER_KEY='<base64url de 32 bytes>'
export AXIS_SERVICE_TOKENS_FILE=/etc/axis-enrollment/tokens.json   # 0600; forma:
#   {"node-droidark":{"auth_client_id":"...","auth_client_secret":"...",
#              "policy":{"decision":"non_identity","include":[{"service_token":"node-droidark"}]}}}
python -m app.serve --cert cert.pem --key key.pem --host <IP-privada> --port 8443
```

Los valores anteriores son secretos y se inyectan desde el entorno o un secret
store; nunca se agregan al repositorio ni a comentarios del PR.

## Flujo

1. Un administrador crea la solicitud con `POST /v1/enrollments` y recibe
   `enrollment_id` y las seis palabras una sola vez.
2. El cliente de #16 llama `/challenge` y `/redeem`.
3. El broker consume la solicitud y entrega el service token una sola vez.
4. El cliente registra WARP y ejecuta la prueba R1 descrita en #16.

## Pruebas

```bash
python -m venv .venv
. .venv/bin/activate
pip install --require-hashes -r requirements.txt -r requirements-test.txt
python -m pytest -q tests   # «python -m»: el paquete app no se instala con requirements.txt
# o bien: pip install -e '.[test]' && pytest -q
```

Las pruebas cubren autorización administrativa, ausencia de la frase en la
persistencia, compatibilidad Argon2id/HMAC, revocación por intentos, replay,
doble canje concurrente y bloqueo de tokens no aprovisionados.

