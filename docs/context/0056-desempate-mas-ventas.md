# 0056 · Desempate por más ventas confirmado y antigüedad definida

- **Fecha:** 2026-12-28
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0055-simulacion-de-la-puja.md

## Petición

> Si, adelante

(Responde a: «¿Confirmas la regla de "más ventas" y quieres que cree la rama, agregue las pruebas que pidió Octavio y publique el cierre en el PR #32?»)

## Decisiones

- **Decidido por Fozz:** si dos asignaciones empatan exactamente en excedente total, gana la que hace más ventas. Octavio estuvo de acuerdo, como propuesta para el piloto, en el [PR #32](https://github.com/axis-lab-inc/comercia/pull/32).
- **Propuesta:** la antigüedad es la fecha UTC en que cada comprador publicó su operación. En cada opción se ordenan las fechas de los compradores que sí compran, de la más antigua a la más reciente, y se comparan una por una.
- El orden queda así: excedente total, número de ventas, venta menos favorecida, antigüedad e identificador.

## Cambios

- `math-engine/core/python/puja/motor.py`: desempate por antigüedad, con el campo opcional `publicadas`. Sin ese campo, el resultado es el mismo de antes.
- `math-engine/core/python/tests/test_puja.py`: los tres casos que pidió Octavio (4,000 contra 4,000; 4,001 contra 4,000; y la menos favorecida), la antigüedad y la permutación de entradas.
- `math-engine/core/python/README.md` y `docs/maquina-de-estados.md`: la regla decidida y la definición de antigüedad.
- No cambia el concepto del producto; `docs/whitepaper.md` no se modifica.

## Verificación

- 19 pruebas pasan en Python 3.14, incluida la ronda documentada con el mismo SHA-256.
- Al quitar del código, uno por uno, los criterios de más ventas, menos favorecida y antigüedad, fallan las pruebas que los cubren.
- La permutación se probó con 200 rondas de montos redondos, para provocar empates, y 5 órdenes distintos de cada una.
- `python3 -m puja simular` da exactamente la misma salida que antes del cambio, así que los resultados de la 0055 siguen vigentes.

## Pendientes

- [ ] Octavio: revisar la definición de antigüedad y confirmar la fórmula, `resolver` y `repartir`. Su comentario del PR #32 aprueba el desempate, pero no da un resultado explícito sobre esos puntos.
- [ ] Comparar reglas de precio que quiten la ventaja de declarar menos, sobre las mismas rondas, publicando semilla, supuestos y comandos (issue #31).
- [ ] Medir a vendedores que inflan su piso y a transportistas que inflan su cotización.
- [ ] Fozz: enviar las preguntas al proveedor de pagos (issue #29).

## Prompt de continuación

Lee la 0055, esta entrada, el issue #31 y `math-engine/core/python/README.md`. El desempate por más ventas está decidido; no se vuelve a preguntar. Sigue comparar reglas de precio alternativas con las mismas rondas. No uses datos reales ni declares una regla ganadora sin publicar semilla, supuestos y comandos.
