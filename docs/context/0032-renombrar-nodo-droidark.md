# 0032 · El nodo de droidark se llama `node-droidark`

- **Fecha:** 2026-12-22
- **Autor de la petición:** usuario de la sesión del nodo C (`nodo-c`)
- **Entrada anterior:** 0031-preparacion-enrolamiento-nodo-b.md

## Petición

> camnbia a node-droidark

(Contexto: en la sesión del nodo C se confundía «B» de ComercIA con el nodo B de la malla de Axis, que es otra red. El usuario pidió que el nodo de droidark deje de llamarse «nodo B».)

## Decisiones

- La computadora física de droidark se identifica como **`node-droidark`**, en vez de `comercia-node-b`, para no confundirla con el nodo B de la malla de Axis. Su rol sigue siendo `comercia-worker`.
- La referencia del service token de *Device enrollment* en el `tokens.json` del broker también pasa a llamarse `node-droidark`, en vez de `node-b`. El token de Cloudflare se crea con ese mismo nombre.
- El token `node-b` creado el 2026-12-14 venció ese mismo día (02:23 UTC del 2026-12-15) y nunca se cargó en el broker. No se reutiliza: hay que crear el token `node-droidark` con su política *Service Auth*.
- Las entradas 0024 a 0031 no se editan. Donde dicen `comercia-node-b`, `node-b` o «nodo B», a partir de esta entrada se lee `node-droidark`.
- Las pruebas del broker y del piloto health conservan sus nombres de ejemplo: son datos de prueba, no la identidad de un nodo.

## Cambios

- `network-pilot/enrollment-broker/README.md` y `app/admin.py` (docstring): el ejemplo de importación usa `--node-id node-droidark --service-token-ref node-droidark`, y el ejemplo de `tokens.json`, la clave `node-droidark`.
- `network-pilot/enrollment/enrollment.env.example`: `AXIS_NODE_ALIAS=node-droidark`.
- `network-pilot/enrollment/README.md`: el ejemplo de `enrollment-report/v1` usa `node_id` `node-droidark`.
- `network-pilot/README.md` y `network-pilot/docker-compose.yml`: el servicio y el `NODE_ID` del lado ComercIA del piloto health pasan a `node-droidark`.
- No cambia la lógica del broker ni del cliente, y tampoco `docs/whitepaper.md`.
- En el nodo C, fuera de Git: la frase del nodo de droidark y la entrada del `tokens.json` del broker se renombran a `node-droidark`. Sigue sin credenciales.

## Pendientes

- [ ] **Usuario (nodo C):** crear en Cloudflare el service token `node-droidark`, con una vigencia de al menos una semana, y su política *Service Auth*, asociada a la aplicación de permisos de enrolamiento. Después, cargar sus credenciales en el `tokens.json` del broker (`0600`) y reiniciar el contenedor.
- [ ] **Nodo C:** importar la frase con `python -m app.admin import --phrase-file … --node-id node-droidark --role comercia-worker --service-token-ref node-droidark`, justo cuando droidark esté listo: la solicitud caduca en 10 minutos.
- [ ] **droidark:** cambiar `AXIS_NODE_ALIAS` a `node-droidark` en su `enrollment.env` local antes de ejecutar `install.sh`.
- [ ] El token `node-c` y el enrolamiento del propio nodo C siguen pendientes (0028, 0030).

## Prompt de continuación

Lee las entradas 0024 a 0032 y la conversación del PR #21 y del PR de esta entrada. El nodo de droidark es `node-droidark`. Comprueba que el `tokens.json` del broker tenga la entrada `node-droidark` con credenciales (solo su forma, sin mostrar valores). Coordina en el PR la ventana de 10 minutos, importa la frase y responde con el `enrollment_id`. No publiques la frase, las credenciales, la Mesh IP ni rutas privadas.
