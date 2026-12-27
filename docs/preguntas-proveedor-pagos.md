# Preguntas para el proveedor de pagos

> Borrador vivo. Última actualización: 2026-12-26 · Autor de la petición: Fozz.
> Estado: **sin enviar**. Seguimiento en el [issue #29](https://github.com/axis-lab-inc/comercia/issues/29). Contexto en [`docs/context/0052-preguntas-proveedor-de-pagos.md`](context/0052-preguntas-proveedor-de-pagos.md).

Son para Mercado Pago y Stripe. Sirven también para PayPal u otro proveedor. Las marcadas con ★ son decisivas: si la respuesta es no, cambia el diseño.

## Preguntas

| # | Pregunta | Qué depende de la respuesta |
| --- | --- | --- |
| 1 ★ | ¿Una plataforma mexicana puede cobrar una sola vez al comprador y repartir el dinero entre varios vendedores y transportistas? | Si se puede, basta un pago por operación. Si no, hace falta uno por vendedor y uno por transportista |
| 2 | Si no se puede, ¿el comprador puede autorizar varios pagos en un mismo checkout sin repetir los datos de su tarjeta? | Que comprar siga siendo un solo paso para el comprador |
| 3 | Si uno de esos pagos falla, ¿se pueden anular los demás sin costo? | La regla de «todos los pagos o ninguno» |
| 4 | ¿Cuántos días puede quedar autorizado un pago antes de cobrarse? | Si es menos que el viaje más 48 horas, hay que cobrar antes y retener la liberación |
| 5 ★ | ¿Pueden cobrar y retener el dinero hasta que confirmemos la entrega? ¿Por cuánto tiempo? | El plazo de 48 horas para reclamar y las disputas, sin que ComercIA guarde dinero |
| 6 ★ | Al liberar el dinero, ¿cuánto tarda en llegar a la cuenta del vendedor? ¿Puede ser el mismo día? | La promesa de pagar al productor el mismo día |
| 7 | ¿Permiten reembolsos parciales? ¿Devuelven también su comisión? | Los ajustes cuando falta café, y cuánto cuesta cancelar |
| 8 | Si el comprador desconoce el cargo ante su banco, ¿quién responde: el vendedor o la plataforma? | El riesgo de ComercIA después de haberle pagado al productor |
| 9 | ¿Qué necesita un productor para recibir pagos? ¿Puede hacerlo sin RFC? | El alta de productores y la ayuda para obtener el RFC |
| 10 | ¿Aceptan transferencias SPEI o DiMo con el mismo reparto? | Los medios de pago del piloto |
| 11 | ¿Cuánto cobran por operación, y ayudan con las retenciones de ISR e IVA? | Los costos por pedido y el módulo fiscal |

## Lo que ya se sabe

De la documentación pública, consultada en diciembre de 2026 para la arquitectura (PR #13); hay que confirmarlo con cada proveedor:

- Mercado Pago documenta para México un reparto [1:1](https://www.mercadopago.com.mx/developers/es/docs/split-payments/split-1-1/overview): un vendedor por pago más la comisión de la plataforma. No se encontró confirmado un reparto entre varios.
- Stripe Connect no ofrece pagos transfronterizos de autoservicio desde plataformas mexicanas. Falta saber si atiende a una plataforma mexicana que paga a vendedores mexicanos.

## Respuestas

Al recibir una respuesta, anota la fecha y si llegó por escrito. No incluyas nombres, correos ni teléfonos de los contactos: el repositorio es público.

| # | Mercado Pago | Stripe |
| --- | --- | --- |
| 1 ★ | | |
| 2 | | |
| 3 | | |
| 4 | | |
| 5 ★ | | |
| 6 ★ | | |
| 7 | | |
| 8 | | |
| 9 | | |
| 10 | | |
| 11 | | |
