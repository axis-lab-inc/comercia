# Máquina de estados de la operación

> Borrador vivo. Última actualización: 2026-12-26 · Autor de la petición: Fozz.
> Estado: diseño, sin código. Responde al [issue #10](https://github.com/axis-lab-inc/comercia/issues/10). Contexto en [`docs/context/0048-maquina-de-estados.md`](context/0048-maquina-de-estados.md).
> Las reglas de precio y comisión están en el [whitepaper](whitepaper.md) (el reparto vigente es el de la entrada 0054), y las tablas, en el diseño de la base de datos (PR #14).

## Resumen

Una **operación** es una compra de un comprador. Pasa por estados desde `BORRADOR` hasta un final: `LIQUIDADA`, `CANCELADA` o `EXPIRADA`. Este documento define quién puede moverla, cuándo vence cada espera, y qué pasa con el dinero y el café cuando algo sale mal.

| Situación | Regla | Estado |
| --- | --- | --- |
| El comprador gana la puja y no paga | Tiene **24 horas**; después se libera el café | Decidido por Fozz (2026-12-26) |
| Alguien cancela después de pagar | Antes de la recolección se devuelve el dinero. Si el transportista ya va en camino, **quien cancela paga el flete** | Decidido por Fozz (2026-12-26) |
| El café llega mal o incompleto | El comprador tiene **48 horas** para reclamar con fotos; el dinero queda retenido mientras un operador decide | Decidido por Fozz (2026-12-26) |
| Pago al productor | **El mismo día** si el comprador confirma que llegó bien; si no responde, a las 48 horas | Decidido por Fozz (2026-12-26) |
| El vendedor cancela con el transporte en camino | Se le genera un cobro por el flete y no puede publicar más lotes hasta pagarlo. Mientras tanto, **ComercIA le paga al transportista** con dinero propio, hasta un tope por operación | Decidido por Fozz (2026-12-26); falta fijar el tope |
| Falta café al entregar | Responde el transportista si salió completo, y el vendedor si ya faltaba al recolectar | Decidido por Fozz (2026-12-26) |
| Dos combinaciones empatan en la puja | Gana la que deja mejor a la menos favorecida | Decidido por Fozz (2026-12-26) |
| Los demás plazos y detalles | Marcados como *propuesta* | Por validar en el piloto |

## Tres cosas que no se mezclan

| Capa | Qué es | Ejemplo |
| --- | --- | --- |
| Hecho de mercado | Lo que pasó; nunca se edita | «El comprador ofreció hasta 140 MXN/kg» |
| Regla de negocio | Lo que ComercIA decide; tiene versión | «24 horas para pagar» |
| Optimización | Lo que calcula el motor; se verifica antes de aplicarse | «Esta combinación da el mayor excedente» |

## Estados

```mermaid
stateDiagram-v2
    [*] --> BORRADOR
    BORRADOR --> ABIERTA: publicar
    BORRADOR --> RESERVADA: comprar (precio publicado)
    BORRADOR --> CANCELADA: cancelar
    ABIERTA --> EN_PUJA: abrir_ronda
    ABIERTA --> EXPIRADA: expirar
    ABIERTA --> CANCELADA: cancelar
    EN_PUJA --> CLEARING: cerrar_ronda
    CLEARING --> RESERVADA: aceptar_asignacion
    CLEARING --> ABIERTA: declarar_sin_combinacion
    RESERVADA --> CONFIRMADA: confirmar_pago
    RESERVADA --> EXPIRADA: expirar (24 h)
    RESERVADA --> CANCELADA: cancelar
    CONFIRMADA --> EN_TRANSITO: recolectar
    CONFIRMADA --> CANCELADA: cancelar
    EN_TRANSITO --> ENTREGADA: entregar
    EN_TRANSITO --> EN_DISPUTA: abrir_disputa
    ENTREGADA --> LIQUIDADA: aceptar_entrega
    ENTREGADA --> LIQUIDADA: vencer_plazo_reclamo (48 h)
    ENTREGADA --> EN_DISPUTA: abrir_disputa
    EN_DISPUTA --> LIQUIDADA: resolver_a_favor_vendedor
    EN_DISPUTA --> LIQUIDADA: resolver_con_ajuste
    EN_DISPUTA --> CANCELADA: resolver_con_reembolso
    LIQUIDADA --> [*]
    CANCELADA --> [*]
    EXPIRADA --> [*]
```

## Tabla de transiciones

Una transición que no está aquí se rechaza y no cambia nada.

| Desde | Comando | Hacia | Quién | Condición | Efecto en la misma transacción |
| --- | --- | --- | --- | --- | --- |
| `BORRADOR` | `publicar` | `ABIERTA` | Comprador | Producto, cantidad, calidad, ventana y precio máximo completos | Fija cuándo expira |
| `BORRADOR` | `comprar` | `RESERVADA` | Consumidor | Precio publicado e inventario disponible | Reserva el lote e inicia el plazo de pago |
| `BORRADOR` | `cancelar` | `CANCELADA` | Comprador | — | — |
| `ABIERTA` | `abrir_ronda` | `EN_PUJA` | Sistema | Hay ronda abierta en la región | Liga la operación a la ronda |
| `ABIERTA` | `expirar` | `EXPIRADA` | Sistema | Ya no se puede cumplir la ventana de entrega | Avisa al comprador |
| `ABIERTA` | `cancelar` | `CANCELADA` | Comprador u operador | — | — |
| `EN_PUJA` | `cerrar_ronda` | `CLEARING` | Sistema | Llegó la hora de cierre | Congela las ofertas y manda el problema al motor |
| `CLEARING` | `aceptar_asignacion` | `RESERVADA` | Sistema u operador | La solución pasó la verificación | Reserva lotes y transporte; inicia el plazo de 24 h |
| `CLEARING` | `declarar_sin_combinacion` | `ABIERTA` | Sistema u operador | No hay combinación viable | Espera la siguiente ronda |
| `RESERVADA` | `confirmar_pago` | `CONFIRMADA` | Sistema | El proveedor confirmó **todos** los pagos | Avisa a vendedores y transportistas |
| `RESERVADA` | `expirar` | `EXPIRADA` | Sistema | Venció el plazo sin todos los pagos | Libera lotes y transporte; anula los pagos parciales |
| `RESERVADA` | `cancelar` | `CANCELADA` | Comprador, vendedor, transportista u operador | — | Igual que al expirar |
| `CONFIRMADA` | `recolectar` | `EN_TRANSITO` | Transportista | Evidencia de la primera recolección: foto y peso | Ya no se puede cancelar |
| `CONFIRMADA` | `cancelar` | `CANCELADA` | Comprador, vendedor, transportista u operador | Nada se ha recolectado | Ver *Cancelación* |
| `EN_TRANSITO` | `entregar` | `ENTREGADA` | Transportista | Evidencia de la última entrega | Inicia el plazo de 48 h |
| `EN_TRANSITO` | `abrir_disputa` | `EN_DISPUTA` | Cualquiera de las partes u operador | Pérdida, robo o daño en el camino | Retiene los fondos |
| `ENTREGADA` | `aceptar_entrega` | `LIQUIDADA` | Comprador | — | Libera los pagos ese día; cierra el derecho a reclamar |
| `ENTREGADA` | `vencer_plazo_reclamo` | `LIQUIDADA` | Sistema | Pasaron 48 h sin respuesta | Libera los pagos |
| `ENTREGADA` | `abrir_disputa` | `EN_DISPUTA` | Comprador u operador | Dentro de las 48 h y con fotos | Retiene los fondos |
| `EN_DISPUTA` | `resolver_a_favor_vendedor` | `LIQUIDADA` | Operador | Motivo escrito | Libera los pagos completos |
| `EN_DISPUTA` | `resolver_con_ajuste` | `LIQUIDADA` | Operador | Motivo y monto por cada parte | Reembolso parcial; libera el resto |
| `EN_DISPUTA` | `resolver_con_reembolso` | `CANCELADA` | Operador | Motivo escrito | Reembolso total |

## Plazos

Los plazos son una regla versionada, no números fijos en el código. Cada operación guarda con qué versión empezó, así que un cambio no afecta a las que ya están en curso.

| Estado | Plazo | Cuenta desde | Al vencer | Estado de la regla |
| --- | --- | --- | --- | --- |
| `ABIERTA` | Mientras alcance la ventana de entrega | Publicación | `expirar` | Propuesta |
| `EN_PUJA` | Hasta el cierre de la ronda | Apertura | `cerrar_ronda` | Propuesta |
| `CLEARING` | 30 minutos | Cierre de la ronda | Avisa al operador, que asigna a mano o declara que no hay combinación | Propuesta |
| `RESERVADA` (puja) | **24 horas** | Asignación | `expirar` | Decidido |
| `RESERVADA` (precio publicado) | 30 minutos | Compra | `expirar` | Propuesta |
| `CONFIRMADA` | Hora de recolección acordada | Pago | Avisa al operador, que reasigna el transporte o cancela | Propuesta |
| `EN_TRANSITO` | Fin de la ventana de entrega | Recolección | Avisa al operador | Propuesta |
| `ENTREGADA` | **48 horas** | Última entrega | `vencer_plazo_reclamo` | Decidido |
| `EN_DISPUTA` | 72 horas | Apertura | Avisa a un segundo operador. **Nunca se resuelve sola** | Propuesta |

## Pago al productor

1. El transportista registra la entrega y el comprador recibe un aviso: «¿Llegó bien?».
2. **Si confirma,** los pagos se liberan ese día.
3. **Si no responde,** se liberan a las 48 horas.
4. **Si reclama,** se retienen hasta que un operador decida.

«El mismo día» es cuando ComercIA ordena liberar el dinero. Cuándo llega a la cuenta depende del proveedor de pagos y hay que confirmarlo antes de prometerlo.

## Cancelación

| Momento | Quién cancela | Comprador | Vendedor | Transportista |
| --- | --- | --- | --- | --- |
| Antes de pagar | Cualquiera | No paga nada | Recupera su lote | Recupera su capacidad |
| Pagada, el transporte no ha salido | Cualquiera | Reembolso total | Recupera su lote | No cobra |
| Pagada, el transporte va en camino | Comprador | Reembolso del producto; **paga el flete** | Recupera su lote | Cobra su flete |
| Pagada, el transporte va en camino | Vendedor | Reembolso total | **Paga el flete** | Cobra su flete |
| Pagada, el transporte va en camino | Transportista | Reembolso total si no hay reemplazo | Recupera su lote | No cobra |
| Ya recolectada | Nadie | Solo se puede abrir una disputa | | |

- **«En camino»** es un hecho registrado: el transportista marca `salir_a_recolectar` y la pierna pasa a `EN_CAMINO`. Es un estado de la pierna, no de la operación.
- **Si cancela el transportista,** el operador busca primero un reemplazo. La operación sigue en `CONFIRMADA` si lo encuentra sin costo extra para el comprador.
- **Si cancela el vendedor,** el flete no puede salir del dinero del comprador ni de un saldo, porque ComercIA no guarda dinero. Se le genera un pago nuevo y no puede publicar otros lotes hasta cubrirlo (decidido, entrada 0050).
- **El transportista no espera a que el vendedor pague.** ComercIA le paga el flete con dinero propio y después se lo cobra al vendedor (decidido, entrada 0051). Es una excepción, con estos límites:
  - solo cuando cancela el vendedor y el transportista ya había marcado que iba en camino;
  - hasta un tope por operación, por definir;
  - nunca con dinero de otra operación o de otro usuario;
  - cada caso queda registrado, con lo que se pagó y lo que se recuperó, para medir cuánto cuesta en el piloto.
- La comisión de ComercIA se devuelve junto con el producto.

## Disputa

El comprador reclama con motivo, fotos y, si falta café, el peso recibido. El operador compara con la evidencia de recolección y entrega.

| Qué se encontró | Resolución | Quién lo asume |
| --- | --- | --- |
| Llegó como se acordó | A favor del vendedor | Nadie; se paga completo |
| Faltan kilos y salió completo de origen | Ajuste | El transportista (decidido) |
| Faltan kilos desde la recolección | Ajuste | El vendedor (decidido) |
| Daño en el camino | Ajuste o reembolso | El transportista (propuesta) |
| La calidad no es la publicada | Ajuste o reembolso | El vendedor (propuesta) |

Por eso **el peso de la recolección es obligatorio**: sin él no se puede saber dónde faltó el café.

- Con varias cooperativas o transportistas, solo se retiene más tiempo el dinero de quienes están en el reclamo; a los demás se les paga (propuesta).
- La decisión queda registrada con autor, motivo y monto. Cada parte ve por qué recibió lo que recibió.

## Comandos y eventos

Un **comando** pide un cambio; un **evento** registra que ocurrió. Un comando rechazado no genera evento de estado.

```json
{
  "schema": "comercia.operacion-comando/v1",
  "comando": "aceptar_entrega",
  "operacion_id": "<uuid>",
  "clave_idempotencia": "<uuid que genera quien lo manda>",
  "actor": {"tipo": "PERSONA", "id": "<uuid>", "rol": "COMPRADOR"},
  "version_esperada": 9,
  "datos": {}
}
```

```json
{
  "schema": "comercia.operacion-evento/v1",
  "evento_id": "<uuid>",
  "operacion_id": "<uuid>",
  "secuencia": 10,
  "desde": "ENTREGADA",
  "hacia": "LIQUIDADA",
  "comando": "aceptar_entrega",
  "clave_idempotencia": "<la misma del comando>",
  "actor": {"tipo": "PERSONA", "id": "<uuid>", "rol": "COMPRADOR"},
  "regla_version": "PLAZOS-V.001",
  "correlacion_id": "<uuid>",
  "ocurrido_en": "AAAA-MM-DDThh:mm:ssZ",
  "motivo": null,
  "datos": {}
}
```

- **Repetir es seguro.** Si llega dos veces la misma clave, se devuelve el resultado original.
- **Una clave repetida con otro contenido** se rechaza.
- **Si dos comandos chocan,** gana el primero que se registra. El segundo ve una versión distinta a la esperada y se rechaza.
- **Los plazos también son comandos,** con una clave formada por operación, plazo y versión, para que un reinicio no los ejecute dos veces.

## Recuperación

| Falla | Qué se hace |
| --- | --- |
| El proveedor avisa dos veces del mismo pago | Se ignora el segundo aviso |
| El pago se confirma **después** de expirar o cancelar | La operación no revive: se reembolsa de inmediato |
| No llega el aviso del proveedor | Antes de expirar se le consulta el estado real del pago |
| El servidor estuvo apagado al vencer un plazo | Al volver se procesan los vencidos en orden. Un reclamo que el comprador intentó hacer durante la falla se acepta |
| El teléfono del transportista no tenía señal | La evidencia guarda la hora de captura y la de recepción. El plazo de 48 h cuenta desde la **recepción**, para no quitarle tiempo al comprador |
| El motor no responde o su solución no pasa la verificación | El operador asigna a mano |
| Se registró algo por error | Un evento nuevo lo corrige; nunca se edita el anterior |

El estado actual siempre se puede reconstruir leyendo los eventos en orden. Si no coincide con el guardado, se detiene la operación y se avisa a un operador.

## Clearing

**Objetivo (propuesta a simular):** elegir las combinaciones que den el mayor excedente total, donde el excedente de cada una es el del whitepaper.

**Restricciones:**

- Cada operación se surte una vez, y ningún lote o vehículo pasa de su capacidad.
- Se cumplen calidad, ubicación y ventanas de tiempo.
- El comprador no paga más de su máximo; el vendedor no recibe menos que su piso más su costo de procesar, y el transportista, no menos que su cotización.

**Desempate, en este orden** (la segunda y la tercera están decididas; las demás son propuesta):

1. mayor excedente total;
2. más ventas (decidido por Fozz, entrada 0056);
3. mayor excedente de la combinación menos favorecida, para repartir mejor;
4. las operaciones publicadas primero;
5. el identificador menor.

**Cómo se compara la antigüedad (propuesta, entrada 0056).** Cuenta la fecha UTC en que cada comprador publicó su operación. En cada opción se ordenan las fechas de los compradores que sí compran, de la más antigua a la más reciente, y se comparan una por una: gana la primera que tenga una fecha anterior. Si todas son iguales, decide el identificador. El orden en que llegan los datos nunca cambia el resultado.

Los excedentes se comparan con números exactos, **antes** de redondear a centavos. Si se redondea primero, un centavo podría decidir un empate.

### Ejemplo de una ronda

Números ilustrativos, por 100 kg, en MXN. Reparto del excedente: 35% comprador, 20% vendedor, 35% transportista y 10% ComercIA. Todos venden grano que produjeron.

| Comprador | Máximo | | Vendedor | Piso | | Flete desde | V1 | V2 | V3 |
| --- | ---: | --- | --- | ---: | --- | --- | ---: | ---: | ---: |
| C1 | 14,000 | | V1 | 9,000 | | T1 | 1,200 | 1,500 | 1,000 |
| C2 | 13,000 | | V2 | 9,600 | | T2 | 1,600 | 1,100 | 1,300 |
| | | | V3 | 11,800 | | | | | |

Excedente de cada combinación; la negativa no es viable:

| | V1 con T1 | V1 con T2 | V2 con T1 | V2 con T2 | V3 con T1 | V3 con T2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| C1 | 3,800 | 3,400 | 2,900 | 3,300 | 1,200 | 900 |
| C2 | 2,800 | 2,400 | 1,900 | 2,300 | 200 | −100 |

Hay un empate en el primer lugar, con un excedente total de 6,100:

- C1 con V1 y T1, más C2 con V2 y T2: la menos favorecida tiene 2,300.
- **C1 con V2 y T2, más C2 con V1 y T1:** la menos favorecida tiene 2,800. **Gana esta** por la tercera regla.

| Operación | Paga el comprador | Recibe el vendedor | Recibe el transportista | Recibe ComercIA |
| --- | ---: | ---: | ---: | ---: |
| C1 – V2 – T2 | 12,845 | 10,260 | 2,255 | 330 |
| C2 – V1 – T1 | 12,020 | 9,560 | 2,180 | 280 |

V3 no vende en esta ronda: tiene combinaciones viables, pero con su piso dejan menos excedente que las de V1 y V2. Su lote queda disponible para la siguiente.

**Para reproducirlo**, esta es la entrada en JSON, con claves ordenadas, sin espacios y con los montos en centavos:

```json
{"cantidad_kg":100,"compradores":{"C1":1400000,"C2":1300000},"fletes":{"T1":{"V1":120000,"V2":150000,"V3":100000},"T2":{"V1":160000,"V2":110000,"V3":130000}},"reparto_pb":{"comprador":3500,"plataforma":1000,"transportista":3500,"vendedor":2000},"vendedores":{"V1":900000,"V2":960000,"V3":1180000},"version":"ronda-ejemplo/v2"}
```

SHA-256 de esa línea en UTF-8: `f2071f5dd75ed1644abba90ef7eb7ab735ba181c79cfdaea7bf4e0cf50e73cc5`.

**Un riesgo que hay que simular.** Como el comprador recibe parte del excedente, declarar un máximo más bajo que el real puede salirle más barato. A cambio, arriesga perder la compra. Una primera simulación con datos inventados lo confirma: al comprador le conviene rebajar entre 5% y 10%, y si todos rebajan 10% se cierra cerca de una cuarta parte menos de ventas (entrada 0055, [issue #31](https://github.com/axis-lab-inc/comercia/issues/31)). No se declara definitivo este mecanismo hasta corregirlo.

**Regla recomendada, pendiente de decisión (entrada 0057): precio de corte con margen de 5%.** El comprador paga el máximo más bajo con el que habría ganado, que depende de los demás y no de lo que él declaró; nunca menos que piso + flete + 5%. Lo que paga sobre piso + flete se divide entre vendedor, transportista y ComercIA en proporción 20/35/10. Así, declarar menos no le conviene. No corrige que un vendedor infle su piso, y cambia el 35% del comprador que fijó la 0054. Mientras no se decida, sigue vigente el reparto 35/20/35/10.

**Pisos inflados (entrada 0058).** Un tope al piso, según una referencia externa, ayuda con claridad solo si esa referencia tiene un error de 5% o menos. Con 20% deja fuera a demasiados vendedores honestos. Decidido por Fozz (entrada 0059): primero se mide ese error con la línea base del piloto; antes no se aplica un tope automático.

## Qué debe cumplirse siempre

Estas reglas serán las pruebas cuando haya código:

1. Desde cualquier estado se puede llegar a uno final, y de uno final no se sale.
2. Un comando inválido o repetido no cambia nada.
3. Lo que paga el comprador es igual a lo que reciben los demás, más la parte de ComercIA y los reembolsos.
4. Nadie recibe menos que su mínimo en una operación liquidada sin ajuste.
5. Un lote nunca tiene reservado más de lo que hay.
6. Expirar o cancelar siempre libera el café y el transporte.
7. No se libera dinero sin la aceptación del comprador, el vencimiento de las 48 horas o la decisión de un operador.
8. Una disputa abierta nunca se cierra sola.
9. La misma entrada de una ronda da siempre el mismo resultado.

**Simulaciones antes de programar:** rondas con pocos y muchos participantes, compradores que declaran de menos, vendedores que inflan su piso, y fallas del proveedor y de la red en cada paso.

## Pendientes

Las preguntas para el proveedor de pagos, y qué depende de cada una, están en [`preguntas-proveedor-pagos.md`](preguntas-proveedor-pagos.md).

- [ ] Validar con el proveedor de pagos cuánto tiempo puede tener un pago autorizado sin cobrar. Si es menos que el viaje más las 48 horas, hay que cobrar antes y retener la liberación.
- [ ] Validar con el proveedor el reembolso parcial y cuándo llega el dinero al productor.
- [ ] Confirmar los plazos y reglas marcados como propuesta.
- [ ] Decidir qué pasa cuando cancela una de varias cooperativas. El piloto usa una, así que no lo bloquea.
- [ ] Decidir la regla de precio con la comparación de la entrada 0057, y buscar cómo evitar que los vendedores inflen su piso (con Octavio).
- [ ] Revisar con un abogado las reglas de cancelación y reclamo para consumidores finales, por la protección al consumidor en México.
