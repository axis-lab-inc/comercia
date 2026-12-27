# 0040 · Varias cooperativas por operación y comisión sobre lo pagado

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0020-diagrama-base-de-datos.md (en esta rama); la petición completa y las siete decisiones están en la 0038 (PR #27)

## Petición

> Pienso que esta bien

(Confirma las recomendaciones sobre los PR #13 y #14 y ajustarlos.)

## Decisiones

- Confirmados: Flyway, un esquema por módulo y los estados de la operación.
- `asignacion` guarda los totales de una operación y se detalla en dos tablas nuevas: `venta`, una por lote con un solo vendedor, y `asignacion_flete`, una por transportista. Así una operación admite varias cooperativas y varios transportistas. Se mantiene una sola asignación `ACEPTADA` por operación.
- `logistica.pierna_venta` dice qué lotes viajan en cada pierna.
- Hay un pago por vendedor y uno por transportista; la operación se confirma cuando todos están autorizados.
- La comisión se calcula sobre lo que paga el comprador (0038). Se agrega `precio_final_centavos` y el `CHECK` de viabilidad pasa a ser de cuadre exacto.
- Los detalles de columnas, prorrateo y redondeo son propuesta de esta entrada.

## Cambios

- `docs/base-de-datos.md`: tablas anteriores, diagramas, transiciones de pago y recolección, ejemplo recalculado, caso con dos cooperativas y pendientes.
- `docs/img/base-de-datos-esquemas.png`: regenerada desde la fuente Mermaid.
- `docs/README.md`: el enlace pasa al final de la lista para no chocar con el del PR #13.
- No cambia `docs/whitepaper.md`; el cambio de la comisión está en la 0038.

## Verificación

- El ejemplo cuadra al centavo: 10,237.13 + 1,694.84 + 1,325.77 = 13,257.74 MXN.
- Los diagramas Mermaid del documento se generan sin errores.

## Pendientes

- [ ] Definir cómo se paga la transformación cuando el tostador no es el vendedor.
- [ ] Tiempos de expiración, disputa y recuperación — droidark, issue #10.
- [ ] Formato del problema y la solución del motor, con varias ventas por operación — con Octavio.
- [ ] Porcentajes de reparto, tasas de comisión y tasas de retención del piloto.
- [ ] Escribir las migraciones `V001` a `V011` cuando Fozz lo pida.

## Prompt de continuación

Lee `CLAUDE.md`, las entradas de `docs/context/`, `docs/whitepaper.md`, `docs/architecture.md` y `docs/base-de-datos.md`. El diseño admite varias cooperativas y transportistas por operación, y la comisión se calcula sobre lo pagado. Sigue el issue #10. Si cambias tablas, regenera la imagen del diagrama. No escribas migraciones sin que el usuario lo pida.
