# Base de datos de la aplicación ComercIA

> Borrador vivo. Última actualización: 2026-12-26 · Autor de la petición: Fozz.
> Estado: diseño, sin código ni migraciones escritas. Contexto del cambio en [`docs/context/0019-diseno-base-de-datos.md`](context/0019-diseno-base-de-datos.md), [`0020-diagrama-base-de-datos.md`](context/0020-diagrama-base-de-datos.md), [`0040-varias-cooperativas-y-comision.md`](context/0040-varias-cooperativas-y-comision.md), [`0043-procesador-y-origen-del-lote.md`](context/0043-procesador-y-origen-del-lote.md), [`0047-comision-encadenada-en-la-base.md`](context/0047-comision-encadenada-en-la-base.md) y [`0049-transiciones-alineadas.md`](context/0049-transiciones-alineadas.md).
> Parte de la arquitectura propuesta en el PR #13 (`docs/architecture.md`, entrada 0018) y de la máquina de estados del mercado B2B (PR #11 y #12, entradas 0016 y 0017, issue #10).

## Resumen

Una sola base **PostgreSQL con PostGIS** para la aplicación, separada de la base del motor matemático (solo se hablan por el contrato JSON). Dentro de ella, **un esquema de Postgres por módulo** del monolito, para que la separación de módulos se vea también en la base. El centro del diseño es la **operación**: la unidad que recorre la máquina de estados `BORRADOR → … → LIQUIDADA`. Cada cambio de estado se guarda como un **evento inmutable**, y la base solo acepta transiciones que estén en un catálogo de transiciones válidas.

