# 0043 · Procesador, empacadora y origen del lote en la base de datos

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0040-varias-cooperativas-y-comision.md (en esta rama); la petición completa, el motivo y la evidencia están en la 0041 (PR #27)

## Petición

> Si, porque no me cuadra ese paso extra de alguien que solo tueste. Te creeria que alguien venda el grano a alguien más que justo se encargue del proceso de producción, donde viene el tueste como un paso. Si vas a hacer ese cambio, explicalo perfectamente en los lugares que se tenga que explicar (archivos md de trazabilidad y todo eso)

> Te creo que pueda haber alguien mas que empaque, eso si tiene sentido, pero esa empacadora, compraria el producto ya listo para empaquetar

## Decisiones

- Cierra el pendiente de la 0040 sobre cómo pagar la transformación: **no hay pago aparte**. Cada etapa la hace el dueño del café y su costo (t) lo recupera al vender.
- El rol `TOSTADOR` se reemplaza por `PROCESADOR` y se agrega `EMPACADORA`. Ambos compran en una operación y venden en otra.

| Antes (0019 y 0040) | Ahora | Por qué |
| --- | --- | --- |
| `venta.transformador_id` | Se quita | El vendedor es quien procesó |
| `transformacion.transformador_id` | `procesador_id`, dueño del lote de entrada y del de salida | Nadie procesa café ajeno |
| — | `transformacion.pasos` | Una etapa puede ser todo el proceso o solo empacar |
| `lote.productor_id` | `lote.propietario_id` | El vendedor puede ser un procesador o una empacadora, que no son productores |
| — | `lote.venta_origen_id` | Permite seguir el café hasta la finca cuando cambió de dueño |
| — | `lote.costo_proceso_centavos_kg` | Separa el costo de procesar (t) del piso del grano (a) |
| Piso sobre los kilos vendidos | Piso sobre el pergamino usado | El productor no absorbe la merma |

- Las columnas son propuesta de esta entrada; el modelo lo definió Fozz.

## Cambios

- `docs/base-de-datos.md`: roles, `lote`, `transformacion`, `asignacion`, `venta`, `pago`, diagramas, ejemplo de café procesado por la cooperativa, operaciones encadenadas y pendientes.
- `docs/img/base-de-datos-esquemas.png`: regenerada.

## Verificación

- El ejemplo nuevo cuadra al centavo: 14,152.08 + 1,560.82 + 1,745.87 = 17,458.77 MXN.
- Los diagramas Mermaid se generan sin errores.

## Pendientes

- [ ] Decidir si se admite café comprado fuera de la red y cómo se comprueba lo que se pagó al productor.
- [ ] Decidir si la comisión se ajusta cuando el mismo café pasa por varias operaciones.
- [ ] Siguen los demás pendientes de la 0040.

## Prompt de continuación

Lee la 0041, la 0043 y `docs/base-de-datos.md`. No hay un pago ni un rol solo por tostar: cada etapa la hace el dueño del café, y `lote.venta_origen_id` enlaza el lote comprado con la venta de la que salió. Sigue el issue #10. No escribas migraciones sin que el usuario lo pida.
