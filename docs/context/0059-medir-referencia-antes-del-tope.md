# 0059 · Medir la referencia del piso antes de poner un tope

- **Fecha:** 2026-12-28
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0058-vendedores-que-inflan-su-piso.md

## Petición

> Si, lo mejor es medir primero

(Responde a: «¿Aceptas medir primero la precisión de la referencia en el piloto, antes de poner un tope?»)

## Decisiones

- **Decidido por Fozz:** no hay tope automático a los pisos hasta medir, en la línea base del piloto, qué tan precisa es la referencia (1.5 veces lo que paga el intermediario local).
- **Propuesta, cómo medirlo:** comparar la referencia con el precio mínimo que cada productor dice que aceptaría, por zona, calidad y fecha. Conviene preguntarlo antes de que participe en una puja, cuando todavía no le sirve inflarlo.
- **Propuesta, qué hacer después:** con un error de 5% o menos, un tope de 5% y evidencia para quien declare más; con un error mayor, solo una alerta para el operador. El 5% sale de datos inventados (0058).

## Cambios

- `docs/whitepaper.md`: la medición entra en el diseño del piloto y en la lista de decisiones.
- `docs/maquina-de-estados.md`: el tope pasa de propuesta a decisión de medir primero.

## Pendientes

- [ ] Definir cuántos productores hay que preguntar por zona, y quién lo hace.
- [ ] Octavio: responder las tres preguntas del PR #39 antes del 2026-12-30.
- [ ] Fozz: decidir la regla de precio (0057) después de esa revisión.

## Prompt de continuación

Lee las entradas 0057 a 0059 y los comentarios de los PR #38, #39 y #40. Está decidido medir la referencia antes de poner un tope; no se vuelve a preguntar. Si Octavio ya respondió en el #39, resume sus respuestas y pide a Fozz la decisión sobre `corte+5%`.
