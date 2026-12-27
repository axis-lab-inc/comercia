# 0039 · Arquitectura confirmada

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0018-arquitectura-aplicacion.md (en esta rama); la petición completa y las siete decisiones están en la 0038 (PR #27)

## Petición

> Pienso que esta bien

(Confirma las recomendaciones sobre los PR #13 y #14 y ajustarlos.)

## Decisiones

- Dejan de ser propuesta: monolito modular, rastreo sin Kafka en el piloto, división del pago y canales. Flyway reemplaza a Alembic.
- **El pago va después de la asignación.** La 0018 cobraba antes de que el motor resolviera; ahora se reserva, se cobra y se confirma. El consumidor final paga al comprar a precio publicado.
- Los estados en minúsculas de la orden se reemplazan por los de la operación (0016 y 0017).
- **Una venta tiene un vendedor; una operación puede tener varias ventas.** Precisa el «una orden = un vendedor» de la 0018. Hay un pago por vendedor y uno por transportista, y se confirman todos o ninguno.
- En una puja, el flete cobrado es el asignado. El flete estimado queda solo para precio publicado.
- La base del motor sigue como propuesta: la decide el motor.

## Cambios

- `docs/architecture.md`: tabla de decisiones, módulo de pedidos, flujo y estados, modelo de datos, pagos, stack y pendientes.
- No cambia `docs/whitepaper.md`; el cambio de la comisión está en la 0038.

## Pendientes

- [ ] Validar con el proveedor de pagos varios cargos en un solo checkout y su cancelación conjunta.
- [ ] Elegir proveedor de autenticación, cola de tareas y PAC.
- [ ] Tiempos de expiración, disputa y recuperación — droidark, issue #10.
- [ ] Unir la frontera aplicación–motor con el contrato de corridas (Fozz y Octavio).

## Prompt de continuación

Lee `CLAUDE.md`, las entradas de `docs/context/`, `docs/whitepaper.md` y `docs/architecture.md`. La arquitectura está confirmada: monolito modular en FastAPI, React como PWA, PostgreSQL con PostGIS y Flyway. Sigue el issue #10. No escribas código sin que el usuario lo pida.
