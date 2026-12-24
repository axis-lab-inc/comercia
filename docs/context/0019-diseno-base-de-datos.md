# 0019 · Diseño de la base de datos de la aplicación

- **Fecha:** 2026-12-12
- **Autor de la petición:** Fozz
- **Entrada anterior:** 0018-arquitectura-aplicacion.md (PR #13, abierto). En `main` la última es la 0015; las 0011, 0016 y 0017 están en los PR abiertos #5, #11 y #12.

## Petición

> Quiero que pasemos al diseño de la base de datos. Es un paso muy importante, donde ya debemos de ser capaces de ver el flujo inical. Otra pregunta ¿en python se puede usar flyway para versionar los cambios en la base de datos?

## Decisiones

Propuestas, a confirmar por Fozz:

- Una base PostgreSQL 18 con PostGIS para la aplicación, separada de la del motor (decisión de la 0018). Dentro, un esquema de Postgres por módulo del monolito: `identidad`, `privado`, `catalogo`, `mercado`, `logistica`, `reglas`, `pagos`, `fiscal`, `motor`, `auditoria`, `eventos` y `datos`.
- La entidad central es la **operación** (`mercado.operacion`), que recorre la máquina de estados de las entradas 0016 y 0017 (`BORRADOR → … → LIQUIDADA`). Tiene dos modalidades: `PUJA` (comprador de volumen) y `PRECIO_PUBLICADO` (consumidor final, que pasa de `BORRADOR` a `RESERVADA` sin puja).
- La puja se modela con `ronda`, `oferta` (sellada, del productor), `cotizacion_flete` (del transportista) y `asignacion`, que guarda la cuenta completa de la combinación (b, a, t, q, τ, comisión, excedente y su reparto) y las versiones de regla usadas.
- Las transiciones válidas viven en la tabla `auditoria.transicion`; cada cambio de estado inserta un `auditoria.evento` inmutable con llave foránea a ese catálogo y clave idempotente. La base misma rechaza una transición inválida o repetida.
- Los estados en minúsculas de la orden de la 0018 se reemplazan por los de la operación; `asignada` y `recolectada` pasan a ser estados de la pierna del envío.
- Convenciones: UUID v7, dinero en centavos (`bigint`), cantidades en gramos, tasas en puntos base, fechas `timestamptz` en UTC, datos personales en el esquema `privado`.
- Migraciones con **Flyway** (SQL versionado, CLI o Docker) en lugar de Alembic, que proponía la 0018. Respuesta a la pregunta: Flyway sí funciona con una aplicación en Python porque corre aparte y solo aplica SQL; la edición Community es gratuita, pero no incluye `undo`, así que las correcciones van en una migración nueva (igual que este registro).
- El documento incluye el flujo inicial de punta a punta con números ilustrativos: qué filas se escriben en cada paso y cuánto paga y recibe cada actor.

## Cambios

- Nuevo `docs/base-de-datos.md`: convenciones, esquemas, diagrama entidad-relación, tablas con columnas, máquina de estados de la operación, flujo inicial de punta a punta, índices, seguridad y versionado con Flyway.
- `docs/README.md`: enlace al documento de base de datos.
- No cambia el concepto del producto; `docs/whitepaper.md` no se modifica. `docs/architecture.md` (PR #13) no se toca aquí: cuando se fusionen ambos, la línea de migraciones (Alembic) y los estados de la orden se actualizan con una entrada nueva si Fozz confirma.

## Pendientes

- [ ] Fozz: confirmar Flyway, esquemas por módulo y la máquina de estados de la operación.
- [ ] Escribir las migraciones `V001` a `V011` cuando Fozz lo pida.
- [ ] Tiempos de expiración de rondas, reservas y pagos — issue #10.
- [ ] Formato del problema y la solución del motor — con Octavio, al fusionar la frontera con el contrato de corridas.
- [ ] Tablas de rutas cuando se conceptualice el paso 6 del flujo.
- [ ] Porcentajes de reparto, tasas de comisión y tasas de retención del piloto.

## Prompt de continuación

Estás retomando ComercIA. Lee `CLAUDE.md`, las entradas de `docs/context/`, `docs/whitepaper.md`, `docs/architecture.md` (si ya está en `main`) y `docs/base-de-datos.md`. La base de la aplicación es PostgreSQL con PostGIS, un esquema por módulo, con la operación como entidad central y eventos inmutables validados contra un catálogo de transiciones. Las migraciones serán SQL versionado con Flyway. Confirma con Fozz las propuestas pendientes y, solo si lo pide, escribe las migraciones `V001` a `V011` en la carpeta `db/` de la API, con una prueba que las aplique sobre PostGIS en CI.
