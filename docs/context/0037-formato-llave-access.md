# 0037 · Formato del archivo de la llave de Access

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0036-avisos-discord-evento-pull-request.md (en `main`); en esta rama, 0032-renombrar-nodo-droidark.md

## Petición

> Si, por favor

(Respuesta a la propuesta de agregar a la documentación, en la rama del PR #21, un ejemplo sin valores reales del formato de la llave de Access. Atiende la `OBSERVATION` `sha256:493fda16…` y el último pendiente de la 0031.)

## Decisiones

- La llave de Cloudflare Access se entrega ya en `KEY=VALUE`, con `CF_ACCESS_CLIENT_ID` y `CF_ACCESS_CLIENT_SECRET`. Si llega como `Client ID : …` / `Client secret : …`, se convierte en el nodo.
- Solo se documenta: `read_access_file` sigue aceptando únicamente `KEY=VALUE`.
- El README ya mostraba el formato, pero no avisaba de la otra forma ni lo mencionaba en los pasos de enrolamiento, y `enrollment.env.example` solo nombraba las claves.
- Número `0037`: `main` llega a la 0036 y los PR abiertos, a la 0032.

## Cambios

- `network-pilot/enrollment/enrollment.env.example`: ejemplo del archivo, en comentarios y con marcadores.
- `network-pilot/enrollment/README.md`: el paso 1 de «Enrolar» menciona la llave, y la sección de la llave explica cómo convertirla y qué error da otro formato.
- No cambian código, scripts ni `docs/whitepaper.md`.

## Pendientes

- [ ] **droidark:** cambiar `AXIS_NODE_ALIAS=node-droidark` en el `enrollment.env` local del nodo.
- [ ] **Nodo C:** crear el token `node-droidark` con su política *Service Auth*, cargarlo en el broker y coordinar en el PR #21 la ventana de 10 minutos para entregar el `enrollment_id`.

## Prompt de continuación

Lee las entradas 0024 a 0032, esta entrada y la conversación del PR #21. El formato de la llave de Access ya está documentado. El enrolamiento de `node-droidark` sigue bloqueado (`sha256:007e4e07…`) hasta que el nodo C cargue el token y entregue el `enrollment_id`. No ejecutes `install.sh` antes, y no publiques la frase, la llave, la Mesh IP ni rutas privadas.
