# 0048 · Máquina de estados de la operación

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0036-avisos-discord-evento-pull-request.md (en `main`; de la 0037 a la 0047 están en los PR #21, #27, #13 y #14)

## Petición

> Si, me parecen bien

(Acepta tres propuestas para el issue #10: 24 horas para pagar, reembolso o flete a cargo de quien cancela, y 48 horas para reclamar. También acepta pagar al productor el mismo día si el comprador confirma que llegó bien.)

## Decisiones

- **Sin pago en 24 horas,** la reserva expira y el café se libera.
- **Cancelar después de pagar:** antes de la recolección se devuelve el dinero; si el transportista ya va en camino, quien cancela paga el flete. Después de la recolección solo cabe una disputa.
- **Reclamos:** 48 horas desde la entrega, con fotos. El dinero queda retenido mientras decide un operador.
- **Pago al productor el mismo día** si el comprador confirma; si no responde, a las 48 horas. Precisa la promesa del whitepaper, que no tenía condición.
- Lo demás es **propuesta** y está marcado así en el documento: los otros plazos, quién asume cada caso de disputa, cómo se cobra el flete al vendedor que cancela y el orden de desempate.

## Cambios

- Nuevo `docs/maquina-de-estados.md`: estados, transiciones, plazos, cancelación, disputa, comandos y eventos, recuperación, clearing, ronda de ejemplo e invariantes.
- `docs/whitepaper.md`: condición del pago el mismo día.
- `docs/context-flujo-negocio/README.md`: pasos 7, 8 y 10, enlazados al issue #10.
- `docs/README.md`: enlace al documento.
- La tabla de transiciones de la base de datos se alinea en la entrada 0049 (PR #14).

## Verificación

- La tabla de estados se comprobó con un modelo: 12 estados y 22 transiciones. Todos se alcanzan, todos llegan a un final, de los finales no se sale y ningún comando es ambiguo.
- La ronda de ejemplo se resolvió probando todas las combinaciones, con aritmética exacta, y las cuentas cierran al centavo. El código fue temporal y no está en el repositorio.

## Pendientes

- [ ] Confirmar las propuestas y validar los tiempos con el proveedor de pagos.
- [ ] Simular el clearing antes de elegir el mecanismo definitivo. Por eso el issue #10 sigue abierto.
- [ ] Revisión legal de las reglas para consumidores finales.

## Prompt de continuación

Lee `CLAUDE.md`, las entradas de `docs/context/` y `docs/maquina-de-estados.md`. Están decididos los plazos de 24 y 48 horas, quién paga el flete al cancelar y el pago el mismo día con confirmación. Faltan confirmar las propuestas, validar con el proveedor de pagos y simular el clearing. No escribas código sin que el usuario lo pida.