Los cambios de esquema se versionan con **Flyway** (archivos SQL numerados), que funciona igual aunque la aplicación esté en Python. Ver [Versionado con Flyway](#versionado-con-flyway).

El documento termina con [el flujo inicial de punta a punta](#el-flujo-inicial-de-punta-a-punta): una cafetería compra café a una cooperativa, con un transportista, y se muestra qué filas se escriben en cada paso y cuánto dinero recibe cada quien.

## Convenciones

| Tema | Regla | Por qué |
| --- | --- | --- |
| Versión | PostgreSQL 18 con PostGIS 3.6 | Postgres 18 genera UUID v7 de forma nativa (`uuidv7()`) |
| Llaves primarias | `id uuid DEFAULT uuidv7()` | Ordenables por tiempo (buen índice) y sin revelar cuántos registros hay |
| Nombres | Español, `snake_case`, tablas en singular, sin acentos (`operacion`, `pierna`) | Igual que los estados (`EN_TRANSITO`, entrada 0017) |
| Dinero | `bigint` en **centavos**, columna con sufijo `_centavos`; moneda `MXN` fija en el piloto | Nunca flotantes (arquitectura, «Reglas del esquema») |
| Cantidades | `bigint` en **gramos**, sufijo `_g` | Evita decimales en kilos; 1 kg = 1000 g |
| Precio unitario | Centavos por kilo, sufijo `_centavos_kg` | Es como se cotiza el café |
| Tasas | `integer` en puntos base, sufijo `_pb` (10% = 1000) | Exactas, sin decimales |
| Fechas | `timestamptz`, siempre en UTC | Eventos comparables entre regiones |
| Ventanas de tiempo | `tstzrange` | Permite consultar traslapes con un operador (`&&`) |
| Estados | `text` validado contra el catálogo `auditoria.transicion` | Un `enum` de Postgres no permite quitar valores; un catálogo sí se versiona con migraciones |
| Datos flexibles | `jsonb` solo donde el contenido varía de verdad (atributos de calidad, respuestas del proveedor de pagos, problema y solución del motor) | Lo que se consulta seguido va en columnas |
| Geografía | `geography(Point, 4326)` para ubicaciones; `geography(Polygon, 4326)` para regiones | Distancias en metros sin proyectar |
| Borrado | Pedidos, pagos, liquidaciones y eventos nunca se borran (ni `DELETE` ni `UPDATE` en eventos) | Principio 3 de la arquitectura: cada transacción es un dato |
| Auditoría mínima | Toda tabla mutable lleva `creado_en`, `actualizado_en` y `version integer` (bloqueo optimista) | Dos operadores no se pisan sin enterarse |

## Esquemas

| Esquema | Módulo de la arquitectura | Qué guarda |
| --- | --- | --- |
| `identidad` | Identidad y organizaciones | Personas (solo su ID externo de autenticación), organizaciones, membresías, roles, ubicaciones |
| `privado` | Identidad (datos personales) | Nombre, teléfono, correo, dirección y RFC. Separado para poder anonimizar exportaciones (LFPDPPP) |
| `catalogo` | Catálogo y lotes | Productos, lotes, transformaciones |
| `mercado` | Pedidos + puja y clearing | Operaciones, rondas, ofertas, asignaciones con sus ventas y fletes |
| `logistica` | Logística | Regiones, tramos, vehículos, cotizaciones de flete, envíos, piernas, evidencias |
| `reglas` | Precios y reparto | Versiones de comisión, reparto, clearing y fiscal |
| `pagos` | Pagos y liquidación | Pagos, avisos del proveedor, liquidaciones |
| `fiscal` | Fiscal | Retenciones y CFDI |
| `motor` | Frontera con el motor | Problema enviado, solución recibida y `run_id` de cada corrida |
| `auditoria` | Transversal | Catálogo de transiciones y eventos inmutables |
| `eventos` | Notificaciones (y bus futuro) | Bandeja de salida (*outbox*) de avisos y eventos para otros sistemas |
| `datos` | Datos y métricas | Observaciones de línea base y vistas para las hipótesis H1 a H5 del whitepaper |

Regla de la arquitectura: ningún módulo lee las tablas de otro desde el código; llama a su servicio. Las llaves foráneas entre esquemas sí existen, porque protegen la integridad del dinero dentro de una sola transacción.

## Diagrama por esquema

Vista general de las tablas principales agrupadas por esquema de Postgres (entradas 0020, 0040 y 0043). En naranja, el centro del flujo: `operacion`, `asignacion`, `venta` y `asignacion_flete`. Cada flecha sale de la tabla referida y llega a la que guarda la llave foránea; las punteadas son vínculos de negocio, no llaves.

![Base de datos de ComercIA por esquema](img/base-de-datos-esquemas.png)

Fuente en Mermaid (la imagen se generó con ella; si cambia, se regenera la imagen):

```mermaid
flowchart LR
    classDef t fill:#ffffff,stroke:#475569,color:#0f172a,text-align:left
    classDef c fill:#fff7ed,stroke:#c2410c,color:#0f172a,text-align:left,stroke-width:2px

    subgraph identidad["identidad"]
        persona["<b>persona</b><br/>id PK<br/>auth_sub<br/>estado"]:::t
        organizacion["<b>organizacion</b><br/>id PK<br/>nombre_publico · tipo<br/>estado"]:::t
        membresia["<b>membresia</b><br/>persona_id FK<br/>organizacion_id FK<br/>papel"]:::t
        org_rol["<b>organizacion_rol</b><br/>organizacion_id FK<br/>rol"]:::t
        ubicacion["<b>ubicacion</b><br/>id PK<br/>organizacion_id FK<br/>region_id FK<br/>tipo · punto (PostGIS)"]:::t
    end

    subgraph privado["privado (datos personales)"]
        persona_dato["<b>persona_dato</b><br/>persona_id PK/FK<br/>nombre · telefono · correo"]:::t
        org_fiscal["<b>organizacion_fiscal</b><br/>organizacion_id PK/FK<br/>rfc · regimen_fiscal"]:::t
        org_cobro["<b>organizacion_cobro</b><br/>organizacion_id FK<br/>proveedor · cuenta_proveedor_id"]:::t
    end

    subgraph catalogo["catalogo"]
        producto["<b>producto</b><br/>id PK<br/>clave · presentacion_g"]:::t
        lote["<b>lote</b><br/>id PK<br/>propietario_id FK · producto_id FK<br/>origen_ubicacion_id FK · venta_origen_id FK<br/>cantidad_total_g · reservada_g<br/>precio_piso · costo_proceso (centavos_kg)<br/>estado"]:::t
        transformacion["<b>transformacion</b><br/>procesador_id FK<br/>lote_entrada_id FK<br/>lote_salida_id FK<br/>pasos · merma · costo_centavos"]:::t
    end

    subgraph mercado["mercado"]
        operacion["<b>operacion</b><br/>id PK<br/>modalidad (PUJA / PRECIO_PUBLICADO)<br/>comprador_id FK · producto_id FK<br/>destino_ubicacion_id FK · ronda_id FK<br/>cantidad_g · precio_maximo_centavos_kg<br/>ventana_entrega · <b>estado</b>"]:::c
        ronda["<b>ronda</b><br/>id PK<br/>region_id FK<br/>abre_en · cierra_en · estado"]:::t
        oferta["<b>oferta</b> (sellada)<br/>id PK<br/>ronda_id FK · lote_id FK<br/>cantidad_g · precio_piso_centavos_kg"]:::t
        asignacion["<b>asignacion</b><br/>id PK<br/>operacion_id FK · corrida_motor_id FK<br/>totales: b · a · t · q · τ<br/>precio final · comision<br/>excedente S y su reparto<br/>regla_comision_id · regla_reparto_id"]:::c
        venta["<b>venta</b> (una por lote)<br/>id PK<br/>asignacion_id FK · lote_id FK<br/>oferta_id FK · vendedor_id FK<br/>cantidad_g · piso · excedente · comision"]:::c
        asig_flete["<b>asignacion_flete</b><br/>id PK<br/>asignacion_id FK · cotizacion_id FK<br/>transportista_id FK<br/>flete · excedente"]:::c
    end

    subgraph logistica["logistica"]
        region["<b>region</b><br/>id PK<br/>clave · area (PostGIS)"]:::t
        tramo["<b>tramo</b><br/>origen_id FK · destino_id FK<br/>tipo · distancia · costo_ref"]:::t
        vehiculo["<b>vehiculo</b><br/>transportista_id FK<br/>capacidad_g"]:::t
        cotizacion["<b>cotizacion_flete</b><br/>ronda_id FK · vehiculo_id FK<br/>transportista_id FK<br/>ventana · precio_centavos_kg"]:::t
        envio["<b>envio</b><br/>operacion_id FK<br/>estado"]:::t
        pierna["<b>pierna</b><br/>envio_id FK · tramo_id FK<br/>asignacion_flete_id FK<br/>orden · estado"]:::t
        evidencia["<b>evidencia</b><br/>pierna_id FK<br/>tipo · foto · peso · punto<br/>clave_idempotencia"]:::t
    end

    subgraph pagos["pagos y fiscal"]
        pago["<b>pago</b><br/>operacion_id FK<br/>tipo (PRODUCTO / FLETE)<br/>beneficiario_id FK<br/>monto_centavos · comision<br/>referencia_proveedor · estado"]:::t
        aviso["<b>aviso_proveedor</b><br/>pago_id FK<br/>evento_proveedor_id (único)<br/>cuerpo jsonb"]:::t
        liquidacion["<b>liquidacion</b><br/>pago_id FK · beneficiario_id FK<br/>venta_id FK · asignacion_flete_id FK<br/>bruto · retenciones · neto"]:::t
        retencion["<b>fiscal.retencion</b><br/>liquidacion_id FK<br/>ISR / IVA · tasa · cfdi_uuid"]:::t
    end

    subgraph transversal["reglas · motor · auditoria · eventos · datos"]
        regla["<b>reglas.regla_version</b><br/>tipo · version<br/>parametros jsonb · sha256"]:::t
        corrida["<b>motor.corrida_motor</b><br/>ronda_id FK<br/>problema · solucion (jsonb)<br/>run_id sha256 · estado"]:::t
        transicion["<b>auditoria.transicion</b><br/>maquina · desde · hacia · comando"]:::t
        evento["<b>auditoria.evento</b> (inmutable)<br/>maquina · agregado_id<br/>desde · hacia · comando FK<br/>actor · clave_idempotencia"]:::t
        outbox["<b>eventos.outbox</b><br/>tipo · canal · cuerpo"]:::t
        linea_base["<b>datos.observacion_linea_base</b><br/>region_id FK · producto_id FK<br/>precio_intermediario_centavos_kg"]:::t
    end

    persona --- membresia --- organizacion
    persona --- persona_dato
    organizacion --- org_rol
    organizacion --- org_fiscal
    organizacion --- org_cobro
    organizacion --> ubicacion
    region --> ubicacion
    ubicacion --> tramo
    organizacion --> vehiculo

    producto --> lote
    organizacion -- es dueña --> lote
    lote --> transformacion

    organizacion -- compra --> operacion
    region --> ronda
    ronda --> operacion
    ronda --> oferta
    lote --> oferta
    ronda --> cotizacion
    vehiculo --> cotizacion
    ronda --> corrida

    operacion --> asignacion
    asignacion --> venta
    asignacion --> asig_flete
    oferta --> venta
    lote --> venta
    venta -- "origen del lote comprado" --> lote
    cotizacion --> asig_flete
    asig_flete --> pierna
    corrida --> asignacion
    regla --> asignacion

    operacion --> envio --> pierna --> evidencia
    tramo --> pierna

    operacion --> pago --> aviso
    pago --> liquidacion --> retencion
    venta --> liquidacion
    asig_flete --> liquidacion

    transicion --> evento
    operacion -. "cada cambio de estado" .-> evento
    evento -. "aviso" .-> outbox
    linea_base -. "piso 1.5x" .-> lote
```

## Diagrama entidad-relación

```mermaid
erDiagram
    PERSONA }o--o{ ORGANIZACION : "membresia"
    ORGANIZACION ||--o{ ORGANIZACION_ROL : "tiene"
    ORGANIZACION ||--o{ UBICACION : "tiene"
    REGION ||--o{ UBICACION : "agrupa"
    UBICACION ||--o{ TRAMO : "origen / destino"

    PRODUCTO ||--o{ LOTE : "clasifica"
    ORGANIZACION ||--o{ LOTE : "es dueña"
    VENTA |o--o{ LOTE : "da origen a"
    UBICACION ||--o{ LOTE : "origen"
    LOTE ||--o{ TRANSFORMACION : "entra / sale"

    ORGANIZACION ||--o{ OPERACION : "compra"
    PRODUCTO ||--o{ OPERACION : "pide"
    REGION ||--o{ RONDA : "tiene"
    RONDA ||--o{ OPERACION : "participa"
    RONDA ||--o{ OFERTA : "recibe"
    LOTE ||--o{ OFERTA : "se ofrece en"
    RONDA ||--o{ COTIZACION_FLETE : "recibe"
    VEHICULO ||--o{ COTIZACION_FLETE : "cotiza"
    ORGANIZACION ||--o{ VEHICULO : "opera"

    RONDA ||--o{ ASIGNACION : "resuelve"
    OPERACION ||--o{ ASIGNACION : "queda en"
    ASIGNACION ||--|{ VENTA : "se surte con"
    OFERTA |o--o{ VENTA : "surte"
    LOTE ||--o{ VENTA : "sale de"
    ASIGNACION ||--|{ ASIGNACION_FLETE : "se transporta con"
    COTIZACION_FLETE ||--o{ ASIGNACION_FLETE : "cotiza"
    ASIGNACION_FLETE ||--o{ PIERNA : "cubre"
    VENTA }|--o{ PIERNA : "viaja en (pierna_venta)"
    REGLA_VERSION ||--o{ ASIGNACION : "usa"
    CORRIDA_MOTOR ||--o{ ASIGNACION : "propone"
    RONDA ||--o{ CORRIDA_MOTOR : "envia"

    OPERACION ||--o| ENVIO : "genera"
    ENVIO ||--|{ PIERNA : "se divide en"
    PIERNA }o--o| TRAMO : "usa"
    PIERNA ||--o{ EVIDENCIA : "registra"

    OPERACION ||--o{ PAGO : "cobra"
    PAGO ||--o{ AVISO_PROVEEDOR : "confirma"
    PAGO ||--o{ LIQUIDACION : "reparte"
    LIQUIDACION ||--o{ RETENCION : "genera"

    OPERACION ||--o{ EVENTO : "registra"
    TRANSICION ||--o{ EVENTO : "valida"
```

## Tablas

Columnas principales. Todas las tablas mutables llevan además `creado_en`, `actualizado_en` y `version`; no se repiten abajo.

### `identidad`

| Tabla | Columnas | Notas |
| --- | --- | --- |
| `persona` | `id`, `auth_sub text UNIQUE` (ID del proveedor de autenticación), `estado` (`ACTIVA`, `SUSPENDIDA`) | Quien inicia sesión. Sus datos personales están en `privado.persona_dato` |
| `organizacion` | `id`, `nombre_publico`, `tipo` (`PERSONA_FISICA`, `PERSONA_MORAL`, `COOPERATIVA`), `estado` (`PENDIENTE`, `VERIFICADA`, `SUSPENDIDA`), `verificada_por` → `persona`, `verificada_en` | Quien vende, compra o transporta. Alta asistida: el operador queda como `verificada_por` |
| `membresia` | `persona_id`, `organizacion_id`, `papel` (`TITULAR`, `REPRESENTANTE`, `OPERATIVO`) | PK compuesta. Una persona puede representar varias organizaciones |
| `organizacion_rol` | `organizacion_id`, `rol` (`PRODUCTOR`, `PROCESADOR`, `EMPACADORA`, `ACOPIO`, `COMPRADOR_VOLUMEN`, `CONSUMIDOR`, `TRANSPORTISTA`, `OPERADOR`) | PK compuesta. Una cooperativa puede ser `PRODUCTOR` y `PROCESADOR`. `PROCESADOR` y `EMPACADORA` compran en una operación y venden en otra; no existe un rol que solo tueste |
| `ubicacion` | `id`, `organizacion_id` (nulo si es un hub de ComercIA), `region_id` → `logistica.region`, `tipo` (`FINCA`, `BENEFICIO`, `HUB`, `CAFETERIA`, `DOMICILIO`), `punto geography(Point)`, `horario jsonb`, `activa` | Nodo del grafo. Índice GiST sobre `punto`. La dirección escrita vive en `privado.ubicacion_direccion` |

### `privado`

| Tabla | Columnas | Notas |
| --- | --- | --- |
| `persona_dato` | `persona_id` PK, `nombre`, `telefono`, `correo`, `consentimiento_aviso_version`, `consentimiento_en` | Teléfono para WhatsApp. Se puede anonimizar sin tocar transacciones |
| `organizacion_fiscal` | `organizacion_id` PK, `rfc`, `razon_social`, `regimen_fiscal`, `codigo_postal_fiscal`, `rfc_validado_en` | Sin RFC, la retención de ISR sube (whitepaper, «Cobro y medios de pago») |
| `organizacion_cobro` | `organizacion_id`, `proveedor` (`MERCADO_PAGO`, `STRIPE`, `PAYPAL`), `cuenta_proveedor_id`, `estado` | Solo el ID de la cuenta en el proveedor; ningún dato bancario |
| `ubicacion_direccion` | `ubicacion_id` PK, `calle`, `numero`, `colonia`, `municipio`, `estado`, `codigo_postal`, `referencias` | |

Permisos: el usuario de base que usa la API para exportaciones y métricas no tiene `SELECT` sobre `privado`.

### `catalogo`

| Tabla | Columnas | Notas |
| --- | --- | --- |
| `producto` | `id`, `clave` (`CAFE_PERGAMINO`, `CAFE_VERDE`, `CAFE_TOSTADO_GRANO`, `CAFE_TOSTADO_MOLIDO`), `nombre`, `presentacion_g` (nulo si es a granel) | Catálogo cerrado que administra ComercIA |
| `lote` | `id`, `codigo` (legible, p. ej. `VER-2026-0001`), `propietario_id` → `organizacion` (quien lo vende: productor, procesador o empacadora), `venta_origen_id` → `mercado.venta` (nulo si lo produjo su dueño; en el piloto, la API rechaza publicar un lote de un procesador o una empacadora cuyo origen no llegue a una venta de ComercIA), `producto_id`, `origen_ubicacion_id`, `cosecha` (año), `atributos_calidad jsonb` (variedad, altura, proceso, humedad, puntaje de taza), `cantidad_total_g`, `cantidad_reservada_g`, `precio_piso_centavos_kg`, `costo_proceso_centavos_kg` (t; 0 si no está procesado), `estado` (`BORRADOR`, `PUBLICADO`, `AGOTADO`, `RETIRADO`), `validado_por`, `validado_en` | `CHECK (cantidad_reservada_g <= cantidad_total_g)`. Índice GIN sobre `atributos_calidad`. Si lo vende quien lo produjo, el piso no baja de 1.5 veces la línea base del **pergamino usado**: se multiplica por `cantidad_entrada_g / cantidad_salida_g` de su transformación. Se valida contra `datos.observacion_linea_base` al publicar. Si lo vende un procesador o una empacadora, el piso es el que declara |
| `transformacion` | `id`, `procesador_id` → `organizacion`, `pasos text[]` (`TOSTADO`, `MOLIDO`, `EMPACADO`), `lote_entrada_id`, `lote_salida_id`, `cantidad_entrada_g`, `cantidad_salida_g`, `costo_centavos`, `realizada_en` | La merma es `entrada − salida`. El dueño del lote de entrada, el del lote de salida y `procesador_id` son la misma organización: nadie procesa café ajeno. `costo_centavos` entre los kilos de salida da `costo_proceso_centavos_kg` |

### `logistica`

| Tabla | Columnas | Notas |
| --- | --- | --- |
| `region` | `id`, `clave` (`XAL`, `ALTOS_CHIS`, `CDMX`), `nombre`, `area geography(Polygon)`, `activa` | Unidad de escalamiento (principio 6) |
| `tramo` | `id`, `origen_id`, `destino_id` → `ubicacion`, `tipo` (`LOCAL`, `TRONCAL`, `PAQUETERIA`), `distancia_m`, `duracion_s`, `costo_ref_centavos_kg`, `fuente` (`OSRM`, `OPERADOR`, `OBSERVADO`) | Arista de referencia del grafo; se recalibra con datos reales |
| `vehiculo` | `id`, `transportista_id` → `organizacion`, `tipo`, `capacidad_g`, `placas`, `activo` | |
| `cotizacion_flete` | `id`, `ronda_id` → `mercado.ronda` (nulo si es tarifa publicada), `transportista_id`, `vehiculo_id`, `origen_region_id`, `destino_region_id`, `ventana tstzrange`, `capacidad_g`, `precio_centavos_kg`, `minimo_centavos`, `estado` (`ENVIADA`, `ASIGNADA`, `NO_ASIGNADA`, `RETIRADA`) | La q_k del whitepaper: remuneración mínima del transportista |
| `envio` | `id`, `operacion_id` UNIQUE → `mercado.operacion`, `estado` | Cómo llega la operación al comprador |
| `pierna` | `id`, `envio_id`, `orden` (1, 2, 3), `tramo_id`, `asignacion_flete_id` → `mercado.asignacion_flete`, `ruta_id` (nulo en el piloto), `estado` (`PENDIENTE`, `ASIGNADA`, `EN_CAMINO`, `RECOLECTADA`, `EN_TRANSITO`, `ENTREGADA`, `FALLIDA`), `guia_paqueteria` | Red de dos niveles: recolección local, troncal y reparto. El transportista sale de `asignacion_flete`. Dos piernas pueden tener el mismo `orden` si son recolecciones en paralelo |
| `pierna_venta` | `pierna_id`, `venta_id` → `mercado.venta`, `cantidad_g` | PK compuesta. Qué lotes viajan en cada pierna |
| `evidencia` | `id`, `pierna_id`, `tipo` (`RECOLECCION`, `ENTREGA`, `INCIDENCIA`), `archivo_url`, `archivo_sha256`, `peso_g`, `punto geography(Point)`, `capturada_en`, `clave_idempotencia UNIQUE` | Foto, peso y ubicación. La clave evita duplicados cuando el teléfono reintenta sin señal |

La tabla de rutas del motor (`logistica.ruta` y `ruta_parada`) se agrega cuando se conceptualice el paso 6 del flujo (consolidación y ruteo). En el flujo inicial, una pierna tiene un transportista y una cotización.

### `mercado`

| Tabla | Columnas | Notas |
| --- | --- | --- |
| `operacion` | `id`, `folio` (legible, `OP-2026-000123`), `modalidad` (`PUJA`, `PRECIO_PUBLICADO`), `comprador_id` → `organizacion`, `producto_id`, `cantidad_g`, `calidad_minima jsonb`, `destino_ubicacion_id`, `ventana_entrega tstzrange`, `precio_maximo_centavos_kg` (la b_j del whitepaper; en `PRECIO_PUBLICADO` es el precio publicado), `ronda_id` (nulo hasta entrar a una), `estado`, `vence_en` (cuándo vence el plazo del estado actual), `regla_plazos_id` → `reglas.regla_version` | La unidad que recorre la máquina de estados. B2B puja; el consumidor final compra a precio publicado (entrada 0017) |
| `ronda` | `id`, `region_id`, `abre_en`, `cierra_en`, `estado` (`ABIERTA`, `CERRADA`, `EN_CLEARING`, `RESUELTA`, `DESIERTA`), `regla_clearing_id` → `reglas.regla_version` | Puja sellada por ronda (whitepaper, «Mercado B2B») |
| `oferta` | `id`, `ronda_id`, `lote_id`, `cantidad_g`, `precio_piso_centavos_kg` (la a_i), `estado` (`ENVIADA`, `ASIGNADA`, `NO_ASIGNADA`, `RETIRADA`), `enviada_en` | Sellada: la API no la muestra a nadie más hasta `ronda.cierra_en` |
| `asignacion` | `id`, `ronda_id` (nulo a precio publicado), `operacion_id`, `corrida_motor_id` (nulo si la hizo el operador), `cantidad_g`, y los **totales** en centavos: `venta_centavos` (b), `piso_productor_centavos` (a), `transformacion_centavos` (t, que recupera el vendedor), `flete_centavos` (q), `tasa_comision_pb` (τ), `precio_final_centavos` (lo que paga el comprador), `costo_previo_centavos` (lo que los vendedores pagaron antes por ese café; 0 si lo produjeron), `comision_centavos`, `excedente_centavos` (S), `excedente_productor_centavos`, `excedente_comprador_centavos`, `excedente_transportista_centavos`, `regla_comision_id`, `regla_reparto_id`, `explicacion jsonb`, `estado` (`PROPUESTA`, `ACEPTADA`, `RECHAZADA`, `REEMPLAZADA`) | El resultado del clearing para una operación, con toda la cuenta. `CHECK` de cuadre: `precio_final = piso + transformacion + flete + excedente_productor + excedente_transportista + comision` y `precio_final = venta − excedente_comprador`, con partes no negativas. La comisión es τ × (`precio_final` − `costo_previo`), nunca menor que cero. Índice único parcial: una sola asignación `ACEPTADA` por operación |
| `venta` | `id`, `asignacion_id`, `lote_id` → `catalogo.lote`, `oferta_id` (nulo a precio publicado), `vendedor_id` → `organizacion`, `cantidad_g`, `piso_centavos`, `transformacion_centavos` (costo de procesar, para el mismo vendedor), `excedente_centavos`, `costo_previo_centavos`, `comision_centavos` | Un lote que surte la operación, con un solo vendedor. Varias filas = varias cooperativas. `UNIQUE (asignacion_id, lote_id)`. El excedente se prorratea por cantidad, y la comisión, según la base de cada venta (su parte del precio menos su `costo_previo`); los centavos sobrantes van a la primera venta por `id` |
| `asignacion_flete` | `id`, `asignacion_id`, `cotizacion_id` → `logistica.cotizacion_flete`, `transportista_id` → `organizacion`, `flete_centavos`, `excedente_centavos` | Lo que cobra cada transportista. Varias filas = varios transportistas. `UNIQUE (asignacion_id, cotizacion_id)`. El excedente se prorratea por flete, con la misma regla de centavos |

### `reglas`

| Tabla | Columnas | Notas |
| --- | --- | --- |
| `regla_version` | `id`, `tipo` (`COMISION`, `REPARTO`, `CLEARING`, `PLAZOS`, `FISCAL`), `version` (`COMISION-V.001`), `parametros jsonb`, `sha256` (del JSON canónico de `parametros`), `vigente_desde`, `vigente_hasta`, `publicada_por` | Inmutable. Reglas públicas y versionadas; cada asignación y liquidación guarda qué versión usó. El hash sigue la idea del contrato SHA-256 de la entrada 0007 |

Ejemplos de `parametros`: comisión `{"tasa_pb": {"COMPRADOR_VOLUMEN": 1000, "CONSUMIDOR": 1500}}`; reparto `{"productor_pb": 5000, "comprador_pb": 3000, "transportista_pb": 2000}`; piso `{"multiplo_linea_base_pb": 15000}`. Los valores del piloto están por definir (pendiente de la entrada 0017).

### `pagos`

| Tabla | Columnas | Notas |
| --- | --- | --- |
| `pago` | `id`, `operacion_id`, `tipo` (`PRODUCTO`, `FLETE`), `pagador_id`, `beneficiario_id` → `organizacion`, `monto_centavos`, `comision_plataforma_centavos`, `medio` (`TARJETA`, `PAYPAL`, `DIMO`), `proveedor`, `referencia_proveedor` UNIQUE, `estado` (`CREADO`, `AUTORIZADO`, `CAPTURADO`, `LIBERADO`, `REEMBOLSADO_PARCIAL`, `REEMBOLSADO`, `FALLIDO`), `clave_idempotencia UNIQUE` | Un pago, un beneficiario (split 1:1 de Mercado Pago, ver arquitectura). Por operación hay un pago `PRODUCTO` por vendedor y uno `FLETE` por transportista. El pago `PRODUCTO` ya incluye el costo de procesar; no hay un pago aparte por tostar o empacar. La comisión se retiene solo en los de producto |
| `aviso_proveedor` | `id`, `proveedor`, `evento_proveedor_id` UNIQUE, `pago_id`, `tipo`, `cuerpo jsonb`, `recibido_en`, `procesado_en` | Cada webhook tal como llegó. El `UNIQUE` hace idempotente el reintento del proveedor. Nada se da por pagado sin aviso |
| `liquidacion` | `id`, `pago_id`, `beneficiario_id`, `concepto` (`VENTA`, `FLETE`, `COMISION`), `bruto_centavos`, `retencion_isr_centavos`, `retencion_iva_centavos`, `neto_centavos`, `venta_id` o `asignacion_flete_id` (según el concepto), `regla_fiscal_id`, `liquidada_en` | Lo que recibe cada parte y por qué. Inmutable: una corrección es otra fila con signo contrario |

### `fiscal`

| Tabla | Columnas | Notas |
| --- | --- | --- |
| `retencion` | `id`, `liquidacion_id`, `impuesto` (`ISR`, `IVA`), `base_centavos`, `tasa_pb`, `monto_centavos`, `periodo` (`2026-12`), `cfdi_uuid`, `cfdi_estado` | Las tasas salen de la regla `FISCAL` vigente; están pendientes de validar con un contador |

### `motor`

| Tabla | Columnas | Notas |
| --- | --- | --- |
| `corrida_motor` | `id`, `ronda_id`, `region_id`, `version_contrato`, `problema jsonb`, `problema_sha256`, `run_id` (`sha256:…` que devuelve el motor), `estado` (`ENVIADA`, `RESUELTA`, `SIN_SOLUCION`, `TIMEOUT`, `RECHAZADA`), `solucion jsonb`, `verificada`, `aplicada`, `enviada_en`, `resuelta_en` | La aplicación guarda **su copia** de lo que mandó y recibió. Nunca lee la base del motor |

### `auditoria`

| Tabla | Columnas | Notas |
| --- | --- | --- |
| `transicion` | `maquina` (`OPERACION`, `PIERNA`, `PAGO`, `LOTE`, `RONDA`), `modalidad` (nulo si aplica a todas), `desde`, `hacia`, `comando`, `actor_permitido` | PK `(maquina, desde, hacia, comando)`. Catálogo de transiciones válidas; se carga y cambia con migraciones de Flyway |
| `evento` | `id`, `maquina`, `agregado_id`, `desde`, `hacia`, `comando`, `actor_persona_id` (nulo si fue el sistema), `actor_rol`, `motivo`, `regla_version_id`, `correlacion_id`, `clave_idempotencia UNIQUE`, `datos jsonb`, `ocurrido_en` | Llave foránea `(maquina, desde, hacia, comando)` → `transicion`. Un `UPDATE` o `DELETE` lo rechaza un trigger y el usuario de la API no tiene esos permisos |

Cada cambio de estado se hace en **una transacción**: se bloquea la fila (`SELECT … FOR UPDATE`), se inserta el evento y se actualiza el `estado` de la fila. Si la transición no está en el catálogo, la llave foránea falla y no cambia nada. Si el mismo comando llega dos veces, la `clave_idempotencia` repetida lo detiene y la API responde con el resultado original. Así se cumple «una transición inválida no cambia el estado» del whitepaper desde la propia base.

### `eventos` y `datos`

| Tabla | Columnas | Notas |
| --- | --- | --- |
| `eventos.outbox` | `id`, `tipo`, `agregado_id`, `cuerpo jsonb`, `canal` (`WHATSAPP`, `CORREO`, `INTERNO`), `creado_en`, `enviado_en`, `intentos` | Se escribe en la misma transacción que el evento; una tarea en segundo plano lo envía. Si después se agrega un bus de eventos, publica desde aquí sin rediseñar |
| `datos.observacion_linea_base` | `id`, `region_id`, `producto_id`, `precio_intermediario_centavos_kg`, `flete_actual_centavos_kg`, `fuente`, `observado_en`, `registrada_por` | El p^int del whitepaper. Con él se calcula el piso de 1.5 veces y el excedente frente a la cadena actual |
| Vistas en `datos` | `v_operacion_resumen`, `v_reparto_por_actor`, `v_tiempos_por_estado` | Sin datos personales. Base de las métricas H1 a H5 |

## Máquina de estados de la operación

Estados de la entrada 0017 (sin acentos). La tabla es el contenido inicial de `auditoria.transicion` para `maquina = 'OPERACION'`; el diseño completo, con plazos, cancelación, disputas y recuperación, está en `docs/maquina-de-estados.md` (entrada 0048, issue #10). Si difieren, manda ese documento.

```mermaid
stateDiagram-v2
    [*] --> BORRADOR
    BORRADOR --> ABIERTA: publicar (PUJA)
    BORRADOR --> RESERVADA: comprar (PRECIO_PUBLICADO)
    ABIERTA --> EN_PUJA: abrir ronda
    EN_PUJA --> CLEARING: cerrar ronda
    CLEARING --> RESERVADA: asignacion aceptada
    CLEARING --> ABIERTA: sin combinacion factible
    RESERVADA --> CONFIRMADA: pagos autorizados
    CONFIRMADA --> EN_TRANSITO: recoleccion
    EN_TRANSITO --> ENTREGADA: entrega con evidencia
    ENTREGADA --> LIQUIDADA: el comprador acepta
    ENTREGADA --> LIQUIDADA: 48 h sin respuesta
    ABIERTA --> EXPIRADA: vence
    RESERVADA --> EXPIRADA: pago no llega a tiempo
    BORRADOR --> CANCELADA
    ABIERTA --> CANCELADA
    RESERVADA --> CANCELADA
    CONFIRMADA --> CANCELADA: antes de recolectar
    EN_TRANSITO --> EN_DISPUTA
    ENTREGADA --> EN_DISPUTA
    EN_DISPUTA --> LIQUIDADA: a favor del vendedor o con ajuste
    EN_DISPUTA --> CANCELADA: reembolso
    LIQUIDADA --> [*]
    CANCELADA --> [*]
    EXPIRADA --> [*]
```

| Desde | Hacia | Comando | Quién | Qué más pasa en la misma transacción |
| --- | --- | --- | --- | --- |
| `BORRADOR` | `ABIERTA` | `publicar` | Comprador | Se fija `vence_en` |
| `BORRADOR` | `RESERVADA` | `comprar` | Consumidor | Solo `PRECIO_PUBLICADO`. Se reserva inventario del lote y se crea la asignación con la regla vigente |
| `ABIERTA` | `EN_PUJA` | `abrir_ronda` | Sistema | Se liga `ronda_id` |
| `EN_PUJA` | `CLEARING` | `cerrar_ronda` | Sistema | Se crea `motor.corrida_motor` con el problema |
| `CLEARING` | `RESERVADA` | `aceptar_asignacion` | Sistema u operador | Asignación `ACEPTADA`; sube `lote.cantidad_reservada_g`; se crean `envio` y sus `pierna` |
| `CLEARING` | `ABIERTA` | `declarar_sin_combinacion` | Sistema | Espera la siguiente ronda |
| `RESERVADA` | `CONFIRMADA` | `confirmar_pago` | Sistema (aviso del proveedor) | Todos los pagos de la operación en `AUTORIZADO`. Si uno falla, se cancelan los demás y la operación sigue en `RESERVADA` hasta pagar o expirar |
| `CONFIRMADA` | `EN_TRANSITO` | `recolectar` | Transportista | La primera pierna que se recolecta, con evidencia |
| `EN_TRANSITO` | `ENTREGADA` | `entregar` | Transportista | Todas las piernas `ENTREGADA`, la última con evidencia |
| `ENTREGADA` | `LIQUIDADA` | `aceptar_entrega` o `vencer_plazo_reclamo` | Comprador, o sistema a las 48 h | Pagos `LIBERADO`; filas de `liquidacion` y `retencion` |
| `ABIERTA`, `RESERVADA` | `EXPIRADA` | `expirar` | Sistema | En `RESERVADA` se libera el inventario |
| `BORRADOR`, `ABIERTA`, `RESERVADA`, `CONFIRMADA` | `CANCELADA` | `cancelar` | Comprador u operador; desde `RESERVADA`, también vendedor o transportista | Libera inventario; reembolso si hubo cobro. Si el transportista ya va en camino, quien cancela paga el flete |
| `EN_TRANSITO`, `ENTREGADA` | `EN_DISPUTA` | `abrir_disputa` | Comprador u operador; en tránsito, cualquiera de las partes | Fondos retenidos. Tras la entrega, dentro de las 48 h y con fotos |
| `EN_DISPUTA` | `LIQUIDADA` o `CANCELADA` | `resolver_a_favor_vendedor`, `resolver_con_ajuste` o `resolver_con_reembolso` | Operador | Motivo obligatorio. Con ajuste hay un reembolso parcial |

**Alineación con la arquitectura (PR #13).** La arquitectura proponía estados en minúsculas para la orden (`pagada`, `asignada`, `recolectada`…) y decía que se alinearían con la máquina B2B. Se reemplazaron por los de la operación (entrada 0039): `pagada` es `CONFIRMADA`; `asignada` y `recolectada` pasan a ser estados de la **pierna**, no de la operación; `reembolsada` es `CANCELADA` con un pago `REEMBOLSADO`.

## El flujo inicial de punta a punta

Ejemplo con números **ilustrativos** (no son precios reales; la línea base del piloto los fijará). Una cafetería de la Ciudad de México compra 100 kg de café pergamino a una cooperativa de la región de Xalapa, que lo transporta un transportista local hasta un hub y de ahí a la cafetería.

Datos de partida:

- Línea base: el intermediario paga 60 MXN/kg. Piso mínimo: 1.5 × 60 = 90 MXN/kg.
- La cooperativa ofrece su lote a 90 MXN/kg (a = 9,000 MXN por 100 kg).
- La cafetería está dispuesta a pagar hasta 140 MXN/kg (b = 14,000 MXN).
- El transportista cotiza 12 MXN/kg (q = 1,200 MXN). No hay transformación (t = 0): la cafetería compra el grano.
- Comisión para compradores de volumen: 10% (τ = 1000 pb) sobre lo que pague la cafetería.
- Reparto del excedente (hipótesis): 50% productor, 30% comprador, 20% transportista.

Viabilidad: (1 − 0.10) × 14,000 = 12,600 ≥ 9,000 + 0 + 1,200 = 10,200. Sí.

La comisión se cobra sobre lo que la cafetería paga de verdad, no sobre su máximo (entrada 0038). Por eso el excedente es S = (12,600 − 10,200) / (1 − 0.10 × 0.30) = 2,474.22 MXN. El descuento, la comisión y la parte del transportista se redondean hacia abajo al centavo; el productor recibe el resto.

| # | Paso del flujo | Qué hace la app | Filas que se escriben | Estado |
| --- | --- | --- | --- | --- |
| 0 | Línea base | El operador registra lo que paga el intermediario | `datos.observacion_linea_base` (6,000 centavos/kg) | |
| 1 | Alta de productor | El operador da de alta a la cooperativa y a su representante | `identidad.persona`, `privado.persona_dato`, `identidad.organizacion` (`PENDIENTE` → `VERIFICADA`), `membresia`, `organizacion_rol` (`PRODUCTOR`), `ubicacion` (`FINCA`), `privado.organizacion_fiscal`, `privado.organizacion_cobro`; un `auditoria.evento` por cada cambio de estado | |
| 1b | Alta de comprador y transportista | La cafetería se registra sola; el transportista registra su vehículo | Lo mismo con rol `COMPRADOR_VOLUMEN` y `TRANSPORTISTA`; `logistica.vehiculo` | |
| 2 | Publicación de oferta | La cooperativa publica su lote; el operador valida la calidad | `catalogo.lote` (100,000 g, piso 9,000 centavos/kg, `PUBLICADO`). La API rechaza un piso menor a 1.5 × línea base | Lote `PUBLICADO` |
| 3 | Pedido | La cafetería pide 100 kg con calidad mínima, ventana y precio máximo | `mercado.operacion` (`PUJA`, 100,000 g, 14,000 centavos/kg) | `BORRADOR` → `ABIERTA` |
| 4a | Abre la ronda | El sistema abre la ronda de la región | `mercado.ronda` (`ABIERTA`); la operación se liga a la ronda | `EN_PUJA` |
| 4b | Ofertas selladas | La cooperativa ofrece su lote; el transportista cotiza | `mercado.oferta`; `logistica.cotizacion_flete` | |
| 4c | Clearing | Cierra la ronda; se arma el problema y se manda al motor (o el operador lo resuelve a mano) | `motor.corrida_motor` con `problema` y su hash | `CLEARING` |
| 4d | Asignación | El motor devuelve la combinación; la app la verifica y la acepta | `mercado.asignacion` (`ACEPTADA`) con toda la cuenta (tabla de abajo), una `venta` y una `asignacion_flete`; `lote.cantidad_reservada_g` = 100,000; `logistica.envio` y dos `pierna` (local y troncal) | `RESERVADA` |
| 8a | Cobro | La cafetería paga en el checkout: dos pagos | `pagos.pago` ×2 (`CREADO` → `AUTORIZADO`), `pagos.aviso_proveedor` por cada webhook | `CONFIRMADA` |
| 7a | Recolección | El transportista recoge en la finca | `logistica.evidencia` (foto, peso, ubicación); pierna 1 `RECOLECTADA` | `EN_TRANSITO` |
| 7b | Entrega | Entrega en la cafetería | `evidencia` de entrega; pierna 2 `ENTREGADA` | `ENTREGADA` |
| 8b–10 | Reparto, retenciones y pago | Se liberan los fondos; se calcula lo que recibe cada quien y lo que se retiene | `pago` → `LIBERADO`; `pagos.liquidacion` ×3; `fiscal.retencion` | `LIQUIDADA` |
| 11 | Registro de datos | Las vistas de `datos` ya tienen la operación completa | Nada nuevo: todo sale de las tablas anteriores | |

Cada fila de estado de la tabla deja además un `auditoria.evento` y, si alguien debe enterarse, un `eventos.outbox` (aviso por WhatsApp al productor, recibo por correo al comprador).

**La cuenta guardada en `mercado.asignacion`:**

| Concepto | MXN | Centavos |
| --- | ---: | ---: |
| Venta al precio máximo (b) | 14,000.00 | 1,400,000 |
| Precio final (b menos la parte del comprador) | 13,257.74 | 1,325,774 |
| Comisión ComercIA (10% del precio final) | 1,325.77 | 132,577 |
| Piso del productor (a) | 9,000.00 | 900,000 |
| Flete (q) | 1,200.00 | 120,000 |
| Excedente repartido (suma de las tres partes) | 2,474.23 | 247,423 |
| Parte del productor (50%, más el centavo de redondeo) | 1,237.13 | 123,713 |
| Parte del comprador (30%, descuento) | 742.26 | 74,226 |
| Parte del transportista (20%) | 494.84 | 49,484 |

**Lo que paga y recibe cada quien:**

| Actor | Cálculo | MXN |
| --- | --- | ---: |
| Cafetería paga | 14,000 − 742.26 | 13,257.74 |
| Cooperativa recibe (antes de retenciones) | 9,000 + 1,237.13 | 10,237.13 (102.37 MXN/kg, 1.7 veces lo del intermediario) |
| Transportista recibe (antes de retenciones) | 1,200 + 494.84 | 1,694.84 |
| ComercIA retiene | 10% de 13,257.74 | 1,325.77 |
| Comprobación | 10,237.13 + 1,694.84 + 1,325.77 | 13,257.74 |

**Los dos pagos del checkout** (split 1:1, ver arquitectura):

| Pago | Monto | Beneficiario | Comisión retenida por ComercIA |
| --- | ---: | --- | ---: |
| `PRODUCTO` | 11,562.90 | Cooperativa (10,237.13) | 1,325.77 |
| `FLETE` | 1,694.84 | Transportista (1,694.84) | 0 |

Las retenciones de ISR e IVA se calculan sobre la parte de cada beneficiario con la regla `FISCAL` vigente y se restan en `liquidacion.neto_centavos`; las tasas están pendientes de validar con un contador.

**Consumidor final (precio publicado).** El mismo flujo sin los pasos 4a a 4c: el consumidor elige un paquete, la app calcula el precio con la regla vigente, crea la operación en `BORRADOR` y con `comprar` la pasa directo a `RESERVADA` con su asignación y su venta. El flete es una guía de paquetería en una sola pierna.

**Varias cooperativas en una operación.** Si la cafetería pide 100 kg y ninguna cooperativa los tiene, el clearing puede surtirla con 60 kg de una y 40 kg de otra. Sigue habiendo una operación y una asignación `ACEPTADA`, con dos `venta`. Si un transportista recoge en ambas fincas y otro hace la ruta troncal, hay dos `asignacion_flete` y tres piernas: dos recolecciones con el mismo `orden` y la troncal. El checkout suma cuatro pagos: dos de producto y dos de flete. El piloto puede limitarse a una cooperativa con una regla, sin cambiar las tablas.

**Café procesado por la cooperativa.** Misma línea base (el intermediario paga 60 MXN/kg de pergamino), pero la cooperativa vende 100 kg ya tostados. Números ilustrativos: usó 125 kg de pergamino y procesar le costó 2,000 MXN.

- El piso se calcula sobre el **pergamino usado**: 1.5 × 60 × 125 = 11,250 MXN, es decir, 112.50 MXN por kg tostado. Con los 100 kg finales daría 9,000 y la cooperativa absorbería la merma.
- La cafetería paga hasta 180 MXN/kg (b = 18,000), t = 2,000 y q = 1,200.
- Viabilidad: 0.90 × 18,000 = 16,200 ≥ 11,250 + 2,000 + 1,200 = 14,450. Sí. S = 1,750 / 0.97 = 1,804.12 MXN.

| Actor | Cálculo | MXN |
| --- | --- | ---: |
| Cafetería paga | 18,000 − 541.23 | 17,458.77 |
| Cooperativa recibe | 11,250 + 2,000 + 902.08 | 14,152.08 |
| Transportista recibe | 1,200 + 360.82 | 1,560.82 |
| ComercIA retiene | 10% de 17,458.77 | 1,745.87 |
| Comprobación | 14,152.08 + 1,560.82 + 1,745.87 | 17,458.77 |

Después de cubrir el proceso, a la cooperativa le quedan 12,152.08 MXN: 97.22 por kg de pergamino, 1.6 veces lo que paga el intermediario. Son los mismos dos pagos de siempre, producto y flete; no hay uno para quien tuesta.

**Cuando otro procesa o empaca.** Son operaciones encadenadas, cada una con su asignación y sus pagos. La comisión se cobra solo sobre lo que aumentó el precio desde la compra anterior (entrada 0045):

| Operación | Vende | Compra | Lote que se vende |
| --- | --- | --- | --- |
| 1 | Productor o cooperativa | Procesador | Pergamino. Aquí se aplica el piso de 1.5 veces |
| 2 | Procesador | Empacadora, si la hay | Café tostado y molido, listo para empacar |
| 3 | Empacadora (o el procesador, si él empaca) | Cafetería | Café empacado |

Al entregarse una operación, el comprador que va a procesar o empacar recibe un `lote` propio con `venta_origen_id` apuntando a esa venta. Su `transformacion` usa ese lote como entrada y produce el que pone a la venta. Siguiendo `venta_origen_id` y `lote_entrada_id` hacia atrás se llega siempre a la finca.

De ahí sale también `costo_previo_centavos`: lo que el vendedor pagó en total por ese café, flete incluido, en la proporción que usa en esta venta. Ejemplo ilustrativo con 10%: si las tres ventas son de 10,000, 15,000 y 20,000 MXN, las comisiones son 1,000, 500 y 500. Suman 2,000, el 10% del precio final.

## Índices y restricciones principales

- GiST en `identidad.ubicacion.punto` y `logistica.region.area` (búsquedas por cercanía y pertenencia a región).
- GIN en `catalogo.lote.atributos_calidad` y `mercado.operacion.calidad_minima`.
- `mercado.operacion (estado, ronda_id)` y `mercado.oferta (ronda_id, estado)` para armar el problema de cada ronda.
- `auditoria.evento (maquina, agregado_id, ocurrido_en)` para reconstruir la historia de cualquier entidad.
- Únicos: `pagos.pago.referencia_proveedor`, `pagos.aviso_proveedor.evento_proveedor_id`, toda `clave_idempotencia`, una asignación `ACEPTADA` por operación (índice parcial).
- `CHECK` de montos y cantidades no negativos, de `cantidad_reservada_g <= cantidad_total_g` y de viabilidad en `asignacion`.
- Los totales de `asignacion` deben ser la suma de sus `venta` y `asignacion_flete`, y `cantidad_g` la suma de sus ventas. Un `CHECK` no puede mirar otras tablas, así que lo valida un trigger de restricción diferido al cierre de la transacción.
- Exclusión opcional para que un vehículo no tenga dos cotizaciones con ventanas traslapadas en la misma ronda (`EXCLUDE USING gist (vehiculo_id WITH =, ventana WITH &&)`).

## Seguridad en la base

- Tres usuarios de base: `comercia_migraciones` (dueño del esquema, solo lo usa Flyway), `comercia_api` (lee y escribe, sin `UPDATE` ni `DELETE` en `auditoria`, `pagos.aviso_proveedor`, `pagos.liquidacion` ni `fiscal`) y `comercia_analitica` (solo lectura de `datos` y de tablas sin datos personales).
- El filtrado por organización se hace en la capa de servicios (arquitectura, «Seguridad y privacidad»). Row Level Security de Postgres queda como refuerzo posible, no para el piloto.
- Copias de seguridad diarias con recuperación a un punto en el tiempo (la ofrece cualquier Postgres administrado).

## Versionado con Flyway

**Sí se puede usar Flyway con Python.** Flyway no se mete en el código de la aplicación: es una herramienta aparte (CLI o imagen de Docker `flyway/flyway`) que aplica archivos SQL numerados a la base y lleva el registro en la tabla `flyway_schema_history`. Le da igual que la API esté en Python, Java o cualquier otro lenguaje. La edición Community es gratuita y de código abierto ([repositorio de Flyway](https://github.com/flyway/flyway)).

**Decidido: Flyway en lugar de Alembic** (Fozz, 2026-12-26). Encaja con la forma de trabajar del proyecto: igual que las entradas de `docs/context/`, una migración aplicada nunca se edita, cada cambio es un archivo nuevo numerado, y Flyway lo vigila con un checksum.

| | Flyway | Alembic |
| --- | --- | --- |
| Lenguaje de las migraciones | SQL puro: triggers, PostGIS, índices parciales y exclusiones se escriben tal cual | Python; lo avanzado termina en `op.execute("…SQL…")` |
| Generación automática | No: cada cambio se escribe a mano | Sí, compara con los modelos de SQLAlchemy (y hay que revisarlo, porque no detecta todo) |
| Deshacer (`undo`) | Solo en ediciones de pago ([Redgate](https://www.red-gate.com/hub/product-learning/flyway/secrets-of-flyway-teams-undo)). En Community se corrige con una migración nueva hacia adelante | Incluido (`downgrade`) |
| Dónde corre | Contenedor aparte en CI y en el despliegue, antes de levantar la API | Dentro del entorno de Python de la API |
| Quién lo lee | Cualquiera que sepa SQL, incluido Octavio si su base es Postgres | Hace falta conocer SQLAlchemy |

El costo de Flyway: los modelos de SQLAlchemy y el SQL se mantienen a mano por separado. Se mitiga con una prueba en CI que levanta Postgres, aplica las migraciones y verifica que los modelos coinciden con el esquema.

**Estructura propuesta** (dentro de la carpeta de la API cuando exista):

```text
db/
  flyway.toml                         # conexión por variables de entorno, sin secretos
  migrations/
    V001__extensiones_y_esquemas.sql  # postgis, esquemas, usuarios de base
    V002__identidad_y_privado.sql
    V003__logistica_base.sql          # region, ubicacion, tramo, vehiculo
    V004__catalogo.sql
    V005__reglas.sql
    V006__auditoria.sql               # transicion, evento, trigger de inmutabilidad
    V007__mercado.sql
    V008__logistica_envios.sql        # cotizacion_flete, envio, pierna, evidencia
    V009__pagos_y_fiscal.sql
    V010__motor_eventos_datos.sql
    V011__transiciones_operacion.sql  # contenido inicial de auditoria.transicion
    R__vistas_datos.sql               # vistas repetibles: se reaplican si cambian
  seed/
    S001__producto_y_regiones.sql     # datos de catálogo para desarrollo
```

Reglas: `V<NNN>__<descripcion>.sql` en orden y sin huecos; nunca se edita una migración ya aplicada en otro entorno; `validateOnMigrate` activo; las migraciones repetibles (`R__`) solo para vistas y funciones.

## Pendientes

- [x] Confirmado por Fozz (2026-12-26): Flyway, los esquemas por módulo y los estados de la operación.
- [x] Transformación: la hace el dueño del café y t lo recupera el vendedor; no hay un pago aparte (entradas 0041 y 0043).
- [x] Café comprado fuera de la red: no se admite en el piloto (entrada 0045). Si se admite después, el lote llevará una marca de origen no verificado.
- [ ] Escribir las migraciones `V001` a `V011` cuando Fozz lo pida (todavía no hay código).
- [ ] Definir con Octavio el formato de `motor.corrida_motor.problema` y `solucion` cuando se fusione la frontera con el contrato de corridas.
- [x] Plazos, cancelación y disputas: `docs/maquina-de-estados.md` (entradas 0048 y 0049).
- [ ] Tablas de rutas y paradas cuando se conceptualice el paso 6 (consolidación y ruteo).
- [ ] Porcentajes de reparto del excedente y tasas de comisión del piloto.
- [ ] Tasas de retención validadas con un contador.
