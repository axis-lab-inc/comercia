# 0055 · Mock y primera simulación de la puja

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0054-reparto-35-20-35-10.md

## Petición

> Con el codigo que tenemos ya se puede hacer una prueba o mock de la puja?

> Si, hazlo por favor y como paso adicional dime como estas ejecutando el script el local

(La segunda acepta crear el issue de la simulación y programar el script en `math-engine/core/python/`.)

## Decisiones

- Issue [#31](https://github.com/axis-lab-inc/comercia/issues/31), `[MATH_ENGINE-V.001-002]`, de tipo spike.
- Python sin dependencias, para ejecutarlo sin instalar nada. El depurador no se toca.
- **Propuesta:** si dos asignaciones empatan en excedente total, se prefiere la que hace más ventas, antes de mirar a la menos favorecida. Sin eso, una sola venta grande podía ganarle a dos que suman lo mismo.

## Resultado

Reparto 35/20/35/10, 1000 rondas inventadas por escenario, semilla 42. Un comprador (C1) declara menos de lo que pagaría y los demás son honestos:

| Escenario | Rebaja que más le conviene | C1 gana | Lo que los vendedores reciben sobre su piso |
| --- | ---: | ---: | ---: |
| Sobra café (2 compradores, 4 vendedores) | 10% | +65% | −23% |
| Equilibrado (3 y 3) | 10% | +48% | −15% |
| Falta café (4 y 2) | 5% | +20% | −6% |

Si **todos** los compradores rebajan 10%, se cierran entre 20% y 27% menos ventas, y lo que los vendedores reciben sobre su piso baja cerca de la mitad.

- **La regla actual premia declarar menos.** El piso del productor se respeta siempre; lo que se pierde son ventas y excedente.
- Con 30/40/20/10 el problema es mayor: en el escenario equilibrado, C1 gana 64%.
- Los signos se repiten con las semillas 1, 2 y 3. Los porcentajes exactos dependen de los datos inventados.

## Corrección a la entrada 0054

La 0054 decía que, al recibir 35% del excedente, el comprador podía tener **más** motivo para declarar menos. Es al revés: por cada peso que rebaja ahorra 0.65 con 35%, y 0.70 con 30%. El 35/20/35/10 reduce el problema, pero no lo quita.

## Cambios

- Nuevo `math-engine/core/python/puja/` con pruebas, ronda de ejemplo e instrucciones en su README.
- `docs/maquina-de-estados.md`: criterio de más ventas y resultado de la simulación.
- `docs/context-flujo-negocio/README.md`: enlace en el paso 4.
- `CLAUDE.md` y los README de `math-engine/`: ya no dicen que no hay código.

## Verificación

- 11 pruebas pasan en Python 3.14 y 3.12. Incluyen la ronda documentada, con su SHA-256, y 300 rondas al azar contrastadas con un segundo cálculo.

## Pendientes

- [ ] Fozz: confirmar el criterio de más ventas.
- [ ] Octavio: revisar el método y la fórmula.
- [ ] Comparar una regla que quite la ventaja de declarar menos, por ejemplo que el precio no dependa del máximo que declaró el propio comprador.
- [ ] Medir a vendedores que inflan su piso y a transportistas que inflan su cotización.

## Prompt de continuación

Lee esta entrada, el issue #31 y `math-engine/core/python/README.md`. El mock funciona y muestra que declarar menos conviene al comprador. Sigue comparar reglas de precio alternativas con el mismo script. No lo uses con datos reales.
