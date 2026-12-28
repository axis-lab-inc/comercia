# ComercIA: análisis crítico del concepto

> Borrador vivo del whitepaper. Última actualización: 2026-12-26 · Autor: Fozz.
> Historial de cambios y contexto de cada actualización en [`docs/context/`](context/README.md).

## Resumen

ComercIA puede definirse como **una red de abasto que usa optimización sobre grafos para conectar a microproductores, compradores y transportistas, y que reparte el ahorro que genera entre los participantes**. La idea es sólida, pero hoy mezcla tres productos distintos (un marketplace, un motor logístico y un negocio de datos) y una contradicción de fondo que conviene resolver antes de escribir código.

- **"Quitar intermediarios" choca con "ganancias para intermediarios".** La versión coherente es quitar *intermediación que no agrega valor* (acaparadores, cadenas de reventa) y conservar la que sí lo agrega (transporte, acopio, crédito). Ganan cuatro partes: productor, consumidor final, transportista y ComercIA, que cobra por hacer la conexión.
- **La teoría de grafos es el diferenciador técnico, no el producto.** El MVP no necesita un optimizador global: basta con emparejar oferta y demanda en una zona y agrupar envíos en rutas compartidas. El optimizador crece con los datos.
- **"Ganancias dinámicas" necesita una regla explícita.** Propongo repartir el *ahorro logístico* (no el precio) con una regla simple y auditable, y estudiar Shapley como referencia de justicia en el whitepaper.
- **Los datos son la ventaja acumulativa, pero no el primer ingreso.** Sin transacciones reales no hay datos; el negocio inicial debe cobrar por el servicio y los datos deben convertirse en mejores rutas y precios antes que en un producto vendible.

La recomendación es acotar un piloto: un tipo de producto, una región, un puñado de productores, compradores y transportistas, y medir contra la cadena actual. Ese piloto es también el experimento del whitepaper.

## Las ideas, una por una

| Idea | Lo que tiene de fuerte | Riesgo o hueco | Cómo la aterrizaría |
| --- | --- | --- | --- |
| Quitar intermediarios | En perecederos la diferencia entre lo que cobra el productor y lo que paga el consumidor suele ser grande; hay margen real que recuperar | Contradice la idea de que los intermediarios ganen; además el intermediario hoy da crédito, acopio y garantía de volumen | Quitar intermediación *sin valor* y reemplazar sus funciones útiles (ver siguiente sección) |
| Teoría de grafos para conectar clientes, proveedores y transporte | Es el modelo natural del problema y es defendible técnicamente | Un optimizador global sin datos reales optimiza supuestos; el problema completo es NP-difícil | Empezar con emparejamiento y rutas compartidas en una zona; flujo de costo mínimo después |
| Ganancias para todas las partes | Es el argumento de venta: nadie entra a una red si pierde | Solo es posible si la red crea ahorro neto; si no, es redistribuir una pérdida | Medir el ahorro contra un escenario base y repartir solo ese ahorro |
| Ganancias dinámicas | Permite reaccionar a temporada, distancia, urgencia y escasez | Precios que cambian sin explicación destruyen confianza, sobre todo con microproductores | Regla pública con pocos parámetros; mostrar a cada parte por qué gana lo que gana |
| Manejar dinámicamente macros y micros | Puede ser un diferenciador si significa mezclar escalas | Se refiere al alcance geográfico de la transacción, de local a interestatal; mezclar ambas escalas complica el ruteo (ver sección *Macros y micros*) | Red de dos niveles: grafos locales por región y una red troncal entre hubs |
| Preparada para escalamiento | Correcto como principio | Diseñar para millones antes de tener diez usuarios es la forma más común de no lanzar | Escalar por regiones independientes; arquitectura simple al inicio |
| El procesamiento de datos es lo que escala | Cierto: el valor marginal crece con cada transacción | Los datos de microcomerciantes son escasos, sucios e informales | Diseñar la captura de datos dentro del flujo de uso, no como formulario extra |
| Los datos son la materia prima | Es una ventaja acumulativa difícil de copiar | Vender datos de usuarios vulnerables tiene riesgo legal y de confianza | Datos primero para mejorar el servicio; productos de datos agregados y anónimos después |
| Whitepaper con resultados contrastados | Da credibilidad ante inversionistas, gobierno y academia | Un whitepaper sin piloto es solo una propuesta | Diseñar el piloto como experimento desde el día uno |
| Nombre ComercIA | Corto, claro en español, sugiere comercio + IA | Revisar disponibilidad de marca y dominio | Búsqueda en IMPI y dominios antes de invertir en identidad |

## La tensión central: ¿quitar intermediarios o hacerlos ganar?

Las dos ideas solo conviven si se distingue entre **intermediarios que agregan valor** y **capas de reventa que solo capturan margen**. ComercIA no elimina la intermediación: la vuelve transparente y la paga por lo que aporta.

El intermediario tradicional (el "coyote", el acopiador, el mayorista de central de abasto) hace hoy cuatro trabajos que el productor pequeño no puede hacer solo:

1. **Logística:** junta volúmenes pequeños y los mueve.
2. **Liquidez:** paga al contado o adelanta dinero, aunque a precio bajo.
3. **Garantía de volumen y calidad:** el comprador grande no quiere tratar con 40 productores.
4. **Información de precio:** sabe dónde hay demanda.

Si ComercIA quita al intermediario sin cubrir esas cuatro funciones, el productor vuelve con él. Por eso la formulación que propongo es:

