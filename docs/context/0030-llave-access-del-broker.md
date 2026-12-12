# 0030 · Llave de Cloudflare Access para la URL pública del broker

- **Fecha:** 2026-12-12
- **Autor de la petición:** usuario de la sesión del nodo C (`nodo-c`)
- **Entrada anterior:** 0029-revision-droidark-broker.md

## Petición

El usuario creó con el asistente de Cloudflare la aplicación Access `enroll` para `enroll.axis-lab.dev`, con la política *Service Auth* (`non_identity`) ligada al service token `axis-token`. Decisión del usuario: «Mantener Service Auth».

## Decisiones

- El 403 `error code: 1050` lo causaba la opción «deny unmatched requests» de la organización Zero Trust: un hostname sin aplicación Access se rechaza. Con la aplicación creada, sin cabeceras ahora se recibe el 403 de Access, que es lo esperado.
- `axis-token` es **solo la llave de la puerta** de `enroll.axis-lab.dev`. No es un token de *Device enrollment* de WARP: esos los entrega el broker, uno por nodo (`node-b`, `node-c`).
- Por eso hay dos llaves: el token de Access para llegar al broker y los seis valores para canjear la solicitud. Ya no hace falta la IP pública de droidark.
- El cliente lee `CF_ACCESS_CLIENT_ID` y `CF_ACCESS_CLIENT_SECRET` de un archivo protegido (`--access-file`, `-AccessFile` o `AXIS_ACCESS_FILE`). Ningún valor va en argumentos, logs ni en el PR.

## Cambios

- `network-pilot/enrollment/client/axis_enroll.py`: `read_access_file` y las cabeceras `CF-Access-Client-*`.
- `linux/install.sh` y `windows/install.ps1`: `--access-file` y `-AccessFile`. En Windows se comprueba la ACL del archivo.
- `enrollment.env.example`: `AXIS_ACCESS_FILE`.
- README y una prueba nueva en `tests/test_broker_extra.py`.

## Verificación

- Broker: 42/42. Cliente y scripts: 30/30.
- `shellcheck` sin hallazgos y el parser de PowerShell sin errores.
- `https://enroll.axis-lab.dev/health/ready` sin cabeceras responde 403 de Access.

## Pendientes

- [ ] Probar el túnel con la llave de Access desde C: el usuario deja `~/axis-enrollment/access-gate.env` (`0600`).
- [ ] Entregarle a droidark la llave de Access y la frase por un canal privado.
- [ ] Crear los service tokens `node-b` y `node-c` de *Device enrollment*, con su política, y cargar sus credenciales en `tokens.json`.
- [ ] Evaluar si el broker debe validar `Cf-Access-Jwt-Assertion` como defensa adicional.

## Prompt de continuación

Con `~/axis-enrollment/access-gate.env` presente, prueba `/health/ready` por `enroll.axis-lab.dev` con esas cabeceras, sin imprimirlas. Después sigue con el `READY` de droidark en el #17.

## Verificación por la URL pública (añadido el mismo día, antes de fusionar)

- `access-gate.env` (`0600`) quedó en `~/axis-enrollment`, movido desde el escritorio. Su forma se revisó sin mostrar los valores.
- Con la llave de Access, `https://enroll.axis-lab.dev/health/ready` responde 200. Sin la llave responde el 403 de Access.
- Cloudflare bloquea el User-Agent por defecto de urllib (`error code: 1010`). Por eso el cliente ahora manda `User-Agent: axis-enroll/1.0 (+https://github.com/droidark/comercia)`.
- Prueba de punta a punta **por internet**, con valores v2 sintéticos y la llave de Access:
  - el broker aceptó la prueba (`attempts=0`);
  - respondió `503 BLOCKED` porque faltan las credenciales de `node-b`;
  - la solicitud quedó `CHALLENGED` y no se consumió; después se revocó.
- La misma prueba sin la llave de Access da 403.
- Broker: 42/42. Cliente: 30/30.
