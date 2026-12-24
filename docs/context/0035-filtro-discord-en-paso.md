# 0035 · Filtro anti-spam de los avisos de Discord, en un paso

- **Fecha:** 2026-12-24
- **Autor de la petición:** el usuario, desde la sesión del nodo A de Axis (`nodo-a`)
- **Entrada anterior:** 0034-utf8-avisos-discord.md

## Petición

> si hazlo

Era la respuesta a la propuesta de arreglar el aviso automático: tras fusionar el #24, los avisos por evento de PR no salían.

## Diagnóstico

- Las dos ejecuciones `pull_request_target`, la de la fusión del #24 y la del cierre del #23, terminaron en `startup_failure`: GitHub no llegó a arrancar el job.
- Con el **mismo archivo**, el disparo manual (`workflow_dispatch`) pasó 6 de 6 veces. Por eso se descartan el webhook, el script y la política de Actions, que permite todas las acciones.
- La única diferencia con `axis-ideas-lab`, donde el aviso automático sí funciona, es el `if:` del job con `contains(fromJSON(...), author_association)`.

## Decisión

- El filtro se mueve a un primer paso (`filtro`) que escribe `avisar=true` o `avisar=false`; los demás pasos solo corren si vale `true`.
- El efecto anti-spam es el mismo: avisan los PR de OWNER, MEMBER y COLLABORATOR, y la prueba manual.
- **Verificación:** `pull_request_target` siempre ejecuta el workflow de `main`, así que al abrir este PR todavía corre la versión anterior y se espera `startup_failure`. La prueba es el evento de **fusión**, que ya usa el archivo nuevo, como pasó con la fusión del #9 en `axis-ideas-lab`. Si ese aviso llega al canal, el arreglo queda confirmado; si no, el siguiente sospechoso es `pull_request_target` en un repo público.

## Cambios

- `.github/workflows/discord-pr.yml`: el job ya no tiene `if:`. El paso `filtro` lee `github.event_name` y `author_association` como variables de entorno y escribe `avisar`; el checkout, el evento manual, el envío y el adjunto solo corren si `avisar == 'true'`.
- Antes de esta entrada, el mismo día:
  - se fusionó el PR #24 (0033 y 0034) y se cerró el #23 como duplicado, porque con los dos cada PR se anunciaría dos veces;
  - se reenviaron a mano al canal los PR que no se habían anunciado: #1, #12, #13, #14 y #21 (en `axis-ideas-lab`, sus 8 PR pendientes).

## Pendientes

- [ ] Comprobar que el aviso de la fusión de este PR llega solo al canal, sin `startup_failure`.
- [ ] Reenviar a mano el aviso de la fusión del #24, que no salió por el `startup_failure`.

## Prompt de continuación

> Lee `CLAUDE.md` y `docs/context/` en orden. La 0035 movió el filtro anti-spam de los avisos de Discord del `if` del job a un paso. Comprueba en Actions que la ejecución `pull_request_target` de la fusión de su PR terminó en `success` y que el aviso llegó al canal. Si volvió a dar `startup_failure`, el siguiente sospechoso es `pull_request_target` en un repo público.
