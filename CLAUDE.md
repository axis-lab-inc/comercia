# ComercIA: instrucciones para sesiones de Claude

Antes de trabajar en este repositorio, recupera el contexto así:

1. Lee `docs/context/README.md` (formato del registro).
2. Lee **todas** las entradas de `docs/context/` en orden numérico (`0001-…`, `0002-…`, …). La última entrada tiene el estado actual y un prompt de continuación.
3. Lee `docs/whitepaper.md`, que es el documento vivo del concepto.

Reglas al hacer cambios:

- Cada actualización deja **una entrada nueva** en `docs/context/` con el siguiente número libre de 4 dígitos (cuenta también los de PR abiertos, ver `docs/context/README.md`) y el formato de `docs/context/README.md`. Nunca edites entradas anteriores; si algo cambió, la entrada nueva lo dice.
- Si la actualización cambia el concepto, actualiza también `docs/whitepaper.md` y menciónalo en la entrada.
- Idioma del proyecto: español.
- El código es solo de pruebas y prototipos (`math-engine/`, `network-pilot/`): la etapa actual es de análisis y diseño. No escribas código sin que el usuario lo pida.

## Sincronización y comunicación obligatoria entre sesiones

Toda sesión de Claude, en cualquier computadora, debe aplicar el protocolo de `docs/collaboration/session-protocol.md`.

La expresión «escuchar a `main`» significa ejecutar checkpoints verificables; una sesión no debe afirmar que mantiene escucha continua en segundo plano.

Antes de leer el contexto, antes de modificar archivos, antes de publicar commits y antes de terminar:

1. Actualiza las referencias remotas y registra el SHA actual de `origin/main` como `base_sha`.
2. Comprueba si `main` avanzó desde el checkpoint anterior. Si avanzó, detén la edición, revisa los cambios y vuelve a evaluar conflictos y decisiones.
3. Si existe un PR de trabajo, lee su conversación completa: comentarios, revisiones, solicitudes de cambio, checks y nuevos commits.
4. Registra en el PR toda observación, bloqueo, respuesta, entrega o relevo usando el evento trazable definido en el protocolo.
5. Antes de resolver una observación, responde en el mismo PR y enlaza el identificador del evento que la originó.

Reglas de coordinación:

- Cada sesión declara un `session_id` y un alias no sensible de computadora `node_id`; no se publican hostname, IP, usuario local, secretos ni rutas privadas.
- Ninguna sesión modifica la rama de otra sesión sin autorización explícita.
- Una observación en chat local no cuenta como comunicada hasta quedar registrada en el PR.
- No se ignoran observaciones nuevas. Se contestan como `ACK`, `RESOLVED` o `BLOCKED`.
- Los eventos forman una cadena mediante `reply_to`; el identificador se calcula con SHA-256 sobre JSON canónico.
- Un PR no está listo para fusionarse mientras existan eventos `OBSERVATION` o `BLOCKED` sin cierre trazable.

## Catálogo de issues

Cada issue se cataloga al inicio del título con su categoría, su versión y un número de serie, y lleva la etiqueta de GitHub de su categoría y versión:

| Categoría | Alcance (descripción provisional, a confirmar por el usuario) |
|---|---|
| `MATH_ENGINE` | Motor matemático, grafos, benchmarks y contrato de corridas. |
| `BACKEND` | Servicios y APIs. |
| `FRONTEND` | Interfaz y clientes. |
| `BASE` | Entornos, datos y despliegue. |
| `EVENTOS` | Mensajería y flujos asíncronos. |

- Formato del título: `[CATEGORIA-V.001-NNN] Descripción`, por ejemplo `[MATH_ENGINE-V.001-000] Definir contrato SHA-256 para corridas y recuperación`.
- `V.001` es la versión de la categoría; una versión nueva se registra en una entrada de `docs/context/`.
- `NNN` es el número de serie del issue dentro de su categoría y versión: empieza en `000` y sube de uno en uno, sin reutilizar números.
- Etiqueta de GitHub: `CATEGORIA-V.001` (por ejemplo `MATH_ENGINE-V.001`).
- No se toma un issue sin catalogar: primero se le asigna su categoría, versión y serie.
- Los issues se abren conforme se construye y conceptualiza el flujo de negocio, descrito en `docs/context-flujo-negocio/README.md`. No se abren por adelantado: cada issue sale de un paso del flujo y se enlaza en ese paso.

## Red privada Axis–ComercIA

La investigación y futura implementación de conectividad privada entre Axis y ComercIA se rige por `docs/network/axis-comercia-vpn.md`.

- GitHub y el timeline del PR siguen siendo el plano oficial de control y auditoría. La VPN es un plano de datos; no sustituye los eventos trazables.
- No se abre una red plana. Kafka, MongoDB, Redis y frontends requieren identidad de carga, cifrado de aplicación y permisos mínimos independientes de la VPN.
- Las seis palabras sirven únicamente para enrolamiento de un solo uso. Su SHA-256 es un identificador/verificador protegido, no una clave de sesión, una clave privada ni un certificado.
- Después del enrolamiento se emite una identidad mTLS de corta duración; la frase se revoca y no se guarda en repositorio, comentarios, logs ni telemetría.
- No se despliega infraestructura ni se conectan datos reales hasta aprobar modelo de amenazas, ACL, revocación, rotación, pruebas negativas y rollback.
- No se declara una tecnología VPN ganadora sin benchmark reproducible.

