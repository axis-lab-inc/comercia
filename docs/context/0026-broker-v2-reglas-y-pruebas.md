# 0026 · Broker del #17: v2 con valores propios, reglas reforzadas y pruebas

- **Fecha:** 2026-12-12
- **Autor de la petición:** usuario de la sesión del nodo C (`nodo-c`)
- **Entrada anterior:** 0025-broker-axis-enrollment.md

## Petición

> el .env con las 66 palabras tiene el numero:valor de la palabra para el enrolamiento

> esta en desktop de axis-rds checalo ya tiene los cvalores doridark o los va copiar en su propio .env

> cotinua con la 17 ahi se hara todo el enrolamiento, manda las insytrucciones a tareves del P:r a droidark

> si el 16 ya no necsario mergealo y continua en el 17, no abras hasta teerne videncia de enrolamiento

Decisión del usuario sobre el `.env`: «Contrato v2 con tus valores».

## Decisiones

- El broker del #17 es la base. Esta sesión tenía otra implementación en `c/broker-enrolamiento-0025`, sin PR; se integró aquí lo que al #17 le faltaba y esa rama queda descartada.
- **v2:** seis valores propios en un archivo `1:valor` … `6:valor`.
  - Se normalizan con NFKC sin pasar a minúsculas.
  - El admin los importa en local (`app.admin import`) y el nodo enrola con `--phrase-file` o `-PhraseFile`.
  - El archivo tiene que estar protegido (`0600` o ACL solo de Administradores y SYSTEM) y se borra al consumir la solicitud.
  - Es una excepción documentada a dos reglas de v1: que la frase la genere el broker y que nunca se escriba en un archivo.
- El `.env` del escritorio de `axis-rdp` tiene seis valores `1:` a `6:`. No se leyó ni se mostró ninguno: solo se revisó su forma. Si droidark los copia, su nodo necesita **otra** solicitud.
- Reglas nuevas del broker:
  - cada reto vale un solo intento;
  - `redeem` revisa si la solicitud caducó;
  - el verificador se borra al cerrar;
  - las credenciales solo se entregan con una política Service Auth ligada exactamente al token del nodo; si no, `503 BLOCKED` y la solicitud no se consume;
  - los tokens se leen de un archivo `0600`;
  - el arranque es solo HTTPS.
- El #16 se fusiona por orden del usuario. Es la base congelada del cliente. El #17 sigue en borrador hasta tener evidencia de un enrolamiento real.

## Cambios

- `network-pilot/enrollment-broker/app/main.py`: v2, política, caducidad, un intento por reto, borrado del verificador, tokens desde archivo, `no-store` y sin `/docs`.
- Archivos nuevos en `network-pilot/enrollment-broker/`:
  - `app/admin.py` y `app/serve.py`;
  - `requirements*.txt`, con hashes;
  - `tests/test_broker_extra.py`.
- `tests/test_broker.py`: el fixture ahora lleva la política y la prueba de 3 intentos usa un reto nuevo cada vez.
- `network-pilot/enrollment/`: el cliente acepta `--phrase-file`; los scripts aceptan `--phrase-file` y `-PhraseFile`; el README tiene la sección v2.

## Verificación

- Broker: 32/32 en `python:3.12.7-slim` (las 6 originales y 26 nuevas). Cliente y scripts: 30/30.
- `shellcheck` sin hallazgos y el parser de PowerShell 7.4 sin errores.
- `uninstall.sh` es idempotente en Debian 12: tres corridas con `rc=0`.

## Pendientes

- [ ] Desplegar el broker con TLS y fijar su URL.
- [ ] Crear en `Axis- Lab` un service token por nodo con su política Service Auth y cargarlos en el archivo de tokens `0600`.
- [ ] Mover y proteger el `.env` del escritorio, e importarlo con `app.admin import`.
- [ ] Hacer un enrolamiento real con evidencia: `warp-cli status = Connected`, el registro visible en el panel y `/peer/health` entre los dos nodos. La prueba R1 también es obligatoria.
- [ ] Validación cruzada de droidark según las instrucciones publicadas en el #17.

## Prompt de continuación

Lee `network-pilot/enrollment-broker/README.md` y `network-pilot/enrollment/README.md`. Con el service token y la política reales, despliega el broker con TLS, importa la frase v2 y enrola un nodo. Publica en el #17 la evidencia: `enrollment-report/v1`, el estado de WARP, el registro en el panel y el resultado de R1. Solo entonces saca el #17 de borrador.