> **ComercIA reemplaza la cadena opaca de reventas por una red abierta donde cada participante (productor, transportista, centro de acopio, comprador) cobra por el servicio que presta, con precios visibles.**

Con esa definición, los que ganan son cuatro:

| Actor | Qué gana | Condición para que sea cierto |
| --- | --- | --- |
| Productor | Vende directo, sin la cadena de reventas | Recibe más de lo que le paga hoy el intermediario local, aunque venda más barato que el precio final de tienda |
| Consumidor final | Producto directo a mejor precio y con origen conocido | Paga menos que en el canal tradicional por igual calidad |
| Transportista | Rutas gestionadas y optimizadas, menos kilómetros vacíos | Su ingreso por kilómetro sube frente a sus viajes actuales |
| ComercIA | Una comisión por hacer la conexión | La comisión es una parte del ahorro (10%), no un cargo sobre el precio |

Un matiz sobre "el productor que venderá a menor precio": vender más barato que el precio de tienda está bien, pero el productor debe cobrar **más** que lo que le paga hoy el intermediario. Si no, no tiene motivo para cambiar. El hueco entre ambos precios es justo el margen que hoy se queda la cadena y que ComercIA redistribuye.

ComercIA es explícitamente un intermediario nuevo, pero transparente: su margen es público y solo existe si la red ahorra. Conviene decirlo así desde el whitepaper, porque es lo primero que preguntará cualquier inversionista o productor.

## El modelo de grafos

ComercIA se modela como **una red de flujo**: los productores son fuentes, los compradores son destinos, los centros de acopio (y los procesadores y empacadoras, ver *Quién procesa el café*) son nodos intermedios y cada ruta de un transportista es una arista con costo, capacidad y tiempo. Encontrar "la mejor conexión" es decidir cuánto producto pasa por cada arista.

```mermaid
flowchart LR
    P["Productores<br/>oferta, ubicación, temporada<br/>precio piso"]
    A["Acopio y consolidación<br/>junta lotes chicos<br/>capacidad y horario"]
    C["Compradores<br/>demanda, ubicación<br/>ventana de entrega"]
    O["Optimizador de ComercIA<br/>empareja oferta y demanda (matching)<br/>elige el flujo más barato (flujo de costo mínimo)<br/>arma rutas compartidas (VRP)"]
    P -- flete --> A
    A -- flete --> C
    P -. "ruta directa, si conviene" .-> C
    O -. asigna .-> P
    O -. asigna .-> A
    O -. asigna .-> C
```

El optimizador combina tres problemas clásicos, que conviene introducir en fases y no todos a la vez:

| Fase | Problema | Qué resuelve | Herramienta típica |
| --- | --- | --- | --- |
| 1. Piloto | Emparejamiento bipartito (asignación) | Qué productor surte a qué comprador, minimizando distancia o costo | Algoritmo húngaro, o programación lineal |
| 1. Piloto | Ruteo de vehículos con capacidad y ventanas de tiempo (CVRPTW) | Qué transportista recoge qué lotes y en qué orden | Google OR-Tools, distancias de OSRM sobre OpenStreetMap |
| 2. Varias zonas | Flujo de costo mínimo con nodos de acopio | Cuándo conviene consolidar en un acopio y cuándo ir directo | Solvers de flujo en redes (OR-Tools, NetworkX para prototipos) |
| 3. Red madura | Recogida y entrega con múltiples transportistas y precios dinámicos | Optimizar la red completa con demanda pronosticada | Heurísticas y metaheurísticas; el problema exacto es NP-difícil |

**Lo que hace interesante el caso de ComercIA** es que las aristas no son camiones propios sino transportistas independientes que ya hacen viajes. Muchos regresan vacíos: aprovechar ese viaje de regreso o ese espacio libre es el ahorro más barato que existe, y es donde se origina el excedente que se reparte.

**Advertencia:** un optimizador sin datos reales optimiza supuestos. Los costos de arista (flete por kilómetro, tiempos, mermas) deben venir del piloto, y el modelo debe recalibrarse con cada semana de operación.

## Ganancias dinámicas y reparto justo

La forma de que ganen todas las partes es **repartir el ahorro que la red genera frente a la cadena actual**, no negociar el precio cada vez. Si no hay ahorro, no hay nada que repartir, y eso es una señal honesta de que esa ruta o ese producto no conviene.

**Paso 1: medir el excedente.** Para cada pedido o lote se compara el costo total por la cadena actual contra el costo por ComercIA:

```math
S = C_{\text{base}} - C_{\text{ComercIA}}
```

donde C incluye precio al productor, flete, mermas y tiempo. C_base es el dato más difícil de obtener y el más importante para el whitepaper.

**Paso 2: repartir S.** Tres opciones, de la más simple a la más rigurosa:

| Regla | Cómo funciona | Ventaja | Problema |
| --- | --- | --- | --- |
| Porcentajes fijos | **Regla del piloto:** 35% comprador, 20% productor, 35% transportista, 10% ComercIA (entrada 0054) | Fácil de explicar y auditar | No refleja quién aportó más al ahorro |
| Proporcional al costo evitado | Cada parte recibe según cuánto de su costo propio redujo la red | Intuitiva y razonablemente justa | Se puede manipular inflando el costo base declarado |
| Valor de Shapley | Cada parte recibe su contribución marginal promedio a todas las coaliciones posibles | Es el estándar académico de justicia en logística colaborativa | Costoso de calcular con muchos actores; se aproxima por muestreo |

