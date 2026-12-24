# 0020 · Diagrama de la base de datos por esquema

- **Fecha:** 2026-12-12
- **Autor de la petición:** Fozz
- **Entrada anterior:** 0019-diseno-base-de-datos.md

## Petición

> Podrias mostrarme un diagrama de como se ve la base de datos?

> Si, agregalo, es muy importante

(Respuesta a la propuesta de agregar el diagrama agrupado por esquema al PR #14.)

## Decisiones

- Además del diagrama entidad-relación de la 0019, el documento de base de datos tiene una vista con las tablas principales agrupadas por esquema de Postgres, con sus columnas clave y llaves foráneas.
- `operacion` y `asignacion` se resaltan como el centro del flujo inicial.
- El diagrama se guarda como Mermaid (fuente) y como imagen PNG generada a partir de esa fuente, para verlo sin depender del visor de Mermaid.

## Cambios

- `docs/base-de-datos.md`: nueva sección «Diagrama por esquema» con la imagen y su fuente en Mermaid; el encabezado enlaza esta entrada.
- Nuevo `docs/img/base-de-datos-esquemas.png`.
- No cambia el diseño de tablas de la 0019 ni el concepto del producto; `docs/whitepaper.md` no se modifica.

## Pendientes

- [ ] Regenerar la imagen cada vez que cambie la fuente Mermaid.
- [ ] Siguen los pendientes de la 0019 (confirmar Flyway, esquemas y estados; escribir las migraciones cuando Fozz lo pida).

## Prompt de continuación

Continúa desde la 0019 y esta entrada. El diseño de la base está en `docs/base-de-datos.md`, con un diagrama por esquema (Mermaid y `docs/img/base-de-datos-esquemas.png`). Si cambias tablas, actualiza la fuente Mermaid y regenera la imagen. Confirma con Fozz las propuestas de la 0019 antes de escribir migraciones.
