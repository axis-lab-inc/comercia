# Enrolamiento de nodos en la red privada Axis–ComercIA

Instrucciones y scripts para unir una computadora Linux o Windows a la organización Cloudflare One `Axis- Lab` (nombre técnico `lingering-moon-097c`) como **headless client device**. El nodo se enrola con un service token entregado por el broker `Axis Enrollment` y queda en modo WARP con su Mesh IP. Así los dos nodos del piloto health (`../README.md`) se consultan por `/peer/health` sin abrir puertos a Internet.

> **Estado: BLOCKED.** El broker `Axis Enrollment` ya existe en `../enrollment-broker/` (PR #17), pero todavía no hay una URL desplegada ni una política `Service Auth` real en Cloudflare. Sin `AXIS_BROKER_URL`, los scripts salen con el código `10` y el mensaje `BLOCKED`. Este documento no afirma que el autoenrolamiento esté completo.

## Qué hace cada pieza

| Archivo | Qué hace |
|---|---|
| `linux/install.sh` | Instala `cloudflare-warp` desde `pkg.cloudflareclient.com`, enrola, verifica, retira las credenciales y prueba el health. |
| `windows/install.ps1` | Lo mismo en Windows, más una regla de firewall de entrada solo desde el otro nodo. |
| `linux/uninstall.sh`, `windows/uninstall.ps1` | Hacen el rollback y la limpieza. Se pueden ejecutar varias veces. |
| `client/axis_enroll.py` | Lo usan ambos sistemas. Pide la frase con entrada oculta, la normaliza (`axis-comercia-enrollment/v1`), responde el reto con Argon2id y HMAC, y escribe el `mdm.xml` protegido. |
| `client/requirements.txt` | `argon2-cffi`, fijado con hashes (`pip --require-hashes`). |
| `enrollment.env.example` | Configuración pública: id de la solicitud, URL del broker, organización, alias, rol y puerto. No lleva secretos. |
| `tests/` | Pruebas del cliente y validadores estáticos de los cuatro scripts. |

## Antes de enrolar: configuración única en Cloudflare One (administrador)

Esto se hace una sola vez en el panel de `Axis- Lab`. Los scripts no lo hacen.

1. **Service token, uno por nodo piloto.** Créalo en *Access controls → Service credentials → Service tokens*. Un token por nodo hace posible revocar un nodo sin tocar el otro. El Client ID y el Client Secret los custodia el broker; no se copian a GitHub, al chat ni a archivos.
2. **Regla de enrolamiento.** Crea una política con acción **Service Auth**, regla *Include*, selector *Service Token* y el valor de **ese token concreto**. Agrégala en *Team & Resources → Devices → Device profiles → Management → Device enrollment permissions*. **No uses** el selector "Any Access Service Token".
3. **Conectividad Mesh entre dispositivos.** Activa estas opciones:
   - "Allow all Cloudflare One traffic to reach enrolled devices";
   - "Assign a unique IP address to each device";
   - el proxy de Gateway para TCP.

   El *Split Tunnel* debe mandar `100.96.0.0/12` por Cloudflare.
4. **Política de red (Gateway).** Solo permite TCP `8000` entre los dos nodos piloto y bloquea el resto del rango `100.96.0.0/12`. Deny por defecto.

## Requisitos del nodo

- **Linux:** Debian o Ubuntu, `sudo`, `systemd` y una terminal interactiva.
- **Windows:** Windows 10 u 11, PowerShell 5.1 o 7 como administrador, Python 3 (`py.exe`) y `winget`, o el MSI oficial descargado de la página de descargas de Cloudflare One (`-MsiPath`; el script verifica su firma Authenticode).
- **WSL2 (como el nodo C de Axis):** el cliente se instala en **Windows**, no dentro de WSL. Con `networkingMode=mirrored`, WSL ve la Mesh IP de Windows. Los contenedores Docker del piloto se publican en esa IP.
- El piloto health tiene que estar corriendo en el nodo para que el paso de health dé `200`. Ver `../README.md`; enlaza el puerto a la Mesh IP, no a `0.0.0.0`.

## Enrolar

1. El administrador genera en el broker la solicitud del nodo. Le entrega dos cosas por canales distintos (y, si la URL del broker está detrás de Cloudflare Access, también la llave de Access por un canal privado, en el formato `KEY=VALUE` que se muestra más abajo, en «Llave de Cloudflare Access»):
   - el `enrollment_id`, que es público;
   - las **seis palabras**, que son de un solo uso, caducan pronto y se dan en persona o por un canal cifrado. Nunca van en un PR ni en un comentario.
2. En el nodo, copia la configuración pública y ajústala:

   ```bash
   cp network-pilot/enrollment/enrollment.env.example network-pilot/enrollment/enrollment.env
   ```

   `enrollment.env` está en `.gitignore`. Llena `AXIS_ENROLLMENT_ID`, `AXIS_BROKER_URL`, `AXIS_NODE_ALIAS` y `AXIS_NODE_ROLE`.
3. Ejecuta el instalador de tu sistema.

   **Linux:**

   ```bash
   cd network-pilot/enrollment/linux
   sudo ./install.sh --env-file ../enrollment.env
   ```

   **Windows** (PowerShell como administrador):

   ```powershell
   cd network-pilot\enrollment\windows
   powershell -ExecutionPolicy Bypass -File .\install.ps1 -EnvFile ..\enrollment.env -PeerMeshIp <Mesh-IP-del-otro-nodo>
   ```

   La Mesh IP del otro nodo se ve en el panel, en *Networking → Mesh*. Se escribe solo en la consola local, nunca en el PR.
4. Escribe las seis palabras cuando el script las pida. No se muestran. El script hace esto:
   1. Pide un reto al broker (`POST /v1/enrollments/<id>/challenge`).
   2. Responde la prueba (`POST /v1/enrollments/<id>/redeem`).
   3. Recibe las credenciales temporales del service token y las escribe directamente en `mdm.xml`. Ese archivo queda en `0600 root` (Linux) o con ACL solo para Administradores y SYSTEM (Windows).
   4. Reinicia el servicio y espera hasta 60 s a que `warp-cli status` diga `Connected` y `warp-cli registration show` responda.
   5. **Retira las credenciales** del `mdm.xml` y vuelve a comprobar el registro. Si algo falla en cualquier paso, `trap` o `finally` las retiran igual.
   6. Consulta `/health/ready` y `/peer/health` en la Mesh IP local.
5. Al terminar, el script imprime **una sola línea JSON**. Es lo único que se publica en el PR:

   ```json
   {"schema":"axis-comercia.enrollment-report/v1","enrollment_id":"enr-…","node_id":"node-droidark","role":"comercia-worker","state":"ENROLLED","checks":[{"path":"/health/ready","http":"200","payload_sha256":"…"},{"path":"/peer/health","http":"200","payload_sha256":"…"}]}
   ```

   No incluye la frase, tokens, hostname, IP pública ni Mesh IP.

### Variante v2: seis valores propios en un archivo numerado

El usuario decidió en la entrada 0025 que se puede enrolar con **seis valores propios**, guardados en un archivo con este formato:

```text
1:<valor>
2:<valor>
…
6:<valor>
```

Los valores pueden tener mayúsculas, dígitos y símbolos. Se normalizan con NFKC, sin pasar a minúsculas. El admin importa el mismo archivo en el broker con `python -m app.admin import` (ver `../enrollment-broker/README.md`).

1. **Saca el archivo del escritorio y protégelo.** Así nadie más lo lee.

   **Windows** (PowerShell como administrador):

   ```powershell
   New-Item -ItemType Directory -Force C:\ProgramData\AxisEnroll | Out-Null
   Move-Item "$env:USERPROFILE\Desktop\.env" C:\ProgramData\AxisEnroll\frase.env
   icacls C:\ProgramData\AxisEnroll\frase.env /inheritance:r /grant:r "*S-1-5-32-544:F" "*S-1-5-18:F"
   ```

   **Linux:**

   ```bash
   sudo install -m 600 -o root -g root ./.env /root/frase.env && shred -u ./.env
   ```

2. **Enrola con la ruta del archivo**, nunca con los valores:

   ```bash
   sudo ./install.sh --env-file ../enrollment.env --phrase-file /root/frase.env
   ```

   ```powershell
   .\install.ps1 -EnvFile ..\enrollment.env -PhraseFile C:\ProgramData\AxisEnroll\frase.env -PeerMeshIp <Mesh-IP-del-otro-nodo>
   ```

   El script se niega a seguir en dos casos: si en Linux el archivo no es `0600` de root, o si en Windows lo pueden leer Everyone, Users o Authenticated Users.

3. **Fija la CA del broker.** El broker del piloto usa una CA privada: pasa su `ca.pem` con `--broker-ca`, `-BrokerCa` o `AXIS_BROKER_CA`. La huella SHA-256 se publica en el PR #17; compárala antes de usar el archivo.

4. **Llave de Cloudflare Access.** La URL pública del broker (`enroll.axis-lab.dev`) está protegida por una aplicación Access con política *Service Auth*. Para llegar al broker, el instalador manda las cabeceras de ese service token, que es la llave de la puerta. Ese token es **distinto** de los service tokens de *Device enrollment* de WARP que entrega el broker.

   Recibes la llave por un canal privado y la guardas en un archivo protegido:

   ```text
   CF_ACCESS_CLIENT_ID=<…>.access
   CF_ACCESS_CLIENT_SECRET=<…>
   ```

   El administrador la entrega ya así, en `KEY=VALUE`. Si te llega como `Client ID : …` / `Client secret : …`, conviértela en el nodo con un editor: cambia cada etiqueta por su clave y `=`, sin alterar el valor. Con otra forma, el cliente se detiene con «el archivo de Access necesita CF_ACCESS_CLIENT_ID y CF_ACCESS_CLIENT_SECRET». Guarda el archivo fuera del repositorio.

   Protégelo con `chmod 600` en Linux, o en Windows con `icacls <archivo> /inheritance:r /grant:r "*S-1-5-32-544:F" "*S-1-5-18:F"`. Pásalo con `--access-file`, `-AccessFile` o `AXIS_ACCESS_FILE`. Los valores nunca van en argumentos, logs ni en el PR.

5. **Al consumirse la solicitud, el script borra el archivo.** Con `shred` en Linux; en Windows con `Remove-Item`. Para conservarlo, usa `--keep-phrase-file` o `-KeepPhraseFile`.

Si otro nodo usa los mismos valores, por ejemplo una copia en el `.env` de droidark, el admin tiene que crearle **su propia** solicitud, con otro `enrollment_id` y otro `token_ref`. Cada solicitud se consume una sola vez.

### Códigos de salida

| Código | Significado |
|---|---|
| `0` | Enrolado y verificado. |
| `2` | Error de uso: falta un parámetro, la frase no tiene seis palabras o no hay terminal interactiva. |
| `3` | El broker rechazó la solicitud, no respondió o propuso parámetros Argon2id débiles. |
| `4` | Error local: permisos, instalación o el cliente no conectó. |
| `10` | `BLOCKED`: falta una dependencia externa (broker), o el registro se perdió al quitar las credenciales. |

## Verificación manual

**Linux:**

```bash
sudo warp-cli --accept-tos status                  # Status update: Connected
sudo warp-cli --accept-tos registration show
sudo grep -c auth_client /var/lib/cloudflare-warp/mdm.xml   # 0
```

**Windows:**

```powershell
& 'C:\Program Files\Cloudflare\Cloudflare WARP\warp-cli.exe' --accept-tos status
Select-String -Path C:\ProgramData\Cloudflare\mdm.xml -Pattern auth_client   # sin resultados
```

En el panel, el dispositivo aparece en *Team & Resources → Devices* con el correo `non_identity@<team>.cloudflareaccess.com`.

## Rollback y limpieza

**Linux:**

```bash
sudo network-pilot/enrollment/linux/uninstall.sh            # registro, mdm.xml y /opt/axis-enroll
sudo network-pilot/enrollment/linux/uninstall.sh --purge    # además desinstala cloudflare-warp y quita el repositorio
```

**Windows** (PowerShell como administrador):

```powershell
.\network-pilot\enrollment\windows\uninstall.ps1            # registro, mdm.xml, regla de firewall y C:\ProgramData\AxisEnroll
.\network-pilot\enrollment\windows\uninstall.ps1 -Purge     # además desinstala el cliente
```

Después, en el panel:

1. Borra el dispositivo en *Devices*.
2. **Revoca el service token** del nodo.
3. Marca la solicitud como revocada en el broker.

Si el nodo pudo estar comprometido, revoca el token **antes** de desinstalar.

## Contrato provisional del broker (v1)

El broker no existe todavía. Estas son las llamadas que el cliente espera, para que el broker se construya contra ellas:

- **`POST <broker>/v1/enrollments/<enrollment_id>/challenge`**
  - El cliente envía `{"scheme":"axis-comercia-enrollment/v1"}`.
  - El broker responde `{"challenge_id", "salt" (base64, ≥128 bits), "nonce" (base64), "argon2id": {"time_cost", "memory_kib", "parallelism"}}`.
- **`POST <broker>/v1/enrollments/<enrollment_id>/redeem`**
  - El cliente envía `{"challenge_id", "proof"}`. Ahí `proof = HMAC-SHA256(Argon2id(cadena_canónica, salt), "axis-comercia-enrollment/v1|proof|<enrollment_id>|" ‖ nonce)` en hexadecimal.
  - El broker responde `{"auth_client_id", "auth_client_secret"}` una sola vez y consume la frase.

Reglas del cliente:

- Solo HTTPS con verificación de certificado, sin redirecciones.
- Rechaza Argon2id por debajo de `t=3`, `m=64 MiB`, `p=1`.
- Nunca envía la frase ni su SHA-256.

El broker guarda el material derivado por Argon2id, no la frase.

## Pendiente de comprobar en R1

- **Retirar las credenciales sin perder el registro.** Cloudflare documenta que si `mdm.xml` falta o no se puede leer, se elimina el registro administrado. No documenta qué pasa si solo se quitan `auth_client_id` y `auth_client_secret`. Por eso el script conserva el archivo sin las credenciales y vuelve a verificar el registro. Si se pierde, sale con `BLOCKED (10)` y la decisión vuelve al usuario. La alternativa sería dejar el secreto en el archivo protegido y rotar el token después.
- **Protección contra desinstalación.** Si se activa en el perfil, bloquea los cambios a `mdm.xml`. En ese caso hay que desbloquear antes con `warp-cli uninstall-protection unlock`.
- **Firewall de Linux.** El script no lo configura. La restricción va en la política de Gateway (paso 4) y en el bind de Docker a la Mesh IP.

## Pruebas

```bash
cd network-pilot/enrollment
python -m venv .venv && . .venv/bin/activate
pip install --require-hashes -r client/requirements.txt && pip install pytest==9.0.1
python -m pytest tests
```

Los validadores estáticos comprueban estas reglas:

- no hay secretos ni IPs en los scripts;
- la frase no se pasa por argumentos;
- bash corre con `set -euo pipefail` y sin `set -x`;
- PowerShell corre con StrictMode y la limpieza está en `finally`;
- no hay una URL de broker inventada;
- el reporte no incluye IP;
- la dependencia está fijada con hashes.

## Fuentes

- [Deploy the Cloudflare One Client on headless Linux machines](https://developers.cloudflare.com/cloudflare-one/tutorials/deploy-client-headless-linux/)
- [Managed deployment (mdm.xml)](https://developers.cloudflare.com/cloudflare-one/team-and-resources/devices/cloudflare-one-client/deployment/mdm-deployment/) y [Parameters](https://developers.cloudflare.com/cloudflare-one/team-and-resources/devices/cloudflare-one-client/deployment/mdm-deployment/parameters/)
- [Device enrollment permissions (Service Auth)](https://developers.cloudflare.com/cloudflare-one/team-and-resources/devices/cloudflare-one-client/deployment/device-enrollment/)
- [Get started with Cloudflare Mesh](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-mesh/get-started/) y [Run Cloudflare Mesh on Linux](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-mesh/guides/run-mesh-on-linux/)
