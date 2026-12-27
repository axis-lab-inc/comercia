# ComercIA · Motor matemático

Código del motor matemático y de sus herramientas de depuración. El marco matemático, el protocolo de benchmark y el contrato de corridas están en [`docs/math-context/README.md`](../docs/math-context/README.md). Los issues de esta carpeta usan la categoría `MATH_ENGINE` (ver «Catálogo de issues» en [`CLAUDE.md`](../CLAUDE.md)).

> Estado: estructura inicial. Tienen código el depurador (`debugger/`: frontend y API con datos sintéticos) y un mock de la puja (`core/python/`). Todavía no hay solver ni resultados de benchmark.

## Estructura

```
math-engine/
├── debugger/
│   ├── frontend/        # interfaz de depuración (React + TypeScript, datos mock)
│   └── backend/         # API FastAPI entre el depurador y el motor (datos sintéticos)
├── core/
│   ├── python/          # implementación de referencia
│   ├── cpp/             # implementación comparable en C++
│   └── rust/            # implementación comparable en Rust
├── contracts/           # esquemas JSON versionados y contrato SHA-256 de corridas
├── datasets/            # manifiestos, procedencia y licencias de datasets
└── benchmarks/
    ├── specifications/  # problemas, datos, métricas y criterios de aceptación
    ├── runs/            # manifiestos inmutables de cada corrida
    └── plots/           # gráficas y reportes generados desde las corridas
```

## Cómo se conectan

1. `contracts/` define los formatos que comparten todas las demás carpetas: instancia, corrida, métricas y trazas.
2. `core/` resuelve los problemas; las tres implementaciones leen y escriben esos formatos.
3. `debugger/backend/` expone las corridas de `core/` por HTTP; `debugger/frontend/` las visualiza para depurar.
4. `benchmarks/` ejecuta campañas sobre instancias de `datasets/` y guarda cada corrida en `runs/`.

Ninguna carpeta muestra como resultado real lo que venga de un mock o de datos sintéticos.
