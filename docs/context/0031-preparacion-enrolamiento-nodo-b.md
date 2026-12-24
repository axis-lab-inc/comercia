# 0031 · Preparación del enrolamiento del nodo B (droidark)

- **Fecha:** 2026-12-13
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0030-llave-access-del-broker.md

## Petición

> En download ya .env y un .env_2 con esto trata de completar la conexion

> Todo lo necesario va a ir conforme la estructura del repositorio. Estos pendientes es una excelente idea para que subas los comentarios de los pendientes y hagas un nuevo PR

## Decisiones

- El nodo B (`comercia-node-b`, rol `comercia-worker`) se enrola por la URL pública `https://enroll.axis-lab.dev`. El certificado lo presenta Cloudflare, así que `AXIS_BROKER_CA` queda vacía; la CA privada del piloto solo hace falta para llegar al broker sin el túnel.
- La llave de Access llegó con el formato `Client ID : …` / `Client secret : …`. El cliente (`read_access_file`) espera `CF_ACCESS_CLIENT_ID=` y `CF_ACCESS_CLIENT_SECRET=`, así que se convirtió en el nodo sin mostrar los valores. Para el siguiente nodo, la llave debe entregarse ya en el formato `KEY=VALUE`.
- La frase v2 llegó en el formato numerado esperado (`1:` a `6:`, seis líneas, sin `\r`). Se comprobó solo su forma.
- La frase y la llave van a archivos `0600` de root, fuera del repositorio. `enrollment.env` (gitignorado) queda con `AXIS_ENROLLMENT_ID=PENDIENTE` hasta que el broker emita la solicitud.
- No se ejecuta `install.sh` todavía: sin `enrollment_id` y sin las credenciales de `node-b` en el broker, el canje terminaría en `503 BLOCKED` (ver 0030) o gastaría la solicitud.

## Cambios

- Solo esta entrada. No cambian código, scripts ni `docs/whitepaper.md`.
- En el nodo B (fuera de Git): `enrollment.env` con `AXIS_BROKER_URL=https://enroll.axis-lab.dev`, `AXIS_ACCESS_FILE` apuntando al archivo protegido de la llave, alias y rol del nodo.

## Verificación

- `https://enroll.axis-lab.dev/health/ready` desde el nodo B, con el User-Agent del cliente:
  - sin la llave de Access: `403`;
  - con la llave de Access: `200` y `{"status":"ready","schema":"axis-comercia-enrollment/v1"}`.
- La llave y la frase no se imprimieron en ningún log, comentario ni archivo del repositorio.

## Pendientes

- [ ] **Octavio (nodo C):** importar la frase del nodo B en el broker (`python -m app.admin import --phrase-file … --node-id comercia-node-b --role comercia-worker --service-token-ref node-b`) y responder en el PR con el `enrollment_id`.
- [ ] **Octavio (nodo C):** crear el service token `node-b` de *Device enrollment*, con su política *Service Auth* ligada a ese token, y cargar sus credenciales en `tokens.json` del broker. Sin esto el canje responde `503 BLOCKED`.
- [ ] **droidark (nodo B):** mover la frase y la llave a archivos `0600` de root y borrar las copias originales con `shred`.
- [ ] **droidark (nodo B):** levantar el piloto health (`network-pilot/README.md`) para que `/health/ready` y `/peer/health` den `200` al final del enrolamiento.
- [ ] **droidark (nodo B):** con el `enrollment_id`, ejecutar `sudo ./install.sh --env-file ../enrollment.env --phrase-file <frase>` y publicar en el PR solo la línea JSON `axis-comercia.enrollment-report/v1`.
- [ ] Documentar en `enrollment.env.example` o en el README el formato exacto del archivo de la llave de Access, para que no se vuelva a entregar como `Client ID : …`.

## Prompt de continuación

Lee las entradas 0024 a 0031 y la conversación del PR de esta entrada. Si Octavio ya respondió con el `enrollment_id` y confirmó que `node-b` está cargado en el broker, pon el id en `network-pilot/enrollment/enrollment.env` del nodo B y pide al usuario ejecutar `install.sh` con `sudo`. Publica en el PR el reporte JSON y un evento `RESOLVED`; no publiques la frase, la llave, la Mesh IP ni rutas privadas.
