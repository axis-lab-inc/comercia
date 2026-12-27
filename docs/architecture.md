# Arquitectura de la aplicación ComercIA

> Borrador vivo. Última actualización: 2026-12-26 · Autor: Fozz.
> Estado: diseño, sin código. Contexto de cada cambio en [`docs/context/`](context/README.md). Concepto del producto en [`whitepaper.md`](whitepaper.md).

## Resumen

ComercIA arranca como **un monolito modular** (una sola API en FastAPI, un frontend en React y una sola base de datos Postgres) con un **motor de optimización separado** que corre por lotes. El monolito maneja usuarios, catálogo, pedidos, pagos, envíos y reparto; el motor recibe un problema (oferta, demanda, transportistas, tramos) y devuelve asignaciones y rutas. Los dos se hablan por un contrato JSON versionado, de modo que el motor que diseña Octavio en [`math-context/`](math-context/README.md) puede cambiar de lenguaje o algoritmo sin tocar la aplicación.

Decisiones de este borrador:

| Decisión | Propuesta | Estado |
| --- | --- | --- |
| Backend | Python con FastAPI, solo API REST sin interfaz gráfica propia | Decidido por Fozz (2026-12-12; reemplaza a Django) |
| Frontend | React con TypeScript (Vite), como PWA | Decidido por Fozz (2026-12-12; reemplaza a Next.js) |
| Base de datos de la aplicación | PostgreSQL con PostGIS | Decidido por Fozz; ver *Base de datos* |
| Base de datos del motor | Separada de la de la aplicación; su tecnología la decide el motor | Propuesta; ver *Base de datos* |
| Monolito o microservicios | Monolito modular + motor aparte | Decidido por Fozz (2026-12-26) |
| Tracking de transportistas | Sin Kafka en el piloto; eventos de recolección y entrega, y GPS por etapas | Decidido por Fozz (2026-12-26); ver *Tracking de transportistas* |
| Medios de pago | DiMo, PayPal y tarjeta dentro de la app; sin efectivo | Decidido por Fozz |
| División del pago | Un pago por vendedor y uno por transportista, después de la asignación | Decidido por Fozz (2026-12-26); falta validarlo con el proveedor |
| Canales | Web app instalable (PWA), pantallas de operador en React, avisos por WhatsApp | Decidido por Fozz (2026-12-26) |
| Migraciones | Flyway (SQL versionado), en lugar de Alembic | Decidido por Fozz (2026-12-26) |
| Origen del café | En el piloto, solo café vendido por quien lo produjo o comprado antes en ComercIA | Decidido por Fozz (2026-12-26) |
| Comisión | Porcentaje de lo que el comprador paga de verdad; en ventas encadenadas, solo sobre lo que aumentó el precio | Decidido por Fozz (2026-12-26) |
| Optimización | Por lotes (cada noche o cada pocas horas), nunca en tiempo real al inicio | Decidido en el whitepaper |
| Escala | Red de dos niveles y crecimiento por regiones | Decidido en el whitepaper |

## Principios

1. **Simple primero.** Nada de microservicios, colas distribuidas ni multi-región. Un monolito con módulos bien separados se puede partir después; un sistema distribuido prematuro no se puede simplificar.
2. **ComercIA nunca guarda dinero de terceros.** Todo cobro pasa por un proveedor de pagos autorizado con pagos divididos. Así no se necesita licencia IFPE (ver *Cobro y medios de pago* en el whitepaper).
3. **Cada transacción es un dato.** El esquema de pedidos, lotes, envíos y pagos es la materia prima del whitepaper y del motor. Se diseña estable desde el día uno y nunca se borra: los cambios de estado se agregan como eventos.
4. **El motor es un componente reemplazable.** La aplicación no conoce el algoritmo; solo envía un problema y recibe una solución verificable.
5. **Operación asistida antes que automática.** En el piloto, una persona de ComercIA puede hacer a mano cualquier paso que el sistema todavía no automatice (alta de productores, confirmar rutas, ajustar precios). El sistema debe registrar quién lo hizo.
6. **Una región es una unidad.** Cada región tiene sus nodos, tramos y corridas del motor. Crecer es dar de alta otra región, no agrandar un solo grafo.

## Vista general

