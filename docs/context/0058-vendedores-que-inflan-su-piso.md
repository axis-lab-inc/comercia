# 0058 · Cómo evitar que los vendedores inflen su piso

- **Fecha:** 2026-12-28
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0057-comparacion-reglas-de-precio.md (PR #39, abierto)

## Petición

> Lo mas prodente es esperar a Octavio?

> Si, deja las preguntas a Octavio y avanza con los vendedores

## Decisiones

- **Decidido por Fozz:** la regla de precio de la 0057 espera la revisión de Octavio. Se le dejaron tres preguntas en el [PR #39](https://github.com/axis-lab-inc/comercia/pull/39#issuecomment-8164355270), con plazo al 2026-12-30.
- **Propuesta:** no poner todavía un tope automático al piso. Primero, medir en la línea base del piloto qué tan precisa es la referencia:
  - con un error de **5% o menos**, aplicar un tope de 5% sobre la referencia; quien declare más presenta evidencia;
  - con un error **mayor**, usar la referencia solo como alerta para que un operador revise.

## Remedios comparados

| Remedio | Cómo funciona |
| --- | --- |
| Tope | El piso no puede pasar de una referencia externa más un porcentaje. Quien tiene un piso real mayor queda fuera, salvo que presente evidencia |
| Corte doble | También el vendedor cobra un precio que no depende de lo que declaró: el piso más alto con el que habría vendido |
| Precio de referencia | El vendedor recibe un precio fijado antes de la ronda, y vende si su piso no lo supera |

Todos se probaron con `corte+5%`. El tope de 10% se probó también con la regla actual.

## Resultado

500 rondas inventadas por escenario, semilla 42, con las mismas rondas para todos. Los valores van en el orden sobra / equilibrado / falta café.

| Remedio | Lo que gana un vendedor que infla | Ahorro logrado si todos buscan lo mejor para sí |
| --- | --- | --- |
| Ninguno, regla `actual` | +27% / +61% / +141% | 81% / 78% / 88% |
| Ninguno, `corte+5%` | +73% / +77% / +89% | 94% / 89% / 82% |
| Tope 10%, regla `actual` | +23% / +52% / +109% | 83% / 76% / 86% |
| Tope 0%, referencia con error de ±10% | +75% / +64% / +49% | 69% / 59% / 54% |
| Tope 5%, error de ±10% | +70% / +73% / +68% | 86% / 75% / 72% |
| Tope 10%, error de ±10% | +69% / +69% / +71% | 94% / 89% / 85% |
| **Tope 5%, error de ±5%** | +59% / +56% / +57% | **95% / 93% / 94%** |
| Tope 10%, error de ±20% | +80% / +80% / +85% | 85% / 75% / 67% |
| Corte doble | **0 / 0 / 0** | 98% / 97% / 98%, con dinero de ComercIA |
| Precio de referencia de 10,000 MXN | **0 / 0 / 0** | 80% / 75% / 56% |

- **El tope reduce la ventaja de inflar, pero no la quita.** Lo que importa es la precisión de la referencia, no lo estricto del tope: uno más bajo que el error deja fuera a vendedores honestos y sale peor que no poner nada.
- **Con un error de ±10% no hay una mejora clara del ahorro.** Con las semillas 1, 2 y 3 el tope de 10% queda entre 5 puntos menos y 7 más que sin tope.
- **El corte doble quita la ventaja a los dos lados, pero ComercIA pierde dinero:** entre 145 y 299 MXN por ronda, según el escenario. Además, al transportista le conviene inflar su cotización. Descartado para el piloto.
- **El precio de referencia quita la ventaja, pero se pierden ventas.** Con 9,500 o 10,500 MXN el ahorro va de 40% a 84%. Sería más útil si los pisos reales se parecieran mucho entre sí.

## De dónde saldría la referencia

- **Productor:** 1.5 veces lo que paga el intermediario local, según la línea base (`datos.observacion_linea_base`), por zona, calidad y fecha.
- **Procesador o empacadora:** lo que pagó por ese café en ComercIA ya está registrado, así que solo falta estimar su costo de procesar.

Falta comprobar que esa referencia se parezca al piso real de cada productor. La simulación lo supone.

## Supuestos

- Los de la 0057, y un error al azar, uniforme, entre la referencia y el piso real de cada vendedor.
- Los vendedores conocen el tope y declaran hasta ahí. No se simula la evidencia: quien no cabe queda fuera.

## Cambios

- `math-engine/core/python/puja/reglas.py`: `corte_doble` y `referencia`. `puja/comparacion.py`: el tope y la referencia con error.
- Opciones nuevas: `python3 -m puja comparar --grupo vendedores --error 5`.
- `docs/maquina-de-estados.md`: la propuesta. No cambia ninguna regla vigente; `docs/whitepaper.md` no se modifica.

## Verificación

- Pasan 34 pruebas en Python 3.14. Una comprueba, ronda por ronda, que con el corte doble y el precio de referencia ni compradores ni vendedores ganan al mentir.
- Las pruebas encontraron un error en la primera versión del precio de referencia: el vendedor recibía además parte del margen y ganaba declarando menos. Ya está corregido, y los números son posteriores.
- `simular` y `comparar` dan la misma salida que antes de este cambio.
- Para reproducirlo: `cd math-engine/core/python && python3 -m puja comparar --grupo vendedores --rondas 500 --semilla 42`, y lo mismo con `--error 5` y `--error 20`.

## Pendientes

- [ ] Octavio: responder las tres preguntas del PR #39 antes del 2026-12-30.
- [ ] Fozz: decidir la regla de precio (0057) y si acepta medir la referencia antes de poner un tope.
- [ ] Medir en la línea base el error de la referencia por zona y calidad.
- [ ] Definir qué evidencia puede presentar quien declara un piso mayor.

## Prompt de continuación

Lee la 0057, esta entrada y los PR #38 y #39 con sus comentarios. La regla vigente sigue siendo 35/20/35/10. Si Octavio ya respondió, resume sus respuestas y pide a Fozz la decisión sobre `corte+5%`. No pongas un tope al piso sin conocer el error de la referencia.
