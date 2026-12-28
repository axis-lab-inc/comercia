# Implementación en Python

Por ahora contiene un **mock de la puja** (`puja/`, issue [#31](https://github.com/axis-lab-inc/comercia/issues/31)). Sirve para probar las reglas con rondas pequeñas y datos inventados. No es el motor definitivo: no calcula rutas ni pagos, y prueba todas las combinaciones, así que admite hasta 5 actores por lado.

## Cómo ejecutarlo

Solo necesita Python 3.11 o superior; no hay nada que instalar. Desde la raíz del repositorio:

```bash
cd math-engine/core/python

# Resolver la ronda de ejemplo (la de docs/maquina-de-estados.md)
python3 -m puja resolver puja/ejemplos/ronda.json

# Medir qué pasa si un comprador declara menos de lo que pagaría
python3 -m puja simular

# Comparar reglas de precio (cerca de 40 segundos; usa varios procesadores)
python3 -m puja comparar

# Otras opciones
python3 -m puja comparar --rondas 300 --semilla 7
python3 -m puja comparar --grupo vendedores --rondas 500            # remedios contra pisos inflados
python3 -m puja comparar --grupo vendedores --rondas 500 --error 5  # con una referencia más precisa
python3 -m puja resolver puja/ejemplos/ronda.json --json
python3 -m puja simular --reparto 30/40/20/10 --rondas 2000 --semilla 7

# Pruebas
python3 -m unittest
```

En Windows, usa `python` en lugar de `python3`.

Para probar tu propia ronda, copia `puja/ejemplos/ronda.json` y cambia los montos. Van **en centavos** (1400000 = 14,000 MXN), y los porcentajes, en puntos base (3500 = 35%).

## Archivos

| Archivo | Qué hace |
| --- | --- |
| `puja/motor.py` | Valida la ronda, elige la asignación ganadora y reparte el excedente |
| `puja/simulacion.py` | Genera rondas inventadas y mide la rebaja del máximo |
| `puja/reglas.py` | Reglas de precio alternativas: `corte` y `orden`, con o sin margen mínimo; y `corte_doble` y `referencia`, contra los pisos inflados |
| `puja/comparacion.py` | Compara las reglas sobre las mismas rondas: quién gana al mentir y qué pasa si todos lo hacen |
| `puja/__main__.py` | Línea de comandos |
| `tests/test_puja.py` | Pruebas |

## Lo que supone

- Cada comprador compra un lote a un vendedor con un transportista, y cada uno participa en una sola venta.
- Los montos se generan al azar de manera uniforme. Los resultados comparan reglas; **no predicen precios ni ingresos**.
- En `simular`, vendedores y transportistas declaran sus montos reales. En `comparar` también pueden inflarlos.
- Mentir es mover el monto un porcentaje fijo, de 0% a 30%, igual en todas las rondas. No hay acuerdos entre actores.
- La referencia del piso es el piso real con un error al azar (±10% si no se indica otro). Quien tiene un piso real mayor que el tope queda fuera.
- El desempate por antigüedad solo se aplica si la ronda trae el campo opcional `publicadas`, con la fecha UTC en que cada comprador publicó su operación: `"publicadas": {"C1": "2026-12-28T15:00:00Z", "C2": "2026-12-28T16:00:00Z"}`. La ronda de ejemplo y la simulación no lo usan.
