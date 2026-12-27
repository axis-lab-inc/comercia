# 0018 · Arquitectura de la aplicación (borrador)

- **Fecha:** 2026-12-12
- **Autor de la petición:** Fozz
- **Entrada anterior:** 0015-depurador-fullstack-math-engine.md (en `main`; las 0016 y 0017 están en los PR abiertos #11 y #12, y la 0011 en el #5)

## Petición

Conversación del 2026-12-10:

> Haremos la fusión después, él va a trabajar en eso y nosotros trabajaremos en la arquitectura de la aplicación

> Para el backend estaba pensando que usaramos Python, Django es una buena sugerencia

> No, no hemos definido muchas cosas:
>
> 1. Monolitica o Microservicios
> 2. Que tipo de base de datos vamos a usar
> 3. ¿Habrá Kafka o algo así para el tracking de los transportistas?
> 4. ¿Qué casos de uso tenemos?

> Los pagos creo que sería bueno empezar solo con pagos digitales (tipo Dimo, PayPal y agregar la tarjeta de crédito en la app)

Conversación del 2026-12-12:

> Dejemos de lado, lo qu esta haciendo Octavio y enfoquémonos en lo que estamos haciendo nosotros. Como propuesta de la arquitectura de la aplicación estaba pensando hacer unos ajustes:
>
> * Backend: Python con FastAPI
> * Frontend: React con TypeScript
> * Base de datos: ¿Conviene separar bases de datos, una para la aplicación y otra para el motor de grafos que está trabajando Octavio? Octavio recomienda MongoDB, pero creo que para esta parte del proyecto conviene PostgreSQL

> El backend solo va a ser un rest (de momento) que despacha la información al backend con React, no necesito interfaz gráfica

> Haz commit y abre un PR

## Decisiones

- Backend: Python con FastAPI, monolito modular, por ahora solo una API REST que sirve al frontend React, sin interfaz gráfica propia (ni panel de administración en el backend). Reemplaza a Django, que se había elegido el 2026-12-10 y nunca llegó a `main`.
- Frontend: React con TypeScript (Vite) como PWA, consumiendo la API por un cliente generado del OpenAPI de FastAPI. Reemplaza a Next.js, elegido el 2026-12-10.
- Base de datos de la aplicación: PostgreSQL con PostGIS.
- Recomendación: separar la base de la aplicación de la del motor. Se hablan solo por el contrato JSON; ninguna lee la otra. La tecnología de la base del motor la decide el motor (MongoDB es aceptable para corridas; Postgres con JSONB es la opción más barata de operar).
- Medios de pago del piloto: DiMo, PayPal y tarjeta dentro de la app (campos del proveedor incrustados); sin efectivo. DiMo debe llegar al vendedor o a un proveedor que divida el pago, nunca a una cuenta de ComercIA.
- Por indicación de Fozz, el documento deja de lado el diseño del motor y solo define la frontera con él.
- Propuestas pendientes de confirmar: monolito modular en vez de microservicios; tracking sin Kafka en el piloto (eventos con evidencia, GPS por etapas con WebSockets y Redis, bus de eventos solo a gran escala); lista de casos de uso por actor; una orden = un vendedor con el flete como segundo pago; canales PWA + panel interno + WhatsApp.
- Hallazgo: el split de Mercado Pago para marketplaces en México es 1:1 (un vendedor por pago más comisión); no se encontró confirmado un split hacia varios destinatarios. Stripe Connect no ofrece pagos transfronterizos de autoservicio desde plataformas mexicanas.
- Número `0018`: `main` llega a la 0015 y los PR abiertos piden 0011, 0016 y 0017 (regla de la 0013).

## Cambios

- Nuevo `docs/architecture.md`: principios, vista general, actores y roles, casos de uso, módulos, flujo de un pedido, red de dos niveles, modelo de datos inicial, base de datos, frontera con el motor, tracking de transportistas, pagos, stack, seguridad y lo que no se construye todavía.
- `docs/README.md`: enlace al documento de arquitectura.
- No cambia el concepto del producto; `docs/whitepaper.md` no se modifica.

## Pendientes

- [ ] Fozz: confirmar monolito modular, tracking sin Kafka, casos de uso, división del pago y canales.
- [ ] Elegir proveedor de autenticación y cola de tareas.
- [ ] Validar con Mercado Pago el split hacia varios destinatarios y con Stripe la operación desde México.
- [ ] Alinear los estados de la orden con la máquina de estados B2B cuando se fusionen los PR #11 y #12.
- [ ] Fusionar la frontera aplicación–motor con el contrato de corridas (Fozz y Octavio, más adelante).
- [ ] Elegir PAC y validar retenciones con un contador.
- [ ] Detallar columnas del modelo de datos y la máquina de estados de envíos.

## Prompt de continuación

Estás retomando ComercIA. Lee `CLAUDE.md`, todas las entradas de `docs/context/`, `docs/whitepaper.md`, `docs/context-flujo-negocio/README.md` y `docs/architecture.md`. La aplicación es un monolito modular con API en FastAPI, frontend en React con TypeScript como PWA y PostgreSQL con PostGIS; el motor matemático es un componente aparte con su propia base, al que la aplicación solo le habla por un contrato JSON. Confirma con Fozz las propuestas pendientes (monolito, tracking sin Kafka, casos de uso, división del pago, canales) y después detalla el modelo de datos y la máquina de estados de pedidos y envíos, alineada con la del mercado B2B. No escribas código sin que el usuario lo pida.
