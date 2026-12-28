# 0028 · Túnel con nombre de Cloudflare para el broker y admin solo local

- **Fecha:** 2026-12-12
- **Autor de la petición:** usuario de la sesión del nodo C (`nodo-c`)
- **Entrada anterior:** 0027-broker-desplegado-en-nodo-c.md

## Petición

> y droidark esta en otra red por eso es la vpn, los ip son fijas junstamene para evitar eso

Decisión del usuario sobre cómo publicar el broker: «Túnel con nombre en Axis- Lab».

## Decisiones

- El nodo de droidark está en otra red y no alcanza el WiFi de C. Para su enrolamiento, el broker se publica con un túnel con nombre de Cloudflare en la cuenta de `Axis- Lab`. No se usa un quick tunnel ni se abre un puerto en el router.
- El túnel solo deja pasar `health`, `challenge` y `redeem`. El resto responde 404 en Cloudflare.
- La administración por HTTP queda apagada (`AXIS_BROKER_ADMIN_HTTP=0`): crear, consultar el estado y revocar se hace solo en local, con `app.admin`.
- El túnel verifica el certificado del broker con la CA privada. El nodo remoto usa el certificado público de Cloudflare.
- Las IPs de los nodos son fijas, según el usuario, así que el certificado con SAN `192.168.1.136` no se va a desactualizar.

## Cambios

- `app/main.py`: `admin_http` (`AXIS_BROKER_ADMIN_HTTP`).
- `app/admin.py`: subcomandos `status` y `revoke`.
- `tests/test_broker_extra.py`: prueba nueva del admin apagado por HTTP y de la CLI local.
- `deploy/deploy-local.sh`: red Docker `axis-enroll`, SAN `DNS:axis-enrollment-broker`, reemisión del certificado si cambian los SAN y admin HTTP apagado.
- `deploy/tunnel.sh`: nuevo, con `login`, `up` y `down`.

## Verificación

- Broker: 33/33. `shellcheck` sin hallazgos en `tunnel.sh` y `deploy-local.sh`.
- Redespliegue en C: el certificado se reemitió con la misma CA (`1b0b6aa2…017f`), el health responde por HTTPS y la administración por la red da 404.
- Desde la red `axis-enroll`, `https://axis-enrollment-broker:8443/health/ready` responde con TLS verificado.
- `cloudflared tunnel ingress validate` da OK. `ingress rule` envía `health`, `challenge` y `redeem` al broker; crear, consultar, revocar y `/docs` van a 404.

## Pendientes

- [ ] El usuario ejecuta `deploy/tunnel.sh login` en C y elige un hostname de un dominio de su cuenta.
- [ ] `tunnel.sh up` y prueba de `health` por el hostname público.
- [ ] Service tokens `node-b` y `node-c` con su política Service Auth, y sus credenciales cargadas en `tokens.json`.
- [ ] Enrolamiento de las dos computadoras con evidencia y la prueba R1. Después, `tunnel.sh down`.

## Prompt de continuación

Comprueba que exista `~/.cloudflared/cert.pem`. Ejecuta `deploy/tunnel.sh up --data ~/axis-enrollment --hostname <hostname>` y pasa el hostname a droidark por un canal privado. Sigue con el `READY` del #17.
