# 0027 · Broker desplegado en el nodo C y prueba HTTPS de punta a punta

- **Fecha:** 2026-12-12
- **Autor de la petición:** usuario de la sesión del nodo C (`nodo-c`)
- **Entrada anterior:** 0026-broker-v2-reglas-y-pruebas.md

## Petición

> sera desplegado aqui , continua con todo lo demas automaticamnete hasta el enrollemnt cuando cousmas la api de la otra computdora

## Decisiones

- El broker corre en el nodo C de Axis. El contenedor `axis-enrollment-broker` es de solo lectura, sin root, sin capacidades y se reinicia solo.
  - Escucha HTTPS en el puerto 8443 de la LAN.
  - La regla Hyper-V `AxisEnroll8443Lan` solo deja entrar TCP 8443 desde la LAN `/24`.
- El broker usa una CA privada del piloto (EC P-256). El cliente fija esa CA con `--ca-file`, `--broker-ca`, `-BrokerCa` o `AXIS_BROKER_CA`; con CA fijada no confía en ninguna otra.
- La URL del broker **no** se publica en el PR, porque el protocolo prohíbe publicar IPs. La entrega el usuario por un canal privado. En el PR solo va la huella de la CA.
- El `.env` del escritorio de `axis-rdp` se movió a la carpeta protegida del broker, con permisos `0600`. Se verificó que la copia es idéntica antes de borrar el original y que tiene la forma v2 (6 valores). Ningún valor se leyó ni se mostró.
- `tokens.json` tiene la entrada `node-b` con su política Service Auth concreta, pero **sin credenciales**. El canje responde `503 BLOCKED` sin consumir hasta que el usuario cargue el service token real.
- La solicitud de la otra computadora se importa cuando esa computadora publique `READY` en el #17 mencionando a `@oesquivel81`, porque la solicitud caduca a los 10 minutos.

## Cambios

- `network-pilot/enrollment-broker/`: `Dockerfile`, `.dockerignore` en `network-pilot/` y `deploy/deploy-local.sh`.
- `network-pilot/enrollment/`:
  - el cliente acepta `--ca-file` y exige TLS 1.2 o superior;
  - los scripts aceptan `--broker-ca`, `-BrokerCa` y `AXIS_BROKER_CA`;
  - se actualizaron el README y `enrollment.env.example`.

## Verificación

- El despliegue es idempotente: corrió dos veces y la huella de la CA (`1b0b6aa2…017f`) no cambió.
- `/health/ready` responde por HTTPS desde la IP de la LAN.
- Prueba de punta a punta por la LAN, con el cliente real en `python:3.12.7-slim`, valores v2 sintéticos y la CA fijada:
  - el broker aceptó la prueba Argon2id+HMAC (`attempts=0`);
  - respondió `503 BLOCKED` por falta de credenciales;
  - la solicitud quedó `CHALLENGED`, sin consumir, y no se escribió `mdm.xml`.
  - Después se revocó la solicitud y se borraron los valores sintéticos.
- Sin la CA fijada, el cliente rechaza el TLS del broker (`URLError`, `rc=3`).
- Cliente: 30/30. `shellcheck` sin hallazgos en `deploy-local.sh` e `install.sh`.

## Pendientes

- [ ] El usuario carga el Client ID y el Client Secret reales del token `node-b` en `tokens.json` (`0600`) y crea la política Service Auth en `Axis- Lab`.
- [ ] La otra computadora publica `READY` en el #17 mencionando a `@oesquivel81`. Esta sesión importa la solicitud y responde con el `enrollment_id`.
- [ ] Hacer el enrolamiento real con evidencia (`Connected`, registro en el panel, `/peer/health`) y la prueba R1.

## Prompt de continuación

Revisa `docker ps` (`axis-enrollment-broker`) y `/health/ready`. Cuando llegue el `READY` de la otra computadora, ejecuta `docker exec axis-enrollment-broker python -m app.admin import --phrase-file /srv/axis/frase-node-b.env --node-id comercia-node-b --role comercia-worker --service-token-ref node-b` y responde en el #17 con el `enrollment_id`.
