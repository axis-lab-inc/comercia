# 0033 · Avisos de PR en el canal de Discord de ComercIA

- **Fecha:** 2026-12-22
- **Autor de la petición:** Octavio, desde la sesión del nodo A de Axis (`nodo-a`)
- **Entrada anterior:** 0024-enrolamiento-vpn-nodos.md (en `main`; las 0025–0032 están en PR abiertos)

## Petición

> ahora el de comercia [URL del webhook omitida: es un secreto] comercia igual de la misma forma

«De la misma forma» se refiere al aviso de PR a Discord que se acababa de hacer para `axis-lab-inc/axis-ideas-lab` (PR #9 de ese repositorio).

## Decisiones

- **Un canal por repositorio.** ComercIA publica en su propio canal de Discord con su propio webhook, el «comercia».
- **La URL del webhook es un secreto.** Solo está en el secreto de Actions `DISCORD_WEBHOOK_URL` de este repositorio, ya configurado. Nunca va en el repositorio, en los PR ni en los logs.
- **Contenido del aviso:** al abrir, reabrir, marcar listo o cerrar un PR se publica:
  - el título con enlace;
  - el resumen: la línea `Administrative summary:` si existe y, si no, el cuerpo del PR;
  - el autor con su avatar, las ramas, los cambios y las etiquetas;
  - la imagen: la primera del cuerpo o la variable `DISCORD_PR_IMAGE_URL`;
  - el resumen completo adjunto como `pr-<n>.json`, con esquema `axis-lab-inc/pr-summary/1`.
- **Fusión en `main`:** el aviso es distinto. Lleva la bandera «🚀 FUSIONADO EN MAIN» en el mensaje y en el título, color dorado, quién lo fusionó y el enlace al commit de fusión. Una fusión en otra rama sale en morado y sin la bandera.
- **Repositorio público:**
  - Solo avisan los PR de `OWNER`, `MEMBER` o `COLLABORATOR`, y la prueba manual, para que nadie de fuera llene el canal.
  - `pull_request_target` corre con el código de `main` y **nunca** hace checkout del código del PR.
  - `allowed_mentions` va vacío: el texto de un PR no puede mencionar a `@everyone`.
- **Ubicación:** el script vive en `.github/scripts/` para no mezclarse con el código del proyecto. Es el mismo script que en `axis-ideas-lab`, solo con biblioteca estándar.

## Cambios

- `.github/workflows/discord-pr.yml`: workflow del aviso, con nombre de bot «ComercIA» y prueba manual *Run workflow* con número de PR.
- `.github/scripts/discord_pr.py`: arma el embed y el JSON y envía en multipart con `?wait=true`.
- `.github/scripts/tests/test_discord_pr.py`: 12 tests (`python -m unittest discover -s .github/scripts/tests`).

## Pendientes

- [ ] Fusionar este PR (usuario). `pull_request_target` solo se activa cuando el workflow ya está en `main`. Después, probar con *Actions → Discord PR notification → Run workflow*.
- [ ] Opcional: variable de repositorio `DISCORD_PR_IMAGE_URL` con una imagen pública por defecto, por ejemplo el logo.

## Prompt de continuación

> Lee `CLAUDE.md` y las entradas de `docs/context/` en orden. La 0033 dejó avisos de PR en el canal de Discord de ComercIA (`.github/workflows/discord-pr.yml` y `.github/scripts/discord_pr.py`; el secreto `DISCORD_WEBHOOK_URL` ya existe). Comprueba que el PR de la 0033 esté fusionado y que el primer aviso real llegó al canal. Si se pide cambiar el formato, edita el script, actualiza sus tests y deja una entrada nueva.
