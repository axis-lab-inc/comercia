# Núcleo del motor

Implementaciones del motor, una por lenguaje, que resuelven los mismos problemas con los mismos formatos de entrada y salida (`contracts/`):

- `python/`: implementación de referencia, la primera en escribirse.
- `cpp/` y `rust/`: implementaciones comparables, para el benchmark entre lenguajes.

Problemas del MVP: asignación y ruteo con ventanas de tiempo (CVRPTW). Ver `docs/math-context/README.md`.

Solo hay código en `python/`: un mock de la puja con datos inventados. El motor definitivo todavía no existe.