```mermaid
flowchart TB
    subgraph Usuarios
        CF["Consumidor final<br/>(PWA)"]
        CA["Cafetería<br/>(PWA)"]
        PR["Productor / cooperativa<br/>(PWA o alta asistida)"]
        TO["Procesador o empacadora<br/>(PWA)"]
        TR["Transportista<br/>(PWA + WhatsApp)"]
        OP["Equipo ComercIA<br/>(panel interno)"]
    end

    WEB["Frontend React + TypeScript (PWA)"]
    subgraph App["API ComercIA (monolito modular en FastAPI)"]
        ID["Identidad y organizaciones"]
        CAT["Catálogo y lotes"]
        PED["Pedidos"]
        LOG["Logística: red, envíos y rutas"]
        PAG["Pagos y liquidación"]
        REP["Precios y reparto"]
        FIS["Fiscal"]
        NOT["Notificaciones"]
        DAT["Datos y métricas del piloto"]
    end

    DB[("Postgres + PostGIS<br/>(base de la aplicación)")]
    MOT["Motor de optimización<br/>(componente aparte, con su propia base)"]
    PSP["Proveedor de pagos<br/>Mercado Pago / Stripe / PayPal"]
    PAC["PAC para CFDI"]
    WA["WhatsApp Business"]
    MAP["Distancias y tiempos<br/>OSRM sobre OpenStreetMap"]

    Usuarios --> WEB
    WEB -- "API REST" --> App
    App --> DB
    LOG -- "problema JSON" --> MOT
    MOT -- "solución JSON" --> LOG
    MOT --> MAP
    PAG <--> PSP
    FIS --> PAC
    NOT --> WA
```

## Actores y roles

Un mismo participante puede tener varios papeles: una cooperativa produce y procesa su café; una cafetería compra y a veces tuesta; un procesador compra grano y vende producto terminado. Por eso el modelo separa **persona** (quien inicia sesión), **organización** (quien vende, compra o transporta) y **rol** (qué hace la organización en la red).

| Rol | Qué hace en la app | Nodo en el grafo |
| --- | --- | --- |
| Productor | Publica lotes de café (pergamino, verde o ya procesado por él), recibe pedidos y pagos | Fuente |
| Procesador | Compra el grano, hace todo el proceso (tueste, molido, empaque) y vende el producto terminado | Nodo intermedio: destino de una operación y fuente de la siguiente |
| Empacadora | Compra el café ya listo para empacar, lo empaca y lo vende | Nodo intermedio, igual que el procesador |
| Centro de acopio o hub | Recibe y consolida lotes; punto de transbordo entre niveles | Nodo intermedio de consolidación |
| Cafetería | Compra por volumen, con ventana de entrega y pedidos recurrentes | Destino |
| Consumidor final | Compra paquetes chicos por paquetería | Destino |
| Transportista | Publica capacidad, rutas habituales y viajes de regreso; acepta tramos | Arista (tramo con costo, capacidad y tiempo) |
| Operador de ComercIA | Da de alta participantes, valida calidad, revisa rutas y resuelve incidencias | No es nodo |

**Cada etapa la hace el dueño del café; si cambia de manos, hay otra operación.** El productor puede procesar su propio café, venderle el grano a un procesador o vendérselo a un comprador que lo tueste. Una empacadora compra el café antes de empacarlo. No hay un rol que solo tueste ni un pago aparte por tostar (entradas 0041 y 0042).

Una organización puede tener uno o varios roles y una o varias ubicaciones. Una persona puede pertenecer a varias organizaciones (por ejemplo, el representante de una cooperativa).

## Casos de uso del piloto

Primera lista, por actor. Cada caso se vuelve uno o más issues cuando su paso del [flujo de negocio](context-flujo-negocio/README.md) se conceptualice.

