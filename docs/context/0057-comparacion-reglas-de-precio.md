# 0057 · Comparación de reglas de precio para la puja

- **Fecha:** 2026-12-28
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0056-desempate-mas-ventas.md (PR #38, abierto)

## Petición

> Avanza en esto: comparar reglas de precio que quiten la ventaja de declarar menos (issue #31).

## Reglas comparadas

| Regla | Quién gana | Cuánto paga el comprador |
| --- | --- | --- |
| `actual` | El mayor excedente total | Su máximo menos 35% del excedente |
| `corte` | El mayor excedente total | El máximo más bajo con el que habría ganado. Depende de los demás, no de lo que él declaró |
| `orden` | Quien publicó primero; toma la combinación más barata que quede | Piso + flete + un margen fijo |

- `+5%` y `+10%` son un margen mínimo sobre piso + flete, fijado antes de la ronda. Si el comprador no lo cubre, no hay venta.
- En `corte` y `orden`, lo que el comprador paga sobre piso + flete se divide entre vendedor, transportista y ComercIA en proporción 20/35/10.
- Todas respetan el piso del productor, la cotización del transportista y el máximo del comprador.

## Resultado

1000 rondas inventadas por escenario, semilla 42. Las rondas son las mismas para todas las reglas y las mismas de la 0055.

**1. ¿Cuánto gana un solo actor si miente y los demás son honestos?**

| | Comprador que baja su máximo | Vendedor que sube su piso |
| --- | --- | --- |
| | sobra / equilibrado / falta café | sobra / equilibrado / falta café |
| `actual` | +69% / +48% / +18% | +31% / +61% / +134% |
| `corte` | **0 / 0 / 0** | +307% / +183% / +157% |
| **`corte+5%`** | **0 / 0 / 0** | +74% / +75% / +87% |
| `corte+10%` | **0 / 0 / 0** | +27% / +35% / +43% |
| `orden+5%` | **0 / 0 / 0** | +153% / +311% / +506% |
| `orden+10%` | **0 / 0 / 0** | +46% / +111% / +164% |

Al transportista casi nunca le conviene inflar su cotización; la mayor ganancia fue de 30%, con `orden+5%`.

**2. Los compradores buscan lo mejor para sí; vendedores y transportistas son honestos.** Con la regla actual, los compradores terminan rebajando entre 8% y 12%. Montos en MXN promedio por ronda, sobre el mínimo de cada actor:

| Escenario | Regla | Ventas | Ahorro logrado | Compradores | Vendedores | Transportistas | ComercIA |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sobra café | `actual` | 1.26 | 91% | 2,699 | 380 | 665 | 190 |
| | **`corte+5%`** | 1.60 | 99% | 2,977 | 402 | 703 | 201 |
| Equilibrado | `actual` | 1.56 | 93% | 3,049 | 517 | 905 | 259 |
| | **`corte+5%`** | 1.88 | 99% | 2,816 | 677 | 1,185 | 339 |
| Falta café | `actual` | 1.62 | 97% | 2,827 | 579 | 1,013 | 289 |
| | **`corte+5%`** | 1.75 | 99% | 1,973 | 873 | 1,527 | 436 |

**3. Todos buscan lo mejor para sí, también los vendedores.** Parte del ahorro posible que se logra:

| Escenario | `actual` | `corte` | `corte+5%` | `corte+10%` | `orden+5%` | `orden+10%` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sobra café | 84% | 97% | 95% | 90% | 92% | 90% |
| Equilibrado | 80% | 92% | 91% | 86% | 81% | 80% |
| Falta café | 87% | 93% | 82% | 78% | 70% | 72% |

## Decisiones

Todavía ninguna. **Se recomienda `corte+5%`**; decide Fozz, con revisión de Octavio.

- Quita por completo la ventaja de declarar menos.
- `corte` sin margen logra más ahorro, pero con pocos compradores casi todo queda en manos de ellos: ComercIA recibe 85 MXN por ronda cuando sobra café, y premia más a los vendedores que inflan.
- `corte+10%` frena mejor a los vendedores, a cambio de menos ventas.
- `orden` es la más fácil de explicar, pero elige peor cuando falta café y convierte la puja en una carrera por publicar primero.

## Lo que cuesta

- **Cambia la 0054.** El comprador ya no recibe 35% del ahorro: su parte depende de la competencia. Los otros tres conservan entre sí la proporción 20/35/10.
- **Si todos los compradores fueran honestos, la regla actual pagaría más a los demás.** Los vendedores recibirían 1,018 MXN en vez de 677 en el escenario equilibrado. La ventaja de `corte+5%` aparece porque a los compradores no les conviene serlo. En la ronda de ejemplo, C1 pasa de pagar 12,845 a 11,235 MXN.
- **No resuelve que los vendedores inflen su piso.** Frente a la regla actual, los tienta más cuando sobra café y con mercado equilibrado, y menos cuando falta.
- **Cuando falta café y todos mienten, no hay una mejora clara:** 82% contra 87% con la semilla 42, y entre 2 puntos menos y 1 más con las otras tres.
- El 5% sale de datos inventados: hay que ajustarlo con precios reales.

Es un límite conocido (teorema de Myerson y Satterthwaite): en general, ninguna regla logra a la vez que nadie mienta, que se hagan todas las ventas convenientes, que nadie pierda por participar y que ComercIA no ponga dinero.

## Supuestos

- Montos al azar, uniformes, por 100 kg: máximo de 10,500 a 15,000 MXN, piso de 8,500 a 11,500 y flete de 1,000 a 2,000.
- Mentir es mover el monto un porcentaje fijo, de 0% a 30% en pasos de 2, igual en todas las rondas.
- El punto estable es aquel en que a nadie le conviene cambiar por más de 1%. Si oscila, se usa el promedio del ciclo y la salida lo marca con `~`.
- No se simulan acuerdos entre actores ni cuentas falsas.

## Cambios

- Nuevos `math-engine/core/python/puja/reglas.py` y `puja/comparacion.py`, y el comando `python3 -m puja comparar`.
- `puja/motor.py`: `elegir` se separa de `resolver`, sin cambiar resultados. **La regla vigente sigue siendo la actual.**
- `docs/maquina-de-estados.md`: la recomendación, marcada como pendiente de decisión.
- `docs/whitepaper.md` no se modifica: cambia solo si se acepta la regla.

## Verificación

- Pasan 28 pruebas en Python 3.14. Una comprueba, al centavo y ronda por ronda, que con las reglas nuevas a ningún comprador le conviene declarar menos ni más.
- `python3 -m puja simular` da la misma salida que en la 0055.
- Se repitió con las semillas 1, 2 y 3, a 400 rondas. Se mantienen la ventaja nula del comprador, el orden entre `actual` y `corte+5%` en la tabla 2 y la mejora de la tabla 3 cuando sobra café o está equilibrado.
- Para reproducirlo: `cd math-engine/core/python && python3 -m puja comparar --rondas 1000 --semilla 42`.

## Pendientes

- [ ] Fozz: decidir si se adopta `corte+5%`, sabiendo que sustituye el 35% del comprador.
- [ ] Octavio: revisar las reglas y el método.
- [ ] Buscar cómo evitar que el vendedor infle su piso; por ejemplo, pedir evidencia si declara más de 1.5 veces lo que paga el intermediario.
- [ ] Si se adopta: actualizar whitepaper, base de datos, arquitectura y flujo de negocio con una entrada nueva.

## Prompt de continuación

Lee la 0054, la 0055, esta entrada y el issue #31. La regla vigente es 35/20/35/10; `corte+5%` es solo una recomendación hasta que Fozz decida. No la apliques a los demás documentos sin esa decisión. Sigue estudiar cómo evitar que los vendedores inflen su piso.
