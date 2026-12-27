# 0050 · Reglas de cancelación del vendedor, faltantes y empates

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0048-maquina-de-estados.md (en esta rama; la 0049 está en el PR #14)

## Petición

> Me parecen coherentes las reglas

(Confirma tres reglas que la 0048 dejó como propuesta.)

## Decisiones

- **Si el vendedor cancela con el transporte en camino,** se le genera un cobro por el flete y no puede publicar más lotes hasta pagarlo. ComercIA no guarda dinero, así que no hay un saldo de dónde descontarlo.
- **Si falta café,** responde el transportista si salió completo, y el vendedor si ya faltaba al recolectar. El peso en la recolección es obligatorio.
- **Si dos combinaciones empatan en excedente total,** gana la que deja mejor a la menos favorecida.
- Sigue como propuesta lo demás: los otros plazos, el daño en el camino, la calidad distinta a la publicada y los últimos criterios de desempate.

## Cambios

- `docs/maquina-de-estados.md`: resumen, cancelación, disputa y desempate.

## Pendientes

- [ ] Decidir quién adelanta el flete al transportista mientras el vendedor que canceló no lo paga. ComercIA no puede cubrirlo con dinero de terceros.
- [ ] Validar con el proveedor de pagos la duración de un pago autorizado, los cobros múltiples y el reembolso parcial.
- [ ] Simular el clearing y el riesgo de que el comprador declare un máximo menor al real (con Octavio).

## Prompt de continuación

Lee la 0048, esta entrada y `docs/maquina-de-estados.md`. Lo marcado como decidido no se vuelve a preguntar. El siguiente paso es validar con el proveedor de pagos y simular el clearing. No escribas código sin que el usuario lo pida.
