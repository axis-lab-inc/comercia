# Flujo de negocio de ComercIA

> Estado: borrador vivo. Se construye y conceptualiza por etapas; de aquí salen los issues.

## Propósito

Describir, paso a paso, cómo se mueve una venta en ComercIA: quién actúa, qué información cambia de manos y cómo se mueve el dinero. Cada paso que quede definido aquí da origen a uno o más issues, catalogados según la sección «Catálogo de issues» de [`CLAUDE.md`](../../CLAUDE.md). Los issues no se abren por adelantado: se abren conforme cada paso del flujo se construye y se conceptualiza.

El concepto del producto vive en el [whitepaper](../whitepaper.md); el motor matemático, en [`math-context`](../math-context/README.md). Este documento los conecta con la operación.

## Cómo se trabaja

1. Se describe o se ajusta un paso del flujo en este documento.
2. Cuando el paso está claro, se abre su issue con la categoría que corresponda (`MATH_ENGINE`, `BACKEND`, `FRONTEND`, `BASE` o `EVENTOS`), la versión y el siguiente número de serie, y se enlaza aquí, en la columna «Issues» del paso.
3. Cada cambio deja una entrada en [`docs/context/`](../context/README.md).

## Actores

Los actores económicos principales son comprador, productor, transportista y ComercIA. Cooperativa, centro de acopio, beneficio o tostador y proveedor de pagos son actores de servicio opcionales. Fuente: whitepaper, secciones «Caso de arranque: café», «Comisión de ComercIA» y «Mercado B2B y máquina de estados».

## Mercado B2B y máquina de estados

La negociación no se trata como trading financiero. Es un mercado restringido donde:

- el comprador declara demanda y precio máximo;
- el productor declara oferta y precio piso;
- el transportista declara capacidad, ruta y cotización;
- ComercIA valida restricciones, ejecuta el clearing y aplica una comisión versionada.

Una combinación solo puede aceptarse si satisface calidad, volumen, ubicación, ventanas de tiempo, capacidad logística y los límites económicos de todos los actores. El mecanismo de clearing debe ser reproducible, explicar por qué eligió una combinación y aplicar desempates deterministas.

Estados iniciales propuestos:

`BORRADOR → ABIERTA → EN_PUJA → CLEARING → RESERVADA → CONFIRMADA → EN_TRÁNSITO → ENTREGADA → LIQUIDADA`

Estados alternos: `EXPIRADA`, `CANCELADA` y `EN_DISPUTA`. Cada transición registrará evento, actor, fecha UTC, versión de reglas e ID idempotente. El diseño detallado está en el [issue #10](https://github.com/droidark/comercia/issues/10).

## Flujo, primer borrador

Pasos tomados del whitepaper; ninguno está diseñado todavía.

| # | Paso | Quién actúa | Qué ocurre | Estado | Issues |
|---|---|---|---|---|---|
| 1 | Alta de productor | Productor, cooperativa, ComercIA | Registro, datos de cobro y ayuda para obtener el RFC | Por conceptualizar | |
| 2 | Publicación de oferta | Productor o tostador | Lote con cantidad, precio y clasificación mínima (taza, humedad, tipo) | Por conceptualizar | |
| 3 | Pedido | Comprador | Consumidor final (paquetes chicos) o cafetería (carga consolidada) | Por conceptualizar | |
| 4 | Puja y clearing | Comprador, productor, transportista, ComercIA (motor) | Combinar precio máximo, precio piso, cotización logística y restricciones; reservar la combinación factible elegida | En diseño | [#10](https://github.com/droidark/comercia/issues/10) |
| 5 | Transformación | Beneficio o tostador | Tostado, molido y empaque cuando el pedido lo requiere | Por conceptualizar | |
| 6 | Consolidación y ruteo | ComercIA (motor), transportista | Agrupar cargas y planear rutas locales e interestatales | Por conceptualizar | |
| 7 | Entrega | Transportista, comprador | Entrega con evidencia. El comprador confirma que llegó bien o reclama con fotos en 48 horas | En diseño | [#10](https://github.com/axis-lab-inc/comercia/issues/10) |
| 8 | Cobro y reparto | Comprador, proveedor de pagos | Un solo pago, dividido entre productor, transportista y ComercIA; comisión retenida. Tras ganar la puja, el comprador tiene 24 horas para pagar | En diseño | [#10](https://github.com/axis-lab-inc/comercia/issues/10), [#29](https://github.com/axis-lab-inc/comercia/issues/29) |
| 9 | Retenciones y CFDI | ComercIA | Retención de ISR e IVA y emisión de CFDI como plataforma de intermediación | Por conceptualizar | |
| 10 | Pago al productor | Proveedor de pagos | Transferencia el mismo día si el comprador confirma la entrega; si no responde, a las 48 horas | En diseño | [#10](https://github.com/axis-lab-inc/comercia/issues/10) |
| 11 | Registro de datos | ComercIA | Precios, márgenes y tiempos de cada venta, para la línea base del piloto | Por conceptualizar | |

## Preguntas abiertas

- ¿En qué orden se construyen los pasos para el piloto?
- ¿Qué pasos se resuelven al inicio con hoja de cálculo y WhatsApp, y cuáles necesitan sistema desde el primer día?
