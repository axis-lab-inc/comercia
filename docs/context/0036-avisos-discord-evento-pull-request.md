# 0036 · Avisos de Discord con el evento `pull_request`

- **Fecha:** 2026-12-24
- **Autor de la petición:** el usuario, desde la sesión del nodo A de Axis (`nodo-a`)
- **Entrada anterior:** 0035-filtro-discord-en-paso.md

## Petición

> si hazlo

(Misma petición que la 0035: arreglar el aviso automático de PR a Discord.)

## Decisiones

- **Corrige el diagnóstico de la 0035.** El `if:` del job no era la causa: la fusión del PR #25, que ya traía el filtro en un paso, volvió a dar `startup_failure`. La página pública de la ejecución da el motivo real:
  > GitHub restricts `pull_request_target` on public repositories by default. To allow the event trigger, configure an Actions policy.
- Por eso falla en `comercia`, que es público, y funciona en `axis-ideas-lab`, que es privado. El disparo manual no se ve afectado.
- **Se cambia a `pull_request`,** la primera opción que recomienda GitHub (docs: *Securely using pull_request_target*):
  - los PR de ramas del mismo repo, de miembros y colaboradores, reciben el secreto `DISCORD_WEBHOOK_URL`;
  - los PR desde forks no reciben secretos, así que no pueden usar el webhook aunque modifiquen el workflow, y el filtro de la 0035 ya los descarta.
- **Alternativa descartada por ahora:** crear una política de Actions (Settings → Actions → Policies) que permita `pull_request_target`. Abriría ese evento en un repo público, con secretos al alcance de PRs de forks, para nada que `pull_request` no resuelva.
- El filtro en un paso de la 0035 se queda: es inocuo y deja una nota visible cuando no se avisa.

## Cambios

- `.github/workflows/discord-pr.yml`: `pull_request_target` pasa a `pull_request` (mismos tipos: opened, reopened, ready_for_review, closed), y se actualizan los comentarios.

## Pendientes

- [ ] Verificación: con `pull_request` corre el workflow de la rama de merge del PR, así que **abrir este PR** ya debe publicar su aviso; fusionarlo, el de cierre.
- [ ] Reenviar a mano los avisos que se perdieron por el bloqueo: la fusión del #24 y la apertura y la fusión del #25.

## Prompt de continuación

> Lee `CLAUDE.md` y `docs/context/` en orden. La 0036 dejó los avisos de PR a Discord con el evento `pull_request`, porque GitHub bloquea `pull_request_target` en repos públicos. Comprueba en Actions que los avisos de los PR nuevos terminan en `success`. Si algún día se necesitara `pull_request_target`, hace falta una política de Actions; no se configuró.
