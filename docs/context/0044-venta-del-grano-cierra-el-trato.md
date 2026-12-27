# 0044 · La venta del grano cierra el trato con el productor

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0041-procesador-en-lugar-de-tostador.md (en esta rama; la 0042 está en el PR #13 y la 0043 en el PR #14)

## Petición

> 1. Yo diría que no, si acepta ese pago por su grano, ahi debe de quedar

(Responde a la pregunta de la 0041: si otro compra el grano, ¿el productor recibe algo del excedente de las ventas posteriores?)

## Decisiones

- **No.** Cuando el productor acepta el pago por su grano, esa venta queda cerrada. No participa en lo que ganen después el procesador o la empacadora.
- Su protección está en esa primera venta: el piso de al menos 1.5 veces lo que pagaría el intermediario y su parte del excedente de esa operación.
- Si quiere quedarse con el valor del proceso, puede procesar su café y venderlo él mismo (0041).
- El diseño de la base de datos (0043) no cambia: cada operación reparte solo su propio excedente. `lote.venta_origen_id` sirve para seguir el origen del café, no para pagar.

## Cambios

- `docs/whitepaper.md`: «Quién procesa el café» y lista de decisiones.

## Pendientes

- [x] Pregunta de la 0041 sobre el excedente de las ventas posteriores: resuelta aquí.
- [ ] Decidir si la comisión se cobra completa en cada operación cuando el mismo café pasa por varias.
- [ ] Decidir si se admite café comprado fuera de la red y cómo se comprueba lo que se pagó al productor.

## Prompt de continuación

Lee la 0041 y esta entrada. Cada operación reparte solo su propio excedente; el productor no cobra de las ventas posteriores de su grano. Faltan por decidir la comisión en operaciones encadenadas y el café comprado fuera de la red. Después sigue el issue #10.