El valor de Shapley se usa mucho en la literatura de cooperación horizontal entre transportistas para repartir ahorros de rutas compartidas ([ejemplo: análisis en Reino Unido, Heriot-Watt](https://researchportal.hw.ac.uk/en/publications/allocating-cost-in-horizontal-collaboration-an-analysis-of-the-uk/)). Es buen material para el whitepaper: puedes comparar la regla simple contra Shapley y mostrar cuánto se desvían.

**Paso 3: lo dinámico.** Lo que cambia con el tiempo no es la regla sino sus entradas: temporada, distancia, ocupación del camión, urgencia, escasez. Tres salvaguardas para que lo dinámico no destruya confianza:

- **Precio piso para el productor:** nunca recibe menos de lo que le pagaría el intermediario local ese día. Para que una ruta opere por ComercIA debe recibir al menos 1.5 veces esa cantidad (condición de entrada, ver «Comisión de ComercIA»).
- **Explicación en cada pago:** "ganaste X porque tu lote completó una ruta que ya iba a la ciudad".
- **Reglas versionadas y públicas:** si cambia la fórmula, todos lo saben antes.

El piloto arranca con porcentajes fijos y precio piso, y calcula Shapley en paralelo solo para el análisis.

**Por qué 35% para el transportista.** Sin transportistas dispuestos, la mercancía no se mueve, y con productos frescos se echaría a perder. Por eso recibe, además de su cotización completa, la misma parte del ahorro que el comprador. El productor recibe un porcentaje menor, pero sobre un piso que ya es al menos 1.5 veces lo que le paga el intermediario. El piloto debe medir si ese reparto le conviene de verdad al productor.

## Mercado B2B y máquina de estados

La formación de una operación se modelará como una **puja combinatoria restringida**, no como trading financiero ni especulación. La puja aplica a compradores con pedidos de volumen (cafeterías, procesadores, comercios). El consumidor final no puja: compra paquetes chicos a un precio publicado, que el sistema calcula con las mismas restricciones.

En una combinación elemental participan un comprador j, un vendedor i y un transportista k. El vendedor es el dueño del café: un productor o cooperativa, o un procesador o empacadora que ya lo compró (ver *Quién procesa el café*):

- b_j: oferta máxima del comprador.
- a_i: precio piso del grano. Cuando vende el productor, por la condición de entrada de «Comisión de ComercIA», a_i ≥ 1.5 · p_i^int, donde p_i^int es lo que le pagaría el intermediario local por la misma cantidad. Si el café se vende procesado, la cantidad que cuenta es la de pergamino que se usó, no la que queda después de la merma. Si el productor declara un piso mayor, se usa el suyo. Cuando vende un procesador o una empacadora, a_i es el piso que declara: la regla de 1.5 veces ya protegió al productor en la operación en que vendió el grano.
- q_k: cotización del transportista, que es también su remuneración mínima.
- t_i: costo de procesar el café (tostado, molido, empaque), que recupera el propio vendedor. No es un pago a un tercero. Vale 0 si se vende sin procesar.

La combinación es económicamente viable cuando el máximo del comprador cubre los mínimos de todos:

```math
b_j \ge a_i + t_i + q_k
```

además de cumplir calidad, cantidad, capacidad, ubicación y ventanas de tiempo. El excedente es lo que sobra:

```math
S_{ijk} = b_j - (a_i + t_i + q_k)
```

S se reparte entre los cuatro con fracciones que suman 1: β_c = 0.35 (comprador), β_p = 0.20 (vendedor), β_t = 0.35 (transportista) y β_m = 0.10 (ComercIA). La parte del comprador es un descuento sobre su máximo, así que paga:

```math
P_j = b_j - \beta_c\, S_{ijk}
```

El vendedor recibe a_i + t_i + β_p · S; el transportista, q_k + β_t · S, y ComercIA, β_m · S. La suma es exactamente P_j. ComercIA no cobra nada más: **no hay una comisión sobre el precio** (entrada 0054, que sustituye la fórmula de las entradas 0017, 0038 y 0045). En centavos se redondean hacia abajo el descuento, la parte del transportista y la de ComercIA, y el vendedor recibe el resto, para que la cuenta siempre cierre.

La regla es la misma si el vendedor compró antes ese café en ComercIA (un procesador o una empacadora): lo que pagó ya está dentro del piso a_i que declara, así que solo se reparte el ahorro nuevo de esa venta. Si no se cumple la condición de viabilidad, la operación no se hace por ComercIA.

Estos porcentajes dicen cómo se reparte el excedente **después** de elegir una combinación. No son los pesos con que el motor la elige: el clearing busca el mayor excedente total.

La combinación elemental es una simplificación: con consolidación de cargas (paso 6 del flujo), una ruta lleva lotes de varios productores a varios compradores, y el clearing elige conjuntos de combinaciones que comparten capacidad. Esa generalización se diseña en el issue #10.

El clearing no debe maximizar precio o comisión de forma aislada. Debe seleccionar el conjunto de combinaciones factibles que optimice el excedente total bajo las protecciones declaradas: precio piso del productor, precio máximo del comprador, cotización mínima del transportista, capacidad, servicio y reglas de concentración. La función objetivo y sus pesos serán versionados y evaluados mediante simulaciones reproducibles antes de operar.

La primera versión debe admitir pujas selladas por ronda, vencimiento explícito, reglas de desempate deterministas y explicación de la asignación. Una subasta continua puede estudiarse después, cuando existan liquidez y datos reales suficientes.

La operación tendrá una máquina de estados auditable:

`BORRADOR → ABIERTA → EN_PUJA → CLEARING → RESERVADA → CONFIRMADA → EN_TRANSITO → ENTREGADA → LIQUIDADA`

También podrá terminar en `EXPIRADA`, `CANCELADA` o `EN_DISPUTA`. Cada transición conservará actor, comando o evento, fecha UTC, versión de reglas, correlación e identificador idempotente. Una transición inválida no cambia el estado; la recuperación crea un nuevo evento y no reescribe el historial.

El comprador, productor y transportista son los actores económicos principales. ComercIA es el coordinador del mercado y cobra por el servicio; cooperativas, centros de acopio y proveedores de pago pueden agregarse como actores de servicio. El procesador y la empacadora no son actores de servicio: son compradores en una operación y vendedores en la siguiente. El diseño detallado se sigue en el [issue #10](https://github.com/droidark/comercia/issues/10).

## Macros y micros

"Macros y micros" se refiere al **alcance geográfico de la transacción**: desde una venta local en la misma ciudad hasta una que cruza varios estados. Las dos escalas conviven en la misma red, y el optimizador decide pedido por pedido cuál conviene.

| Escala | Ejemplo con café | Cómo se mueve | Problema de grafos | Costo dominante |
| --- | --- | --- | --- | --- |
| Micro (local) | Productor de Xalapa vende a una cafetería de Xalapa | Transportista local o el propio productor, el mismo día | Emparejamiento y ruteo con ventanas de tiempo | Última milla |
| Regional | Sierra Norte de Puebla a Puebla capital o CDMX | Camión compartido, consolidación en un centro de acopio | Flujo de costo mínimo con nodos de acopio | Consolidación y flete |
| Macro (interestatal) | Chiapas a Monterrey | Carga consolidada, paquetería o tramos encadenados con varios transportistas | Ruteo de dos niveles: red troncal entre hubs y reparto local en cada extremo, con transbordos | Flete troncal, tiempo y seguro |

Esto convierte el modelo en una **red de dos niveles**: grafos locales por región (micro) conectados por una red troncal entre hubs (macro). Es la arquitectura que usan las paqueterías y encaja con escalar región por región.

El manejo dinámico consiste en que un mismo lote puede venderse localmente si hay comprador cerca, o subir a la red troncal si en otro estado pagan más, siempre que la diferencia de precio cubra el flete extra. Esa comparación, hecha en cada pedido, es lo que el optimizador automatiza.

## Los datos como materia prima

Los datos son la ventaja que se acumula, pero llegan **después** de las transacciones: sin pedidos reales no hay datos que procesar. El orden correcto es servicio → transacciones → datos → mejores rutas y precios → más usuarios.

**Qué datos genera ComercIA de forma natural:**

- Precios reales pagados por producto, zona y fecha (hoy casi nadie los tiene a nivel micro).
- Rutas, tiempos y costos reales de flete.
- Oferta estacional por productor y región.
- Patrones de demanda de comercios pequeños.
- Historial de cumplimiento de cada participante (base para un score de confianza o de crédito).

**Cómo se monetizan, en orden de riesgo creciente:**

1. **Uso interno:** mejores predicciones de demanda y rutas. Riesgo nulo, y es lo que hace funcionar los grafos.
2. **Devolución a los usuarios:** "tu café se paga mejor en esta zona los jueves". Aumenta la retención.
3. **Índices agregados y anónimos:** precios regionales para gobierno, academia o aseguradoras.
4. **Score crediticio:** alianzas con financieras para dar crédito a microproductores. Muy valioso y muy regulado.
5. **Venta de datos individuales:** no lo recomiendo; rompe la confianza de la base.

**Riesgos a cuidar:** consentimiento informado y aviso de privacidad (en México aplica la ley de protección de datos personales en posesión de particulares); datos informales y sucios, que obligan a diseñar captura sencilla (WhatsApp, fotos, voz) en lugar de formularios; y el arranque en frío, que se resuelve empezando en un nicho pequeño donde los datos se vuelven útiles pronto.

## Escalabilidad

Lo que debe escalar es el **procesamiento de datos y la optimización**, no la operación física. Los casos de la sección siguiente muestran que las plataformas que escalaron camiones, bodegas y empleados antes de tener margen por pedido fueron las que cerraron.

**Principios que sí conviene fijar desde el inicio:**

- **Asset-light:** ComercIA no tiene camiones ni bodegas; los transportistas y acopiadores son participantes de la red.
- **Escalar por regiones:** cada región es un grafo casi independiente. Crecer es replicar una región que ya funciona, no hacer más grande un solo grafo.
- **Optimización por lotes primero:** resolver rutas cada noche o cada pocas horas es mucho más barato y robusto que en tiempo real, y basta para productos de ciclo diario o semanal.
- **Datos con esquema estable:** guardar cada transacción con producto, cantidad, precio, origen, destino, tiempos y costo. Ese esquema es la materia prima; cambiarlo después es caro.
- **Unit economics positivos por pedido** antes de cualquier expansión.

**Lo que no conviene hacer pronto:** microservicios, blockchain, infraestructura multi-región o un optimizador global en tiempo real. Una base de datos relacional con extensión geoespacial y un solver de rutas de código abierto alcanzan para miles de pedidos diarios.

## Plataformas comparables

El patrón es claro: **las plataformas con mucho capital que operaron su propia logística cerraron; las que sobreviven son ligeras y se enfocan en un nicho**. ComercIA debe aprender de los primeros y parecerse a los segundos.

| Plataforma | Qué hacía | Resultado | Lección para ComercIA |
| --- | --- | --- | --- |
| [Frubana](https://www.elcolombiano.com/negocios/historia-detras-cierre-frubana-y-merqueo-colombia-america-latina-LP29733329) (Colombia, México, Brasil) | Marketplace mayorista de frutas y verduras para restaurantes y tiendas, con logística propia; levantó cerca de US$271 millones | Salió de Colombia y México en febrero de 2024 y cerró Brasil, su último mercado, en julio de 2025 | Costos logísticos altos y dependencia de nuevas rondas; crecer rápido antes de tener margen |
| [Twiga Foods](https://agfundernews.com/twigas-demise-underscores-the-need-for-new-financing-models-in-african-agrifoodtech) (Kenia) | De la granja al kiosco: conectaba pequeños productores con microcomercios, con bodegas y flota propias; levantó cerca de US$185 millones | Su operadora entró en administración en agosto de 2026 | Mover producto barato de muchos productores chicos a muchos comercios chicos no dejó margen con activos propios |
| [Jüsto](https://dplnews.com/justo-culmina-desescalada-en-latinoamerica-y-cierra-operaciones-en-mexico/) (México) | Supermercado 100% digital; levantó más de US$290 millones entre 2019 y 2024 | Cerró en México el 15 de diciembre de 2025 | El canal digital no basta si la operación física no es rentable |
| [Nuup](https://mexiconewsdaily.com/news/entrepreneurs-platform-links-small-agricultural-producers-with-buyers) (México) | Empresa social que conecta pequeños productores con compradores y les dice qué calidad y empaque piden | En 2018 trabajaba con poco más de 6,000 productores en 17 estados | El valor también está en la información de mercado, no solo en la transacción |
| [Earth-IoT / Don Asesor](https://expansion.mx/tecnologia/2026/07/15/earth-iot-startup-mexicana-que-es-uber-del-campo) (Puebla) | Asesoría agronómica con IA, sensores y satélite, por suscripción; estaciones compartidas entre 25 productores | 747 productores activos en pilotos (julio 2026) | Modelo de datos + suscripción, con costo compartido entre vecinos; posible aliado o fuente de datos de oferta |

Ninguna de ellas hace lo que ComercIA propone en su núcleo: **orquestar transportistas independientes** y **repartir el ahorro de forma explícita**. Ese es el hueco a defender. Consultadas en diciembre de 2026.

## El whitepaper como experimento

El whitepaper vale si contrasta **la cadena actual contra la red ComercIA con datos de un piloto real**, no con simulaciones solamente. Por eso conviene diseñar el piloto como experimento desde antes de programar.

**Hipótesis a probar:**

1. H1: la red reduce el costo total por kilo entregado frente a la cadena actual.
2. H2: el productor recibe un precio mayor que el del intermediario local.
3. H3: el transportista mejora su ocupación y su ingreso por kilómetro.
4. H4: el comprador paga igual o menos con igual o mejor calidad.
5. H5: la regla de reparto simple se aproxima al valor de Shapley dentro de un margen aceptable.

**Métricas:** precio al productor, precio al comprador, costo de flete por kilo y por kilómetro, ocupación del vehículo, merma, tiempo de entrega, retención de participantes y error de la referencia del piso (abajo).

**Diseño:** línea base de 4 a 8 semanas registrando la cadena actual en la región elegida; luego operación con ComercIA el mismo periodo; además, una simulación que corra el optimizador sobre los datos de la línea base para estimar el ahorro máximo teórico.

**Error de la referencia del piso.** La referencia es 1.5 veces lo que paga el intermediario local. Durante la línea base se compara con el precio mínimo que cada productor dice que aceptaría, por zona, calidad y fecha. De ese error depende si conviene poner un tope a los pisos declarados en la puja; hasta medirlo no hay tope automático (entradas 0058 y 0059).

**Estructura sugerida del documento final:**

1. Resumen
2. El problema: la cadena de abasto de microproductores y su margen perdido
3. Trabajo relacionado: plataformas comparables y literatura de logística colaborativa
4. Modelo: grafo, optimización y reparto del excedente
5. Arquitectura de datos y privacidad
6. Piloto: región, participantes y metodología
7. Resultados: línea base contra ComercIA contra óptimo simulado
8. Discusión, límites y escalamiento
9. Modelo de negocio

## Caso de arranque: café

El café es un buen candidato para el piloto: tiene un problema de precio documentado, mucha intermediación y un producto que aguanta viajes largos, lo que permite probar la escala local y la interestatal. No es una decisión tomada, pero el análisis apunta a que encaja.

**Alcance tentativo del piloto:** productores de Veracruz y Chiapas, vendiendo a dos tipos de comprador: consumidores finales que buscan café de calidad, y cafeterías que revenden al menudeo con buen margen. Las dos regiones están relativamente cerca entre sí, lo que permite consolidar cargas antes de la ruta larga hacia las ciudades compradoras (escala macro del modelo).

**El problema hoy:**

- El arábica en Nueva York cayó 21.1% entre el cierre de 2025 y el 27 de noviembre de 2026, a 275.25 centavos de dólar por libra ([Expansión](https://expansion.mx/empresas/2026/11/28/caida-precios-cafe-presiona-productores-mexicanos-nestle)).
- Nestlé compra cerca de una cuarta parte de la producción nacional, y los productores venden a través de cooperativas, centros de acopio o intermediarios locales. Los pequeños, sin almacén ni financiamiento, son los que menos poder de negociación tienen (misma fuente).
- La nueva ley del café, publicada en el DOF el 22 de diciembre de 2025, reconoce la "fuerte intermediación" y crea un Sistema Nacional de Información de la Cafeticultura y precios de referencia no vinculantes ([Excélsior](https://www.excelsior.com.mx/nacional/nueva-ley-cafe-mexico-sector-cafetalero-1)).

**Por qué encaja con ComercIA:**

- El café verde o tostado no es perecedero en días, así que tolera rutas interestatales y consolidación.
- Los precios de referencia de la ley sirven como precio piso público para el productor, y el sistema de información puede ser fuente de datos.
- El consumidor de café de especialidad paga por origen y trazabilidad, que ComercIA genera de forma natural.

**Riesgos propios del café:**

- Precio muy volátil: la regla de reparto debe aguantar caídas de 20% en un año.
- La calidad varía por lote; hace falta una clasificación mínima (taza, humedad, tipo) para que el comprador confíe.
- Ya existen cooperativas y esquemas de comercio justo; pueden ser competencia o los primeros aliados.
- Vender al consumidor final implica muchos paquetes chicos; vender a cafeterías y procesadores implica pocos pedidos grandes. Como el piloto atiende a ambos, el modelo debe soportar desde el inicio paquetería para consumidores y carga consolidada para cafeterías.

## Cobro y medios de pago

Hay dos preguntas distintas que conviene separar: **cómo gana dinero ComercIA** (el modelo de negocio) y **cómo se mueve el dinero** entre comprador, productor y transportista (los medios de pago). PayPal, CoDi o tarjetas responden la segunda. La primera se resuelve así: ComercIA no le cobra aparte a nadie, sino que **retiene su comisión automáticamente** al repartir cada pago. El comprador paga una vez; el sistema separa la parte del productor, la del transportista y la de ComercIA.

**La recomendación:** usar un proveedor de pagos ya autorizado que ofrezca pagos divididos para marketplaces (por ejemplo Mercado Pago, Stripe o PayPal), de modo que **ComercIA nunca guarde el dinero de los usuarios**. Así no necesita licencia financiera propia, y el proveedor se encarga de la seguridad de las tarjetas.

| Medio | Qué implica para ComercIA | Regulación que le toca a ComercIA |
| --- | --- | --- |
| Tarjetas de crédito y débito | Se aceptan a través del proveedor de pagos, con su checkout | Ninguna licencia propia si el proveedor procesa el cobro; el proveedor cumple las normas de seguridad de tarjetas |
| PayPal | Útil para consumidores finales; menos común entre productores | Ninguna licencia propia; PayPal opera en México como entidad regulada |
| SPEI, CoDi y DiMo | Transferencias bancarias inmediatas y sin costo para el usuario; buenas para cafeterías y para pagar a productores | Ninguna licencia propia si se reciben en la cuenta de un proveedor o en una cuenta empresarial. CoDi tiene adopción baja y desde marzo de 2026 se discute fusionarlo con DiMo, sin confirmación oficial ([El CEO](https://elceo.com/economia/codi-y-dimo-se-fusionan-esto-es-lo-que-se-sabe-del-impulso-a-la-digitalizacion-de-pagos-en-mexico/)) |
| Saldo o monedero propio en ComercIA | Guardar dinero de usuarios dentro de la app | Requiere autorización de la CNBV como institución de fondos de pago electrónico (IFPE): de 12 a 24 meses y capital mínimo de 500,000 a 700,000 UDI ([Nuvei](https://www.nuvei.com/es/posts/how-to-obtain-a-cnbv-payment-license-in-mexico-for-fintech-and-digital-payment-operations)). Evitarlo en esta etapa |

Descartar el efectivo al inicio es razonable, pero tiene un costo: muchos pequeños productores cobran hoy en efectivo y el intermediario les paga al momento. Pagarles por transferencia el mismo día de la entrega es parte de lo que ComercIA debe igualar. Eso ocurre cuando el comprador confirma que el café llegó bien; si no responde, el pago sale a las 48 horas (ver [máquina de estados](maquina-de-estados.md#pago-al-productor)).

**La obligación fiscal es más pesada que la de pagos.** Como plataforma de intermediación, en 2026 ComercIA tendría que retener a cada vendedor 2.5% de ISR (20% si no da su RFC) y 50% del IVA (hasta 100% en algunos casos), emitir CFDI por esas retenciones e informar al SAT ([IDC](https://idconline.mx/fiscal-contable/2026/04/17/plataformas-digitales-2026-el-nuevo-alcance-fiscal-para-personas-morales)). Para un cafetalero sin RFC, perder 20% del pago anula cualquier ventaja de precio, así que el registro de productores debe incluir ayuda para obtener su RFC. Conviene validar con un contador cómo aplica esto al café y si la venta de transporte entra en el mismo esquema.

## Comisión de ComercIA

No hay un dato público confiable del margen exacto de los intermediarios del café en Veracruz y Chiapas, pero sí del tamaño de la brecha: **el productor recibe entre 5% y 10% de lo que paga el consumidor final**, según el PNUD citado por Alerta Chiapas ([CAFESSIO, agosto 2026](https://cafessio.com/noticias/chiapas-exportacion-record-precio-al-productor/)). Esa brecha no es toda ganancia de intermediarios: incluye beneficio, tostado, empaque, transporte y venta al menudeo.

| Dato | Valor | Fuente |
| --- | --- | --- |
| Parte del precio final que recibe el productor en Chiapas | 5% a 10% | [CAFESSIO](https://cafessio.com/noticias/chiapas-exportacion-record-precio-al-productor/) |
| Precio al productor por café pergamino, Pantepec, Chiapas (encuesta 2019) | 25 a 30 pesos por kg | [Revista Mexicana de Ciencias Agrícolas](https://www.scielo.org.mx/scielo.php?script=sci_arttext&pid=S2007-09342022001000101) |
| Pergamino orgánico vendido en grupo, Desarrollo Sustentable de la Cuenca del Grijalva | 81 pesos por kg | [PNUD, julio 2023](https://www.undp.org/es/node/405621) |
| Mismo café tostado, molido y empacado, venta directa | 170 a 180 pesos por kg | [PNUD, julio 2023](https://www.undp.org/es/node/405621) |
| Participación de Chiapas en la producción nacional | cerca de 41%, unas 180,000 familias | [CAFESSIO](https://cafessio.com/noticias/chiapas-exportacion-record-precio-al-productor/) |

**Lo que muestran los datos:** el salto de precio más grande no ocurre al quitar un revendedor, sino al **transformar** el café (tostar, moler, empacar) y venderlo directo. Por eso el grafo de ComercIA necesita nodos intermedios entre productor y comprador: el **procesador** y, a veces, la **empacadora**.

### Quién procesa el café

La regla es una: **cada etapa la hace quien es dueño del café en ese momento, y si el café cambia de manos hay otra operación de compraventa**. Nadie cobra por hacer una etapa sobre café ajeno. El tueste no es un negocio aparte, sino un paso del proceso de producción. El empaque sí puede hacerlo otra empresa, pero esa empacadora compra el café ya listo para empacar y después lo vende. Hay cuatro formas:

| Quién procesa | Cómo se ve en ComercIA | Qué recibe el productor |
| --- | --- | --- |
| El productor o la cooperativa | Una operación: vende el café ya procesado | Su piso, el costo de procesar y su parte del excedente |
| Un procesador que compra el grano | Dos operaciones: primero le compra el grano al productor; después vende el producto terminado | Su piso de al menos 1.5 veces lo del intermediario y su parte del excedente de la primera venta |
| Un procesador y, después, una empacadora | Tres operaciones: grano del productor al procesador, café listo para empacar del procesador a la empacadora, y producto empacado de la empacadora al comprador | Lo mismo que en la fila anterior: su piso y su parte en la primera venta |
| El comprador (una cafetería que tuesta) | Una operación: compra el grano sin procesar | Su piso y su parte del excedente de esa venta |

**La merma no la absorbe el productor sin verlo.** El café pierde peso al procesarse. Por eso el piso de un café procesado por el productor se calcula sobre el pergamino que se usó. Ejemplo ilustrativo: si 100 kg tostados salieron de 125 kg de pergamino y el intermediario paga 60 pesos por kg, el piso es 1.5 × 60 × 125 = 11,250 pesos (112.50 por kg tostado), y no 9,000. A eso se suma el costo de procesar.

**Consecuencia para el productor:** cuando otro compra el grano, el valor que agregan el proceso y el empaque se queda con quien los hace. El productor no recibe parte de las ventas posteriores: al aceptar el pago por su grano, esa venta queda cerrada (entrada 0044). Su protección es el piso de esa primera venta. Además, cada operación lleva su propio flete, así que una cadena más larga deja menos margen para repartir. ComercIA recibe el 10% del ahorro de cada venta, no un porcentaje del precio. Al productor le conviene más procesar y vender por su cuenta, y por eso el piloto empieza con organizaciones que ya lo hacen (ver *Cómo conseguir los primeros productores*).

**De qué café responde ComercIA.** ComercIA coordina las ventas, los pagos y el transporte de todas las etapas que ocurren dentro de la red; el trabajo lo hace cada dueño del café. Responde por lo que se vende dentro, y no le toca investigar lo que pasó antes. Lo que no puede hacer es prometer lo que no sabe: si un procesador trae grano comprado fuera, no se puede afirmar de qué finca viene ni que al productor se le pagó bien. Por eso:

- **En el piloto** solo entra café vendido por quien lo produjo, o por la cooperativa de esos productores. Un procesador o una empacadora venden únicamente café que compraron en ComercIA.
- **Después**, si conviene aceptar café de fuera, se mostrará como «origen no verificado», sin que ComercIA tenga que rastrearlo.

Este modelo parte del conocimiento de Fozz sobre el proceso. Una búsqueda breve en diciembre de 2026 no encontró en Veracruz y Chiapas un negocio que claramente tueste café ajeno como único servicio; lo que se anuncia como «maquila» puede ser marca blanca, es decir, café propio con la marca del cliente ([ejemplo en Coatepec](https://cieloabiertocafe.com/maquila)). No es una prueba de que no exista: se confirma con las primeras cooperativas.

### Cuánto cobra ComercIA

**ComercIA recibe el 10% del ahorro que genera cada venta** (decidido por Fozz, entrada 0054). Se retiene al repartir el pago. Sustituye la hipótesis anterior de cobrar de 10% a 15% del precio de venta.

- **Si no hay excedente, no se cobra.** El excedente es lo que sobra entre el máximo del comprador y los mínimos del vendedor y del transportista.
- **Es menos dinero por venta.** En el ejemplo de la base de datos, la cafetería paga 12,670 MXN y ComercIA recibe 380, cerca del 3%. Con la hipótesis anterior recibía 1,326. Hay que comprobar que alcance para operar, empezando por lo que cobre el proveedor de pagos.
- **Si el mismo café se vende varias veces,** cada venta reparte solo su propio ahorro, así que no se cobra dos veces por lo mismo.
- **Condición de entrada:** que el productor reciba al menos 1.5 veces lo que le pagaría el intermediario local por la misma cantidad de café. Si no se cumple, no se vende por ComercIA.
- **El mismo porcentaje para todos los compradores** en el piloto. La regla está versionada, así que puede cambiar para cafeterías o consumidores si los datos lo muestran.

Partir del margen de los intermediarios es lo correcto, y es justamente lo que mide la línea base del piloto: registrar durante 4 a 8 semanas cuánto recibe el productor, cuánto paga el comprador y quién se queda la diferencia. Con ese dato el reparto se recalibra.

## Cómo conseguir los primeros productores

Sin contactos en la zona, el camino más corto es **entrar por organizaciones que ya agrupan productores**, no productor por productor. Una sola cooperativa puede aportar decenas de productores, volumen consolidado y alguien que ya sabe facturar.

1. **Organizaciones que ya tuestan y venden directo.** Son las que más rápido entienden el valor de ComercIA, porque ya tienen producto terminado y les falta mercado y logística. Ejemplos en Chiapas apoyados por el PNUD: Lekil-Kuxlejal (San Juan Cancuc), Batsil Winik (Tenejapa), CEDECOT (San Juan Cancuc y Chilón) y Desarrollo Sustentable de la Cuenca del Grijalva ([PNUD](https://www.undp.org/es/node/405621)).
2. **Instituciones del sector:** el Instituto del Café de Chiapas, la Comisión Nacional que crea la nueva ley del café, y las secretarías de desarrollo rural de Veracruz y Chiapas. Suelen tener padrones de productores y programas de comercialización.
3. **Academia:** universidades y centros de investigación con trabajo de campo en café, como la Universidad Veracruzana o El Colegio de la Frontera Sur (ECOSUR). Pueden presentar productores y ser coautores del whitepaper.
4. **Por el lado del comprador:** cafeterías de especialidad que ya compran directo a fincas. Preguntarles a quién le compran es una forma rápida de llegar a productores con buena calidad.
5. **Eventos del sector:** ferias y concursos de café de especialidad, donde productores y compradores ya están en el mismo lugar.

**Qué ofrecerles en el primer contacto:** no una app, sino un resultado concreto: "vendemos tu café tostado a cafeterías de otra ciudad, te pagamos por transferencia el mismo día en que el comprador confirme la entrega, o a más tardar a las 48 horas, y te ayudamos con el RFC". La app puede empezar siendo una hoja de cálculo y WhatsApp mientras se valida que alguien compra.

## Decisiones y preguntas abiertas

- [x] Macros y micros: alcance geográfico de la transacción, de local a interestatal.
- [x] Quiénes ganan: productor, consumidor final, transportista y ComercIA.
- [x] Producto de arranque, tentativo: café.
- [x] Región tentativa: Veracruz y Chiapas.
- [x] Compradores: consumidores finales y cafeterías.
- [x] Medios de pago: digitales (tarjeta, PayPal, transferencia), sin efectivo; comisión retenida al repartir el pago.
- [x] Comisión: 10% del ahorro de cada venta, sin comisión sobre el precio (entrada 0054; sustituye la hipótesis de 10% a 15% del precio).
- [x] El café lo procesa su dueño; si cambia de manos, hay otra operación. No hay un actor que solo tueste, y la empacadora compra el café antes de empacarlo (entrada 0041).
- [x] El productor que vende su grano no participa en las ventas posteriores de ese café (entrada 0044).
- [x] En ventas encadenadas, cada venta reparte solo su propio ahorro (entrada 0054; sustituye la regla de la 0045).
- [x] En el piloto solo entra café vendido por quien lo produjo (entrada 0045).
- [ ] Preguntar a las primeras cooperativas quién procesa y quién empaca su café, cuánto cuesta y cuánta merma tiene.
- [ ] Contactar a 2 o 3 organizaciones de productores que ya tuesten y vendan directo.
- [ ] Contactar a 3 a 5 cafeterías de especialidad como primeros compradores.
- [ ] ¿El whitepaper es para inversionistas, para una convocatoria pública o académica, o para validar la idea?
- [ ] Validar con un contador las retenciones de ISR e IVA para café y transporte.
- [x] Negociación: puja combinatoria restringida para compradores de volumen; el consumidor final compra a precio publicado (hipótesis, entradas 0016 y 0017).
- [ ] ¿Qué mecanismo de clearing inicial (pujas selladas por ronda, regla de pago, desempates)? Se decide con simulaciones, issue #10.
- [x] Reparto del excedente en el piloto: 35% comprador, 20% productor, 35% transportista, 10% ComercIA (entrada 0054).
- [x] Pisos inflados: medir primero el error de la referencia en el piloto; sin tope automático hasta entonces (entrada 0059).
- [ ] ¿Alcanza el 10% del ahorro para operar, incluido lo que cobre el proveedor de pagos? ¿Quién paga ese cobro?
