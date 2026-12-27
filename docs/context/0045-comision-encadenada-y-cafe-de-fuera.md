# 0045 · Comisión sobre el aumento de precio y café de fuera de la red

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0044-venta-del-grano-cierra-el-trato.md

## Petición

> 2. No entiendo bien el punto 2, nosotros manejariamos todas las etapas de la produccion aunque haya más involucrados. 3. El caso del café que venga fuera de comercIA ¿es nuestra responsabilidad llevar todos esos pasos?

> Me parece bien

(La segunda acepta dos propuestas: cobrar solo sobre lo que aumentó el precio y dejar fuera del piloto el café comprado por fuera.)

## Decisiones

- **Comisión en ventas encadenadas:** si el mismo café se vende varias veces en ComercIA, cada comisión se calcula solo sobre lo que aumentó el precio desde la compra anterior.
  - Motivo: con 10% y tres ventas de 10,000, 15,000 y 20,000, cobrar sobre cada venta completa suma 4,500, un 22.5% del precio final. Queda muy por encima de la hipótesis de 10% a 15%, y ComercIA se parecería a la cadena de intermediarios que quiere reemplazar. Cobrando sobre el aumento, suma 2,000, el 10%.
  - Costo: ComercIA coordina más ventas por el mismo ingreso.
  - Al productor no le cambia nada: es la primera venta y no hay compra anterior.
- **Precisa la 0038.** En la fórmula aparece c_i, lo que el vendedor pagó por ese café, con flete. Para un productor vale 0 y la fórmula es la de la 0038.
- **Café de fuera:** ComercIA responde por lo que se vende dentro de la red. No le toca rastrear lo anterior, pero tampoco puede prometer un origen o un pago justo que no conoce.
  - En el piloto solo entra café vendido por quien lo produjo o por su cooperativa.
  - Después se puede admitir como «origen no verificado».

## Alternativa descartada

- Cobrar la comisión completa en cada venta. Fue la primera recomendación de Claude y se cambió al ver el total con números.

## Cambios

- `docs/whitepaper.md`: fórmula general, «Quién procesa el café», «Cuánto cobra ComercIA» y decisiones.
- `docs/context-flujo-negocio/README.md`: comisión y paso 2.
- La arquitectura es la entrada 0046 (PR #13) y la base de datos, la 0047 (PR #14).

## Verificación

- Con aritmética exacta, en unas 39,000 ventas viables de cadenas aleatorias de hasta tres: la cuenta cierra, y la comisión acumulada es la tasa por el último precio.

## Pendientes

- [x] Preguntas de la 0044 sobre la comisión encadenada y el café de fuera: resueltas aquí.
- [ ] Definir la tasa y si es la misma para procesadores, empacadoras y cafeterías. Si difiere, el total deja de ser exactamente la tasa por el último precio.
- [ ] Octavio: revisar la fórmula con c_i.

## Prompt de continuación

Lee las entradas 0038 a 0045 y el whitepaper. La comisión se cobra sobre lo que aumentó el precio, y en el piloto solo entra café vendido por quien lo produjo. Las reglas de negocio de la compraventa ya están definidas; sigue el issue #10: tiempos de expiración, cancelación, disputa y recuperación.
