# ComercIA

ComercIA es una red de abasto que conecta **compradores, productores y transportistas** mediante reglas transparentes de negociación, optimización logística y trazabilidad. Su objetivo es encontrar operaciones factibles donde el productor mejore su ingreso, el comprador obtenga un precio competitivo, el transportista aproveche mejor su capacidad y la plataforma cobre una comisión explícita por coordinar la operación.

## Qué problema aborda

Las cadenas de abasto pequeñas suelen tener precios opacos, viajes vacíos, oferta fragmentada y múltiples capas de intermediación. ComercIA busca sustituir la intermediación que no agrega valor por un mercado auditable donde cada actor declara sus límites:

- **Comprador:** demanda, calidad, ubicación, ventana de entrega y precio máximo.
- **Productor:** lote, disponibilidad, calidad, ubicación y precio piso.
- **Transportista:** capacidad, ruta, ventanas y cotización del servicio.
- **ComercIA:** valida reglas, calcula la combinación factible, conserva la trazabilidad y aplica una comisión versionada.

Cooperativas, centros de acopio y proveedores de pago pueden participar como actores de servicio cuando la operación los necesite. El **procesador** (quien compra el grano, lo tuesta, muele y empaca, y vende el producto terminado) y la **empacadora** (quien compra el café ya listo para empacar, lo empaca y lo vende) no son actores de servicio: compran en una operación y venden en otra.

## Cómo se construye

El proyecto se desarrolla de forma incremental y trazable:

1. Se conceptualiza el flujo de negocio y se documentan decisiones e hipótesis.
2. Se investigan fuentes y datasets logísticos antes de fijar benchmarks.
3. Se formalizan los problemas de asignación, ruteo, capacidad, costo y reparto.
4. Se versionan contratos, reglas, datasets, ejecuciones y resultados.
5. Se implementan alternativas equivalentes y se comparan con evidencia reproducible.
6. Solo se optimizan cuellos de botella demostrados mediante métricas y perfiles.

No se declara un algoritmo, mecanismo de mercado o lenguaje ganador sin pruebas reproducibles.

## Mercado B2B y máquina de estados

Los compradores de volumen (cafeterías, procesadores, comercios) negocian mediante una **puja combinatoria restringida**, no trading financiero: el comprador declara su precio máximo, el productor su precio piso y el transportista su cotización, y el motor de clearing elige una combinación factible. El consumidor final no puja: compra a un precio publicado calculado con las mismas reglas.

Cada operación recorre estados auditables, de `BORRADOR` a `LIQUIDADA`, con salidas a `EXPIRADA`, `CANCELADA` y `EN_DISPUTA`. La formulación está en el [whitepaper](docs/whitepaper.md#mercado-b2b-y-máquina-de-estados) y el diseño detallado se sigue en el [issue #10](https://github.com/droidark/comercia/issues/10).

## Componentes

- [Whitepaper](docs/whitepaper.md): concepto, hipótesis y modelo de negocio.
- [Flujo de negocio](docs/context-flujo-negocio/README.md): actores, pasos y issues relacionados.
- [Motor matemático](docs/math-context/README.md): formulaciones, benchmarks, métricas y trazabilidad.
- [Código y estructura del motor](math-engine/README.md): implementaciones, contratos, datasets y depurador.
- [Registro de contexto](docs/context/README.md): historial inmutable de decisiones.

## Estado

El repositorio está en etapa de diseño e implementación inicial. La primera actividad matemática continúa siendo fundamentar el motor y seleccionar datasets logísticos con procedencia y licencia verificables.
