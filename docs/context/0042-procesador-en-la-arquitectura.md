# 0042 · El procesador y la empacadora en la arquitectura

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0039-arquitectura-confirmada.md (en esta rama); la petición completa, el motivo y la evidencia están en la 0041 (PR #27)

## Petición

> Si, porque no me cuadra ese paso extra de alguien que solo tueste. Te creeria que alguien venda el grano a alguien más que justo se encargue del proceso de producción, donde viene el tueste como un paso. Si vas a hacer ese cambio, explicalo perfectamente en los lugares que se tenga que explicar (archivos md de trazabilidad y todo eso)

> Te creo que pueda haber alguien mas que empaque, eso si tiene sentido, pero esa empacadora, compraria el producto ya listo para empaquetar

## Decisiones

- El rol «Tostador o beneficio» pasa a ser **Procesador**: compra el grano, hace todo el proceso y vende el producto terminado. El tueste es un paso de ese proceso.
- Se agrega el rol **Empacadora**: compra el café ya listo para empacar, lo empaca y lo vende.
- No hay un rol que solo tueste ni un pago aparte por tostar. Los pagos siguen siendo dos tipos: producto y flete.
- Cuando interviene un procesador hay dos operaciones encadenadas, y tres si después interviene una empacadora; cada una con su puja, su pago y su comisión.
- Si el productor procesa su café, la app registra el pergamino usado, la merma y el costo, porque de ahí sale su piso.

## Cambios

- `docs/architecture.md`: diagrama general, roles, casos de uso, catálogo, entidades y pagos.

## Pendientes

- [ ] La comisión se cobra en cada operación. Decidir si se ajusta cuando el mismo café pasa por varias (en grano, procesado y empacado): se acumula y encarece el producto.
- [ ] Siguen los pendientes de la 0039.

## Prompt de continuación

Lee la 0041 y `docs/architecture.md`. El procesador y la empacadora son compradores en una operación y vendedores en la siguiente. No agregues un actor ni un pago solo por tostar sin un caso real. Sigue el issue #10.
