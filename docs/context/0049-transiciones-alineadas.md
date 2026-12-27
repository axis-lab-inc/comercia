# 0049 · Transiciones de la base de datos alineadas con la máquina de estados

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0047-comision-encadenada-en-la-base.md (en esta rama); la petición y las decisiones están en la 0048

## Petición

> Si, me parecen bien

(Acepta los plazos de 24 y 48 horas, las reglas de cancelación y el pago al productor el mismo día si el comprador confirma.)

## Decisiones

- `docs/maquina-de-estados.md` (0048) es la fuente de la tabla de transiciones. Si este documento difiere, manda aquel.
- Una operación pagada y sin recolectar se **cancela**; ya no pasa a disputa. La disputa queda para problemas en el camino o al entregar.
- `liquidar` se separa en `aceptar_entrega` y `vencer_plazo_reclamo`, para saber si el comprador confirmó o no respondió.
- `operacion.expira_en` pasa a ser `vence_en`, porque cada estado tiene su plazo, y se guarda la versión de la regla `PLAZOS`.
- La pierna tiene un estado `EN_CAMINO`, que define quién paga el flete si se cancela. El pago tiene `REEMBOLSADO_PARCIAL`, para los ajustes.

## Cambios

- `docs/base-de-datos.md`: máquina de estados, transiciones, `operacion`, `pierna`, `pago`, `regla_version` y pendientes.
- La imagen del diagrama no cambia: solo muestra las columnas principales.

## Pendientes

- [ ] Definir la tabla de reclamos (motivo, fotos, responsable y montos) cuando se confirmen las propuestas de la 0048.
- [ ] Siguen los demás pendientes de la 0040.

## Prompt de continuación

Lee la 0048, `docs/maquina-de-estados.md` y `docs/base-de-datos.md`. Si cambias una transición, cámbiala en los dos documentos. No escribas migraciones sin que el usuario lo pida.
