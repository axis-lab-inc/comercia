# 0029 · Correcciones por la revisión de droidark en el #17

- **Fecha:** 2026-12-12
- **Autor de la petición:** usuario de la sesión del nodo C (`nodo-c`). Las observaciones son de droidark, validador secundario del #17.
- **Entrada anterior:** 0028-tunel-cloudflare-broker.md

## Petición

> mandale al agente del droidark que mande la infor acio de su ip publica

Al revisar el #17 aparecieron dos observaciones de droidark sobre el broker. Como el broker es responsabilidad de esta sesión, se atienden aquí.

## Decisiones

- **Estados finales.** `/challenge` comprueba el estado **antes** que la caducidad. `CONSUMED`, `REVOKED` y `EXPIRED` son finales: una llamada sin autenticar ya no puede reescribirlos y responde 409. El `UPDATE` de caducidad solo afecta a `CREATED` y `CHALLENGED`.
- **Fuerza mínima de v2:**
  - seis valores distintos;
  - cada uno de al menos 6 caracteres y 2 tipos de caracteres;
  - fuerza total estimada de al menos 72 bits, la misma que en v1.

  La frase real del usuario cumple estos mínimos: se comprobó sin mostrarla. La excepción de v2 al requisito de CSPRNG queda registrada en `docs/network/axis-comercia-vpn.md`. El whitepaper no trata la red privada, así que no cambia.
- **Conexiones SQLite.** `BrokerStore._connect` es ahora un context manager que hace commit o rollback y **siempre cierra** la conexión.
- **Instrucciones de pruebas.** Se usa `python -m pytest`, porque `requirements.txt` no instala el paquete `app`, y `pytest==9.0.1` queda fijado para el cliente.

## Cambios

- `network-pilot/enrollment-broker/app/main.py`: orden estado → caducidad y `_connect` con cierre.
- `network-pilot/enrollment/client/axis_enroll.py`: mínimos de v2.
- `network-pilot/enrollment-broker/tests/test_broker_extra.py`:
  - pruebas de estados finales (consumida, revocada por el admin y revocada por intentos);
  - pruebas de mínimos de v2 y de cierre de conexiones;
  - `V2_VALUES` ajustado a los mínimos.
- `docs/network/axis-comercia-vpn.md`, más los dos README.

## Verificación

- Broker: 41/41. Cliente y scripts: 30/30.
- La reproducción de droidark (consumida y luego `/challenge` pasados 10 minutos) ahora queda `CONSUMED`.

## Pendientes

- [ ] Redesplegar el broker en C con esta versión.
- [ ] La IP pública de la red de droidark, por canal privado, para el Bypass de Access.
- [ ] Aplicación Access para `enroll.axis-lab.dev` (Bypass) y service tokens con su política.

## Prompt de continuación

Redespliega con `deploy-local.sh` y comprueba el health. Cuando exista la aplicación Access, verifica `https://enroll.axis-lab.dev/health/ready` y sigue con el `READY` de droidark en el #17.
