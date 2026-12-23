# 0034 · UTF-8 en los avisos de PR a Discord

- **Fecha:** 2026-12-22
- **Autor de la petición:** Octavio, desde la sesión del nodo A de Axis (`nodo-a`)
- **Entrada anterior:** 0033-avisos-pr-discord.md (mismo PR #24)

## Petición

> en los ocrrige el utf-8 que se vea ben el mensaje dlos cactarres latinos

## Decisiones

- **Causa:** las pruebas de la 0033 se enviaron desde Windows y la respuesta de la API de GitHub se leyó en cp1252. Por eso los acentos llegaron rotos al canal: «NotificaciÃ³n» en vez de «Notificación».
  - En GitHub el texto ya estaba bien, en UTF-8 correcto.
  - En GitHub Actions, que corre en Linux y lee el evento como UTF-8, no habría ocurrido.
- **El script se blinda aunque el fallo fuera del entorno de prueba:**
  - Las dos partes del mensaje a Discord declaran `application/json; charset=utf-8`.
  - El mensaje se serializa sin escapar los acentos (`ensure_ascii=False`) y se codifica en UTF-8. Así el adjunto `pr-<n>.json` también se ve bien en la vista previa de Discord.
  - El evento se lee como `utf-8-sig`, que acepta archivos con o sin BOM, por ejemplo guardados desde Windows.

## Cambios

- `.github/scripts/discord_pr.py`: los tres puntos anteriores.
- `.github/scripts/tests/test_discord_pr.py`: dos tests nuevos, 14 en total. Uno comprueba que «á é í ó ú ñ ü ¿ ¡» llegan intactos al cuerpo multipart, sin mojibake; el otro comprueba que se acepta un evento con BOM.
- Se reenvían al canal las pruebas de #24 y #16, leyendo la API en UTF-8.

## Pendientes

- [ ] Fusionar el PR #24 (usuario).

## Prompt de continuación

> Lee `CLAUDE.md` y `docs/context/` en orden. Las 0033 y 0034 dejaron los avisos de PR en Discord con UTF-8 correcto (`.github/scripts/discord_pr.py`, 14 tests). Comprueba que el PR #24 esté fusionado y que los avisos reales muestran bien los acentos.
