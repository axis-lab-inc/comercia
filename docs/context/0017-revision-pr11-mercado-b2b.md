# 0017 · Revisión del PR #11: piso, comisión y B2C en el mercado B2B

- **Fecha:** 2026-12-12
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0016-mercado-b2b-maquina-estados.md

## Petición

> ¿Eres capas de revisar el PR abierto?

> Deja ese comentario y si hay un cambio propuesto, hazlo

## Decisiones

Propuestas sobre la entrada 0016, a confirmar por Octavio y Fozz al fusionar:

- El precio piso del productor en la puja respeta la condición de entrada de «Comisión de ComercIA»: al menos 1.5 veces lo que pagaría el intermediario local. El whitepaper decía 1 vez en «Ganancias dinámicas» y 1.5 veces en «Comisión»; se reconcilian: 1 vez es la garantía absoluta y 1.5 veces la condición para que la ruta opere.
- La comisión es una tasa τ_j sobre el precio de venta, distinta por tipo de comprador, no un monto fijo c. La viabilidad queda como (1-τ_j)·b_j ≥ a_i + t_l + q_k.
- Se agrega el costo de transformación t_l (beneficio o tostador), que vale 0 si el pedido no lo requiere.
- La cotización q_k es la remuneración mínima del transportista.
- El excedente S se reparte entre productor, comprador y transportista con la regla de «Ganancias dinámicas y reparto justo»; la parte de ComercIA ya es la comisión.
- La puja aplica a compradores de volumen. El consumidor final (B2C) no puja: compra a precio publicado con las mismas restricciones.
- El estado `EN_TRÁNSITO` se escribe `EN_TRANSITO`, sin acento, para usar el mismo nombre en código.
- La combinación elemental es una simplificación; la consolidación con varios lotes y compradores por ruta se diseña en el issue #10.

## Cambios

- `docs/whitepaper.md`: se reescribió la formulación de «Mercado B2B y máquina de estados» con lo anterior; se aclaró el precio piso en «Ganancias dinámicas y reparto justo»; los bloques `latex` pasan a `math` para que GitHub los muestre como fórmulas; se agregaron tres puntos a «Decisiones y preguntas abiertas».
- `docs/context-flujo-negocio/README.md`: el paso 4 recupera la condición de 1.5 veces y la comisión porcentual; se precisa que el consumidor final no puja.
- `README.md`: deja de llamar a ComercIA solo «red B2B» y resume la sección del mercado con enlace al whitepaper, en vez de repetirla.
- Se publicó la revisión como comentario en el PR #11.

## Pendientes

- [ ] Confirmar estas propuestas y fusionarlas en la rama del PR #11 — Octavio, Fozz.
- [ ] Definir los porcentajes fijos de reparto del excedente S en el piloto.
- [ ] Diseñar la máquina de estados y el clearing con consolidación — droidark, issue #10.

## Prompt de continuación

Continúa desde la entrada 0017. La formulación del mercado B2B ya usa precio piso de 1.5 veces el intermediario, comisión porcentual τ_j, costo de transformación t_l y consumidor final a precio publicado. Diseña el issue #10: tabla de transiciones, comandos y eventos idempotentes, expiraciones, cancelación, disputa y recuperación, y una ronda reproducible con comprador, productor, transportista y tostador, sin declarar un mecanismo ganador antes de simularlo.
