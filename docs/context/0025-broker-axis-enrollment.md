# 0025 · Broker Axis Enrollment sobre PR #16

- **Responsable del broker:** sesión de Oesquivel/Octavio.
- **Segunda sesión:** Droidark, validación cruzada y evidencias.
- **Base:** contrato de enrolamiento definido en PR #16.
- **Observación de responsabilidad:** `sha256:b0dfe9584357fef02d3ac0f5a2c2842f4044b1ca534114c24a4711153e936268`.

## Decisión

Las seis palabras son un bootstrap de un solo uso ante el broker, no una
contraseña de Cloudflare. El broker valida Argon2id + HMAC y entrega de forma
temporal el service token específico del nodo. El canje es atómico, versionado
y trazable mediante SHA-256 del JSON canónico público.

## Responsabilidades

- Oesquivel implementa y mantiene el broker.
- Droidark ejecuta pruebas independientes Linux/Windows, revisa seguridad y
  publica evidencias reproducibles sin secretos.
- Ninguna sesión modifica la rama de otra.

## Bloqueo actual

La integración real requiere crear en Cloudflare un service token por nodo y
la política `Service Auth`. Hasta entonces solo se permite afirmar que las
pruebas locales o simuladas pasaron; no que el nodo quedó `ENROLLED`.
