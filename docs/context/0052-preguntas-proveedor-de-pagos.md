# 0052 · Preguntas para el proveedor de pagos

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0051-comercia-adelanta-el-flete.md

## Petición

> Buenas preguntas ¿quedaron documentadas?

(No lo estaban: solo aparecían en la conversación. Esta entrada las documenta.)

## Decisiones

- Las 11 preguntas viven en `docs/preguntas-proveedor-pagos.md`, cada una con la parte del diseño que depende de ella y espacio para las respuestas.
- Son decisivas la 1 (reparto entre varios), la 5 (retener hasta la entrega) y la 6 (cuándo llega el dinero al productor).
- Las envía Fozz, en nombre del proyecto. Todavía no se han enviado.

## Cambios

- Nuevo `docs/preguntas-proveedor-pagos.md`.
- `docs/maquina-de-estados.md`: enlace desde los pendientes.
- `docs/README.md`: enlace al documento.

## Pendientes

- [ ] Fozz: enviar las preguntas a Mercado Pago y a Stripe.
- [ ] Registrar las respuestas y ajustar pagos, plazos y máquina de estados con una entrada nueva.

## Prompt de continuación

Lee `docs/preguntas-proveedor-pagos.md` y `docs/maquina-de-estados.md`. Si Fozz ya tiene respuestas, regístralas en la tabla sin datos de los contactos y revisa qué cambia en el diseño, empezando por las preguntas 1, 5 y 6. No escribas código sin que el usuario lo pida.