| Actor | Casos de uso |
| --- | --- |
| Productor o cooperativa | Registrarse con ayuda del operador; publicar lotes con calidad y precio piso; si procesa su café, registrar el pergamino usado, la merma y el costo; aceptar pedidos; marcar un lote listo para recolección; ver sus pagos y la explicación de cada monto |
| Procesador | Comprar café verde o pergamino a productores en una operación, siempre dentro de ComercIA en el piloto; registrar el proceso (tueste, molido, empaque, merma y costo); vender el producto terminado en otra operación |
| Empacadora | Comprar café listo para empacar; registrar el empaque (merma y costo); vender el producto empacado en otra operación |
| Cafetería | Buscar lotes por origen y calidad; comprar por volumen con ventana de entrega; repetir pedidos; descargar facturas |
| Consumidor final | Comprar paquetes a precio publicado; pagar con DiMo, PayPal o tarjeta; seguir su envío; calificar |
| Transportista | Registrar vehículo y capacidad; publicar rutas habituales y viajes de regreso; aceptar rutas propuestas; registrar recolección y entrega con evidencia; ver sus pagos |
| Operador de ComercIA | Dar de alta y verificar participantes; validar calidad; revisar y ajustar las rutas del motor; resolver incidencias y reembolsos; registrar la línea base de precios |
| Sistema | Enviar el problema al motor por lotes y aplicar la solución; conciliar pagos con el proveedor; calcular reparto y retenciones; mandar avisos por WhatsApp |

## Módulos

Cada módulo es un paquete de Python dentro de la misma aplicación FastAPI, con sus propios modelos (SQLAlchemy), su router de API y sus funciones de servicio. Ningún módulo lee directamente las tablas de otro: llama a sus funciones de servicio.

| Módulo | Responsabilidad | Notas |
| --- | --- | --- |
| Identidad y organizaciones | Registro, inicio de sesión, organizaciones, roles, ubicaciones, verificación (RFC, cuenta del proveedor de pagos) | Alta asistida por operador para productores sin experiencia digital |
| Catálogo y lotes | Productos, lotes con atributos de calidad (variedad, altura, proceso, humedad, puntaje de taza), inventario y precio piso | El lote es la unidad de trazabilidad: de qué finca, quién lo procesó, a qué comprador |
| Pedidos | Operaciones, puja y precio publicado, ventana de entrega, estados y cancelaciones | Una operación puede surtirse con lotes de varios vendedores; cada venta tiene uno solo (ver *Pagos*) |
| Logística | Regiones, hubs, tramos, transportistas, envíos, rutas, prueba de entrega | Arma el problema para el motor y aplica su solución |
| Precios y reparto | Precio de venta, comisión, flete, precio piso, regla de reparto versionada y explicación de cada pago | Las reglas son públicas y versionadas; cada liquidación guarda qué versión usó |
| Pagos y liquidación | Checkout, pagos divididos, reembolsos, conciliación con el proveedor | ComercIA no guarda saldo; solo registra lo que el proveedor confirma |
| Fiscal | Retenciones de ISR e IVA de plataforma, constancias y CFDI de retención | Se emite a través de un PAC; reglas pendientes de validar con un contador |
| Notificaciones | WhatsApp, correo y avisos dentro de la app | WhatsApp para productores y transportistas; correo para recibos |
| Datos y métricas | Línea base, métricas del piloto (H1 a H5 del whitepaper), exportaciones | Lee eventos; no modifica datos operativos |
| Panel interno | Herramientas del operador: altas, validación de calidad, revisión de rutas, incidencias | El backend no tiene interfaz gráfica: las pantallas del operador viven en el frontend React, protegidas por rol, y llaman a la misma API REST. Toda acción manual queda registrada con autor y motivo |

## Flujo de un pedido

```mermaid
sequenceDiagram
    autonumber
    actor C as Comprador
    participant A as App ComercIA
    participant P as Proveedor de pagos
    participant M as Motor (por lotes)
    actor V as Vendedores
    actor T as Transportistas

    C->>A: Pide producto, cantidad, ventana y precio máximo
    V->>A: Ofrecen lotes con precio piso (oferta sellada)
    T->>A: Cotizan flete y capacidad
    Note over A,M: Cierre de la ronda (p. ej. cada noche)
    A->>M: Problema: pedidos, lotes, transportistas, tramos
    M-->>A: Asignaciones y rutas
    A->>A: Verifica la solución y reserva los lotes (operador puede ajustar)
    A->>C: Precio final y desglose
    C->>P: Paga en un checkout: un pago por vendedor y uno por transportista
    P-->>A: Todos los pagos autorizados
    A->>V: Venta confirmada
    A->>T: Ruta confirmada
    T->>V: Recolecta (evidencia: foto, peso)
    T->>C: Entrega (evidencia: foto, firma o código)
    A->>P: Libera fondos a vendedores y transportistas
    A->>A: Calcula reparto, retenciones y explicación del pago
```

**El pago va después de la asignación.** Así no se cobra algo que quizá no se pueda surtir. Si el pago no llega a tiempo, la reserva expira y los lotes se liberan; los tiempos se definen en el issue #10.

