# 0051 · ComercIA adelanta el flete si el vendedor cancela y no paga

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0050-reglas-de-cancelacion-faltantes-y-empate.md

## Petición

> Creo que seria la segunda- No me gusta pagar con dinero nuestro, pero prefiero eso a quedar mal con las partes

(Responde a la pregunta de la 0050: si el vendedor cancela con el transporte en camino y no paga el flete, ¿el transportista espera o ComercIA le paga y luego cobra?)

## Decisiones

- **ComercIA le paga al transportista** con dinero propio y después se lo cobra al vendedor, que no puede publicar más lotes hasta cubrirlo.
- Motivo: el transportista hizo el viaje y la falla no fue suya. Fozz prefiere asumir ese costo a quedar mal con las partes.
- Es una excepción: solo aplica a este caso y hasta un tope por operación. No se extiende a disputas ni a otras cancelaciones.
- No cambia el principio de no guardar dinero de terceros: se paga con dinero de ComercIA, nunca con el de otra operación.
- La base de datos no cambia: es un pago `FLETE` cuyo pagador es ComercIA, más el cobro al vendedor.

## Cambios

- `docs/maquina-de-estados.md`: resumen y cancelación.

## Pendientes

- [ ] Fijar el tope por operación, con los costos reales de flete del piloto.
- [ ] Revisar con el contador cómo se registran el pago al transportista y el cobro al vendedor.
- [ ] Validar con el proveedor de pagos los cobros múltiples, la retención y los reembolsos.

## Prompt de continuación

Lee la 0048, la 0050, esta entrada y `docs/maquina-de-estados.md`. ComercIA adelanta el flete solo si el vendedor cancela con el transporte en camino. Sigue validar con el proveedor de pagos y simular el clearing. No escribas código sin que el usuario lo pida.
