# Documentación matemática

El marco matemático y el plan de evaluación comparativa del motor están en [math-context/README.md](math-context/README.md). El código del motor y su depurador están en [`math-engine/`](../math-engine/README.md).

El documento cubre el modelo de grafos y espacios funcionales, los problemas operativos del MVP, y el protocolo para comparar Python, C++ y Rust con verificaciones, métricas, trazabilidad, detección de cuellos de botella y gráficas reproducibles.

El entorno ejecutable de depuración (React/TypeScript, FastAPI, Uvicorn y pruebas unitarias, todavía con datos sintéticos y sin solver) está en [`math-engine/debugger/`](../math-engine/debugger/README.md).

Para el contexto del producto, decisiones y registro secuencial, consulta:

- [Whitepaper](whitepaper.md)
- [Máquina de estados de la operación](maquina-de-estados.md)
- [Preguntas para el proveedor de pagos](preguntas-proveedor-pagos.md)
- [Flujo de negocio](context-flujo-negocio/README.md)
- [Arquitectura de la aplicación](architecture.md)
- [Registro de contexto](context/)
- [Base de datos de la aplicación](base-de-datos.md)
