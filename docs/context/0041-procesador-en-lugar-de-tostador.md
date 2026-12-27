# 0041 · Procesador y empacadora en lugar de tostador: cada etapa la hace el dueño del café

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0038-recuperar-0017-y-decisiones.md (en esta rama; la 0039 está en el PR #13 y la 0040 en el PR #14)

## Petición

> Tienen sentido las decisiones, uno de los objetivos de comercia es dar mejores condiciones a los productores. ¿pago al tostador?

> De lo que recuerdo del proceso del café, igual estoy equivocado, no hay alguien tan especializado en ese paso que solo tueste y ya

> Si, porque no me cuadra ese paso extra de alguien que solo tueste. Te creeria que alguien venda el grano a alguien más que justo se encargue del proceso de producción, donde viene el tueste como un paso. Si vas a hacer ese cambio, explicalo perfectamente en los lugares que se tenga que explicar (archivos md de trazabilidad y todo eso)

> Te creo que pueda haber alguien mas que empaque, eso si tiene sentido, pero esa empacadora, compraria el producto ya listo para empaquetar

## Qué cambió y por qué

- **Antes:** la 0004 agregó al grafo un nodo «beneficio o tostador». La 0017 le dio un costo propio en la fórmula (t_l), como si fuera un cuarto participante. La 0040 dejó pendiente cómo pagarle cuando no fuera el vendedor.
- **El problema:** eso suponía que alguien tuesta café ajeno y cobra solo por ese servicio. Era una suposición de Claude, sin verificar.
- **Ahora:** tostar es un paso del proceso de producción (tostar, moler, empacar) y lo hace el dueño del café. El actor se llama **procesador**: compra el grano, hace todo el proceso y vende el producto terminado. Puede haber además una **empacadora**, que compra el café ya listo para empacar, lo empaca y lo vende.

## Decisiones

- **Regla general:** cada etapa la hace el dueño del café. Si el café cambia de manos, hay otra operación de compraventa.
- Hay cuatro formas de procesar, y ninguna necesita un pago aparte:
  1. **el productor o la cooperativa** procesa y vende: una operación;
  2. **un procesador compra el grano** y vende el producto terminado: dos operaciones encadenadas. Es comprador en la primera y vendedor en la segunda;
  3. **un procesador y después una empacadora**: tres operaciones encadenadas. La empacadora compra el café listo para empacar;
  4. **el comprador** procesa lo que compra, como una cafetería que tuesta: una operación de grano.
- En la fórmula, t_l pasa a ser **t_i**: el costo de procesar, que recupera el propio vendedor. La cuenta no cambia.
- **Protección del productor:**
  - si vende el grano, su piso de 1.5 veces lo del intermediario se aplica en esa primera venta;
  - si vende procesado, el piso se calcula sobre los kilos de **pergamino usados**, no sobre los kilos que quedan después de la merma, y se suma el costo de procesar.
- El piso de 1.5 veces no se aplica a las ventas del procesador ni de la empacadora: ahí cada uno declara su piso.
- Confirmados por Fozz: los centavos de redondeo van al vendedor, el excedente de los vendedores se divide por kilos y una operación se confirma solo si se autorizan todos los pagos.

## Alternativa descartada

- **Un pago `TRANSFORMACION` directo a un tostador que solo presta el servicio (maquila).** Se descartó porque no corresponde a cómo Fozz conoce el proceso y no se encontró evidencia clara de lo contrario. Si aparece un caso real, se agrega con una entrada nueva.

## Evidencia y sus límites

- Una búsqueda breve (2026-12-26) no encontró en Veracruz y Chiapas un negocio que claramente tueste café ajeno como único servicio.
- [Cielo Abierto](https://cieloabiertocafe.com/maquila), en Coatepec, anuncia maquila, pero su página describe café a elegir con la marca del cliente.
- El buscador describe a [ACAFI](https://acafi.mx/) como maquila de tostado, molido y envasado; no se pudo confirmar si acepta café ajeno.
- No prueba que el servicio no exista. Se confirma con las primeras cooperativas.

## Cambios

- `docs/whitepaper.md`: nueva sección «Quién procesa el café», con las cuatro formas y el ejemplo de la merma; definiciones de a_i y t_i; fórmulas; actores; decisiones y preguntas abiertas.
- `docs/context-flujo-negocio/README.md`: actores y pasos 2 y 5.
- `README.md`: actores y compradores de volumen.
- El mismo cambio en la arquitectura es la entrada 0042 (PR #13), y en la base de datos, la 0043 (PR #14).
- Las entradas anteriores no se editan. Donde dicen «tostador» o «beneficio o tostador» como actor, a partir de aquí se lee **procesador**, o **empacadora** si solo empaca.

## Pendientes

- [ ] Preguntar a las primeras cooperativas: ¿quién procesa y quién empaca su café, cuánto cuesta y cuánta merma tiene?
- [ ] Decidir si el productor debe recibir algo del excedente de las ventas posteriores cuando otro le compró el grano. Hoy no recibe.
- [ ] Decidir si un procesador o una empacadora puede vender en ComercIA café comprado fuera de la red y, si puede, cómo se comprueba lo que pagó al productor.
- [ ] Octavio: revisar la fórmula con t_i (también pendiente en la 0038).

## Prompt de continuación

Lee `CLAUDE.md`, las entradas de `docs/context/` en orden y la sección «Quién procesa el café» de `docs/whitepaper.md`. El café lo procesa su dueño: productor, procesador que compró el grano, empacadora que compró el café listo para empacar o comprador. No propongas un actor que solo tueste ni un pago aparte por tostar sin un caso real. El piso de un café procesado por el productor se calcula sobre el pergamino usado. Sigue el issue #10.