**Consumidor final:** no puja. Elige un paquete a precio publicado, la app reserva el inventario y cobra enseguida; no espera al motor.

**Estados de la operación:** `BORRADOR → ABIERTA → EN_PUJA → CLEARING → RESERVADA → CONFIRMADA → EN_TRANSITO → ENTREGADA → LIQUIDADA`, con salidas a `EXPIRADA`, `CANCELADA` o `EN_DISPUTA`. A precio publicado se pasa de `BORRADOR` a `RESERVADA`. `CONFIRMADA` significa que todos los pagos están autorizados. La recolección se sigue en el estado de cada pierna del envío. Cada cambio de estado es un evento con fecha, autor y motivo. El detalle está en el diseño de la base de datos (PR #14) y en el issue #10.

**Flete:** en una puja, el comprador paga el flete ya asignado. A precio publicado paga un flete estimado: si el real sale más barato, la diferencia es parte del excedente que se reparte; si sale más caro, ComercIA absorbe la diferencia en el piloto y el dato sirve para recalibrar. En ningún caso recibe un cargo extra después de pagar.

## La red de dos niveles

El modelo de *Macros y micros* del whitepaper se traduce en tres conceptos del sistema:

- **Región:** zona con su propio grafo local (por ejemplo, Xalapa y alrededores, Los Altos de Chiapas). Tiene ubicaciones, transportistas locales y corridas del motor propias.
- **Hub:** ubicación donde se consolida o se transborda carga entre regiones. Pertenece a una región.
- **Tramo:** arista entre dos ubicaciones, con tipo (local, troncal o paquetería), costo, capacidad, tiempo y quién lo opera.

Un envío interestatal se descompone en **piernas**: recolección local en la región de origen, tramo troncal entre hubs (transportista de carga o paquetería) y reparto local en la región de destino. Cada pierna tiene su propio transportista y su propio pago dividido. Para consumidores finales, la pierna troncal y la de reparto pueden ser una sola guía de paquetería.

En el piloto, la red troncal puede ser casi manual: pocos hubs (uno en Veracruz, uno en Chiapas, uno o dos en las ciudades compradoras) y tramos cotizados por el operador. Lo que importa es que el modelo de datos ya distinga los dos niveles.

## Modelo de datos inicial

Entidades principales, sin detalle de columnas. Postgres con PostGIS para ubicaciones y geometrías, a través de SQLAlchemy y GeoAlchemy2; migraciones con Flyway. Las columnas están en el diseño de la base de datos (PR #14).

```mermaid
erDiagram
    PERSONA }o--o{ ORGANIZACION : "pertenece (membresía)"
    ORGANIZACION ||--o{ ROL_ORGANIZACION : tiene
    ORGANIZACION ||--o{ UBICACION : tiene
    REGION ||--o{ UBICACION : agrupa
    UBICACION ||--o{ TRAMO : "origen / destino"
    ORGANIZACION ||--o{ LOTE : produce
    LOTE ||--o{ TRANSFORMACION : "entra / sale"
    PRODUCTO ||--o{ LOTE : clasifica
    ORGANIZACION ||--o{ OPERACION : compra
    OPERACION ||--o{ ASIGNACION : "se resuelve en"
    ASIGNACION ||--|{ VENTA : "se surte con"
    VENTA }o--|| LOTE : de
    OPERACION ||--o| ENVIO : genera
    ENVIO ||--|{ PIERNA : "se divide en"
    PIERNA }o--|| TRAMO : usa
    PIERNA }o--o| RUTA : "asignada a"
    ORGANIZACION ||--o{ VEHICULO : opera
    RUTA }o--|| VEHICULO : usa
    CORRIDA_MOTOR ||--o{ RUTA : produce
    OPERACION ||--o{ PAGO : cobra
    PAGO ||--o{ LIQUIDACION : reparte
    LIQUIDACION }o--|| REGLA_REPARTO : "usa versión"
    LIQUIDACION ||--o{ RETENCION : genera
    OPERACION ||--o{ EVENTO : registra
```

| Entidad | Qué guarda | Por qué importa |
| --- | --- | --- |
| Persona, Organización, Rol | Quién es quién y qué papel tiene | Una cooperativa puede ser productora y procesadora |
| Ubicación, Región | Punto geográfico (PostGIS), horario, tipo (finca, hub, cafetería, domicilio) | Nodos del grafo y unidad de escalamiento |
| Tramo | Origen, destino, tipo, costo por kg o por viaje, capacidad, tiempo, operador | Aristas del grafo; se calibran con datos reales |
| Producto, Lote | Tipo de café, presentación, atributos de calidad, cantidad, precio piso, origen | Trazabilidad y confianza del comprador |
| Transformación | Lote de entrada, lote de salida, merma, costo; ambos lotes son del mismo dueño | Modela el salto de pergamino a tostado y permite calcular el piso del productor sobre el pergamino usado |
| Operación | Comprador, producto, cantidad, precio máximo o publicado, ventana de entrega | Lo que pide el comprador; recorre la máquina de estados |
| Asignación, Venta | Resultado del clearing; una venta por lote, con su vendedor y su cantidad | Permite surtir una operación con varias cooperativas |
| Envío, Pierna | Cómo llega la operación; una pierna por tramo y transportista | Red de dos niveles |
| Vehículo, Ruta | Capacidad del vehículo; secuencia de paradas asignada | Salida del motor |
| Corrida del motor | Referencia al manifiesto de la corrida (`run_id` SHA-256 del contrato del motor), estado y si se aplicó | Trazabilidad entre lo que decidió el motor y lo que pasó |
| Pago | Referencia del proveedor, monto, estado, tipo (producto o flete) | Conciliación |
| Liquidación, Regla de reparto | Cuánto recibió cada parte, con qué versión de la regla y por qué | Explicación de cada pago y reparto auditable |
| Retención | ISR e IVA retenidos, CFDI emitido | Obligación fiscal de plataforma |
| Evento | Cambio de estado, actor, fecha, motivo, datos | Historia completa; materia prima del whitepaper |
| Observación de línea base | Precio que hoy paga el intermediario, costo de flete actual, fecha, fuente | Calcula el excedente `S = C_base − C_ComercIA` y el precio piso |

**Reglas del esquema:**

- Los montos se guardan en centavos de peso como enteros, nunca como decimales flotantes.
- Pedidos, pagos, liquidaciones y eventos no se borran; se cancelan o se corrigen con un registro nuevo.
- Los datos personales (nombre, teléfono, dirección, RFC) viven en tablas separadas de los datos transaccionales, para poder anonimizar exportaciones y cumplir con la ley de protección de datos.

## Base de datos

**Pregunta de Fozz:** ¿conviene separar bases de datos, una para la aplicación y otra para el motor de grafos? Octavio recomienda MongoDB para el motor; Fozz se inclina por PostgreSQL para la aplicación.

**Recomendación: sí, separarlas, y la de la aplicación es PostgreSQL.**

| Base | Qué guarda | Tecnología | Quién la decide |
| --- | --- | --- | --- |
| Base de la aplicación | Usuarios, organizaciones, lotes, operaciones, pagos, liquidaciones, retenciones, envíos y eventos. Es la fuente de verdad del negocio | PostgreSQL con PostGIS | Decidido |
| Base del motor | Problemas enviados, soluciones, manifiestos de corrida, benchmarks y datasets | La que elija el motor (MongoDB es razonable para documentos JSON de corridas) | Octavio |

**Por qué la aplicación va en PostgreSQL y no en MongoDB:**

- Pedidos, pagos, liquidaciones y retenciones cambian juntos y tienen que hacerlo en una sola transacción ACID. Es dinero: no puede quedar un pago registrado sin su operación.
- Los datos del negocio son muy relacionales (organización → lote → operación → envío → pierna → tramo → transportista) y se consultan cruzando tablas, sobre todo para las métricas del whitepaper.
- PostGIS resuelve distancias, zonas y "transportistas cerca de este lote" dentro de la misma base.
- Cuando haga falta guardar documentos flexibles (atributos de calidad, respuestas de proveedores, el JSON de un problema), Postgres tiene columnas JSONB con índices, sin otra base.

**Por qué separarlas:**

- Tienen dueños, ritmos y formas de dato distintos. La aplicación guarda transacciones vivas; el motor guarda corridas inmutables y resultados de benchmarks.
- Si comparten base, un cambio de esquema del motor puede romper la aplicación, y una corrida pesada puede frenar el checkout.
- La aplicación **nunca lee la base del motor ni el motor la de la aplicación**. Se hablan solo por el contrato JSON: la aplicación manda un problema y guarda en su propia base la solución recibida junto con el identificador de la corrida. Con eso, la tecnología de la base del motor puede ser MongoDB, Postgres o archivos sin que la aplicación cambie.

**Si se quiere una sola tecnología para operar menos:** el motor también puede usar Postgres (JSONB cubre los manifiestos de corrida), en una base distinta dentro del mismo servidor. Es la opción más barata de operar en el piloto; la decisión es del motor.

## Integración con el motor matemático

El motor es responsabilidad de Octavio y se diseña en [`math-context/README.md`](math-context/README.md) y [`math-engine/`](../math-engine/README.md). Por indicación de Fozz, este documento deja de lado el diseño del motor y solo define **la frontera** entre la aplicación y el motor; la fusión de esta frontera con el contrato de corridas del motor (manifiesto JSON y ID SHA-256 de la entrada 0007) queda pendiente para cuando ambos lados estén listos.

**Lo que la aplicación espera del motor:**

1. **Entrada:** un problema por región y por corte, en JSON versionado: pedidos pendientes, lotes con ubicación, transportistas con capacidad y ventanas, tramos con costo y tiempo, y parámetros (objetivo, límites de tiempo).
2. **Salida:** asignaciones (qué lote surte qué pedido), rutas (secuencia de paradas por vehículo), costo estimado, estado (óptima, factible, sin solución o timeout) y el identificador de la corrida.
3. **Verificable:** la aplicación revisa la solución antes de publicarla (capacidad, ventanas, que cada pedido asignado exista). Si no pasa, no se aplica y el operador decide.
4. **Por lotes y asíncrono:** la aplicación deja el problema, el motor lo resuelve y avisa. Ningún usuario espera la respuesta en pantalla.
5. **Con respaldo:** si el motor falla o no hay solución, el operador arma las rutas a mano en el panel. El piloto nunca se detiene por el motor.

**Forma de despliegue propuesta:** el motor corre como un proceso aparte (contenedor o tarea programada) con su propia base, recibe el problema y devuelve la solución. Así puede estar en Python, C++ o Rust sin que la aplicación cambie. Mientras el motor no exista, una primera versión puede usar Google OR-Tools (que tiene API en Python), que ya menciona el whitepaper, detrás de la misma interfaz.

## Tracking de transportistas

**Decidido (2026-12-26): nada de Kafka ni plataformas de streaming en el piloto.** Haciendo números: 50 transportistas mandando su posición cada 30 segundos durante 10 horas son unos 60,000 registros al día. PostgreSQL maneja eso sin esfuerzo, y un clúster de Kafka costaría más de operar que todo el resto del sistema.

| Etapa | Qué se rastrea | Cómo |
| --- | --- | --- |
| Piloto | Eventos del envío: asignado, recolectado, en tránsito, entregado, con foto, peso y ubicación al marcar cada evento | La PWA del transportista llama a la API; se guarda como evento en Postgres |
| Cuando los compradores pidan "ver dónde va mi café" | Posición cada 30 a 60 segundos mientras hay una ruta activa | La PWA manda la posición a FastAPI, se guarda en una tabla de posiciones (con TimescaleDB si crece) y el comprador la ve en vivo por WebSockets, con Redis para repartir los mensajes |
| Miles de vehículos o varios consumidores en tiempo real | Flujo continuo de posiciones para varios sistemas | Ahí se evalúa Kafka, Redpanda o NATS como bus de eventos |

Los eventos del envío se guardan desde el principio con un esquema estable (tipo, actor, fecha UTC, ubicación, evidencia y un ID idempotente para no duplicarlos si el teléfono reintenta sin señal). Si después se agrega un bus de eventos, se publican esos mismos eventos sin rediseñar nada.

## Pagos

**Medios de pago del piloto (decidido por Fozz):** solo digitales: DiMo, PayPal y tarjeta de crédito o débito dentro de la app. Sin efectivo.

| Medio | Cómo se integra | Cuidado |
| --- | --- | --- |
| Tarjeta dentro de la app | Campos de tarjeta del proveedor incrustados en el frontend React (por ejemplo los formularios embebidos de Mercado Pago o Stripe). Los datos de la tarjeta van directo al proveedor | La app nunca ve ni guarda el número de tarjeta; así ComercIA queda en el nivel mínimo de cumplimiento PCI |
| PayPal | Botón de PayPal en el checkout, con cuenta de marketplace | Comisiones más altas; validar si su modelo de marketplace permite dividir el pago en México |
| DiMo (transferencia por número de celular sobre SPEI) | El comprador transfiere desde la app de su banco | Si la transferencia llega a una cuenta de ComercIA, ComercIA estaría recibiendo dinero de terceros. Debe llegar directo a la cuenta del vendedor o a una cuenta del proveedor de pagos que la divida; hay que confirmar qué proveedor lo permite. Además, la conciliación es más difícil que con tarjeta, porque se identifica por referencia o monto |

**Restricción encontrada:** el split de pagos de Mercado Pago para marketplaces en México es **1:1**: un vendedor por pago, más la comisión del marketplace ([documentación de Mercado Pago](https://www.mercadopago.com.mx/developers/es/docs/split-payments/split-1-1/overview), consultada en diciembre de 2026). No se encontró confirmado un modelo de un pago hacia varios destinatarios. Stripe Connect no ofrece pagos transfronterizos de autoservicio desde plataformas fuera de EE. UU., Reino Unido, el EEE, Canadá o Suiza ([documentación de Stripe](https://docs.stripe.com/docs/connect/cross-border-payouts)), así que una plataforma mexicana pagando a vendedores mexicanos debe validarse directamente con Stripe.

**Decidido para el piloto (2026-12-26), a validar con el proveedor:**

- **Una venta, un vendedor.** El vendedor es quien entrega el producto (el productor o la cooperativa, o un procesador o una empacadora que ya compró el café). Una operación puede juntar ventas de varias cooperativas, cada una con su pago; el piloto puede limitarse a una. Cuando un procesador le compra el grano al productor, esa es otra operación dentro de la red, anterior y con su propio pago; ahí se aplica el piso de 1.5 veces.
- **Varios pagos en el mismo checkout:** uno por vendedor (producto) y uno por transportista (flete). Cada uno es un split 1:1. La comisión de ComercIA se retiene de los pagos de producto; si el vendedor compró antes ese café en ComercIA, se calcula solo sobre lo que aumentó el precio. Con un vendedor y un transportista son dos pagos.
- **Todos o ninguno:** la operación solo se confirma cuando todos los pagos están autorizados; si uno falla, se cancelan los demás. Hay que validar con el proveedor cuántos cargos admite un checkout sin que el comprador repita sus datos.
- **Fondos retenidos hasta la entrega**, si el proveedor lo permite, para poder reembolsar sin que ComercIA guarde el dinero.
- **Alternativa a validar:** que el vendedor pague el flete y lo incluya en su precio. Es más simple para el comprador, pero quita a ComercIA el control del pago al transportista.

Cada pago guarda la referencia del proveedor; la aplicación concilia con los avisos (webhooks) del proveedor y nunca da por pagado algo que el proveedor no confirmó.

## Stack propuesto

Fozz eligió **Python con FastAPI** para el backend y **React con TypeScript** para el frontend (2026-12-12), en lugar de Django y Next.js. Coincide con el stack que ya usa el depurador del motor en [`math-engine/debugger/`](../math-engine/debugger/README.md), así que el equipo trabaja con las mismas herramientas en todo el repositorio.

| Capa | Propuesta | Por qué | Alternativa y su costo |
| --- | --- | --- | --- |
| Backend | FastAPI, monolito modular (un paquete de Python por módulo) | Decidido. Rápido, tipado con Pydantic y genera el esquema OpenAPI solo | — |
| ORM y migraciones | SQLAlchemy 2 + GeoAlchemy2 (PostGIS); migraciones con Flyway | Estándar maduro en Python. Flyway aplica SQL puro, lo que facilita triggers y PostGIS, y corre aparte de la API | SQLModel: más corto, pero menos maduro para casos complejos |
| Frontend | React + TypeScript con Vite, instalable como PWA (vite-plugin-pwa) | Decidido. Aplicación de una sola página, servida como archivos estáticos | — |
| Datos en el frontend | TanStack Query y React Router; tipos y cliente generados desde el OpenAPI de FastAPI | Un cambio en la API rompe la compilación del frontend en lugar de fallar en producción | Escribir los tipos a mano: se desincronizan |
| Base de datos | PostgreSQL con PostGIS | Decidido. Ver *Base de datos* | — |
| Autenticación | Inicio de sesión por teléfono (código por SMS o WhatsApp) y correo, con un proveedor administrado (Supabase Auth, Auth0 o Clerk) que FastAPI valida por JWT | FastAPI no trae autenticación propia; escribirla desde cero es donde más fallas de seguridad aparecen | Librería propia sobre FastAPI (fastapi-users): sin costo por usuario, pero más código propio de seguridad |
| Tareas en segundo plano | Una cola simple (arq o Dramatiq con Redis) | Envío del problema al motor, conciliación de pagos, avisos | Celery: más completo y más pesado |
| Tiempo real (cuando haga falta) | WebSockets de FastAPI con Redis | Tracking en vivo y avisos en pantalla | Kafka: ver *Tracking de transportistas* |
| Archivos | Almacenamiento compatible con S3 | Fotos de lotes y evidencia de entrega | Disco local: no sirve con varias instancias |
| Hosting | Frontend estático en Vercel, Netlify o Cloudflare Pages; API y Postgres en un PaaS (Render, Railway, Fly.io o similar); el motor en un contenedor aparte | Despliegue simple; el frontend estático es casi gratis | Todo en un VPS propio: más barato, más operación |
| Mapas y distancias | OSRM sobre OpenStreetMap | Código abierto, sin costo por consulta | Google Maps: más preciso en zonas rurales, con costo por uso |
| Mensajería | WhatsApp Business Platform | Es el canal que ya usan productores y transportistas | SMS: más caro y menos usado |
| Facturación | Un PAC con API | Obligatorio para CFDI de retenciones | Ninguna: es requisito legal |

**Lo que se pierde al dejar Django.** FastAPI no trae panel de administración, autenticación ni capa de permisos; hay que elegirlos o construirlos. Por decisión de Fozz, el backend es solo una API REST que sirve al frontend React, sin interfaz gráfica propia; las pantallas del operador se construyen en React cuando hagan falta, y la autenticación viene de un proveedor administrado. A cambio, la API es más ligera, asíncrona y con tipos de punta a punta.

**El motor sigue separado aunque sea Python.** Si el motor termina en Python, sería tentador importarlo dentro de FastAPI. No conviene: corre procesos largos, tiene sus propias dependencias, su propia base y su propio versionado de corridas, y puede terminar en C++ o Rust. Se mantiene la frontera JSON descrita arriba.

## Seguridad y privacidad

- Permisos por organización en cada consulta (filtrado obligatorio en la capa de servicios; la organización sale del token de sesión, nunca de un parámetro que mande el cliente): cada organización solo ve sus pedidos, lotes y pagos.
- Ninguna tarjeta ni credencial bancaria pasa por ComercIA; todo lo maneja el proveedor de pagos.
- Aviso de privacidad y consentimiento al registrarse (ley federal de protección de datos personales en posesión de particulares).
- Datos personales separados de los transaccionales; exportaciones del piloto anonimizadas.
- Registro de cada acción del operador sobre datos de terceros.

## Lo que no se construye todavía

- Microservicios, colas distribuidas o infraestructura multi-región.
- Optimización en tiempo real o precios que cambian durante el día.
- Monedero o saldo propio (requiere licencia IFPE).
- Apps nativas de iOS y Android.
- Score crediticio o productos de datos para terceros.
- Seguimiento GPS en vivo de los vehículos (en el piloto basta con evidencia de recolección y entrega).

## Pendientes de arquitectura

- [x] Confirmado por Fozz: división del pago, canales, monolito modular y tracking sin Kafka (2026-12-26).
- [ ] Validar con el proveedor el cobro de varios pagos en un solo checkout y la cancelación conjunta.
- [ ] Elegir proveedor de autenticación y cola de tareas.
- [ ] Validar con Mercado Pago si existe split hacia varios destinatarios en México, y con Stripe si atiende plataformas mexicanas con Connect.
- [ ] Fusionar la frontera aplicación–motor con el contrato de corridas del motor (con Octavio).
- [ ] Elegir PAC y validar con un contador el flujo de retenciones.
- [ ] Definir regiones y hubs concretos del piloto cuando haya primeros productores y compradores.
- [x] Columnas del modelo de datos y estados de la operación: PR #14.
- [ ] Tiempos de expiración, disputa y recuperación: issue #10.
