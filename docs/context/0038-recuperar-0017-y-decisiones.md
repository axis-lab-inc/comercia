# 0038 · Recuperar la 0017 y confirmar arquitectura y base de datos

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0036-avisos-discord-evento-pull-request.md (en `main`; la 0037 está en el PR #21, abierto)

## Petición

> Dame un resumen de ambas propuestas, por favor

> Pienso que esta bien

(La segunda responde a siete recomendaciones sobre los PR #13 y #14, y a la propuesta de recuperar primero la 0017 en `main` y después ajustar ambos PR.)

## Decisiones

- **La 0017 no había llegado a `main`.** El PR #12 se fusionó en la rama del PR #11 cuando el #11 ya estaba en `main`, así que sus cambios se quedaron en esa rama. Aquí se recuperan con `git cherry-pick`, sin modificar la entrada. En el orden de lectura va después de la 0016.
- Confirmado por Fozz:
  1. monolito modular, con el motor aparte, y rastreo sin Kafka en el piloto;
  2. un vendedor por orden y el flete en un pago aparte, uno por transportista (falta validarlo con el proveedor de pagos);
  3. canales: PWA, pantallas de operador en React y avisos por WhatsApp;
  4. migraciones con Flyway en lugar de Alembic;
  5. un esquema de Postgres por módulo y los estados de la operación de la 0019, con el pago después de la asignación; los tiempos de expiración quedan para el issue #10;
  6. la comisión se calcula sobre lo que el comprador paga de verdad, no sobre su precio máximo;
  7. el diseño admite varias cooperativas por operación, aunque el piloto use una.
- La decisión 6 cambia la fórmula de la 0017. El excedente pasa a ser S = ((1−τ)·b − (a + t + q)) / (1 − τ·β_c), donde β_c es la fracción que recibe el comprador. La condición de viabilidad no cambia.
- Queda como hipótesis el valor de la comisión y de los porcentajes de reparto.

## Cambios

- Recuperados de la 0017: su entrada, `README.md`, `docs/whitepaper.md` y `docs/context-flujo-negocio/README.md`.
- `docs/whitepaper.md`: comisión sobre lo pagado, fórmula del excedente, regla de redondeo y lista de decisiones.
- `docs/context-flujo-negocio/README.md`: base de la comisión en la sección del mercado y en el paso 4.

## Verificación

- La identidad «lo que paga el comprador = lo que reciben los demás + la comisión» se comprobó con aritmética exacta en 20,000 casos aleatorios, y que S ≥ 0 equivale a la condición de viabilidad.

## Pendientes

- [ ] Octavio: revisar la fórmula nueva, porque el motor la usará en el clearing.
- [ ] Ajustar los PR #13 y #14 a estas decisiones (entradas 0039 y 0040, en cada PR).
- [ ] Definir la tasa de comisión y los porcentajes de reparto del piloto.
- [ ] Diseñar los tiempos de expiración, la disputa y la recuperación — droidark, issue #10.

## Prompt de continuación

Lee `CLAUDE.md`, las entradas de `docs/context/` en orden y `docs/whitepaper.md`. La 0017 ya está en `main` y la comisión se calcula sobre lo que paga el comprador. Comprueba que los PR #13 (arquitectura) y #14 (base de datos) sigan estas decisiones y estén fusionados en `main`, no en otra rama. Después diseña el issue #10: expiraciones, cancelación, disputa, recuperación y una ronda reproducible.
