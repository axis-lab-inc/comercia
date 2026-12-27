# 0047 · Comisión encadenada y café de fuera en la base de datos

- **Fecha:** 2026-12-26
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0043-procesador-y-origen-del-lote.md (en esta rama); el motivo y el ejemplo están en la 0045 (PR #27)

## Petición

> 2. No entiendo bien el punto 2, nosotros manejariamos todas las etapas de la produccion aunque haya más involucrados. 3. El caso del café que venga fuera de comercIA ¿es nuestra responsabilidad llevar todos esos pasos?

> Me parece bien

## Decisiones

- Resuelve los dos primeros pendientes de la 0043.
- `asignacion` y `venta` guardan `costo_previo_centavos`: lo que el vendedor pagó antes por ese café. La comisión se calcula sobre el precio menos ese costo y nunca es negativa. Para un productor vale 0.
- El costo previo se obtiene siguiendo `lote.venta_origen_id`, así que no lo declara el vendedor.
- En el piloto, la API no deja publicar un lote de un procesador o una empacadora si su origen no llega a una venta de ComercIA.

## Cambios

- `docs/base-de-datos.md`: `lote`, `asignacion`, `venta`, operaciones encadenadas y pendientes.
- Se corrige una línea del primer ejemplo que aún decía «Comisión = 1,400 MXN»; la comisión correcta, 1,325.77, ya estaba en la tabla desde la 0040.
- La imagen del diagrama no cambia: solo muestra las columnas principales.

## Pendientes

- [ ] Siguen los demás pendientes de la 0040.

## Prompt de continuación

Lee la 0045 y `docs/base-de-datos.md`. La comisión se calcula sobre el precio final menos `costo_previo_centavos`. Sigue el issue #10. No escribas migraciones sin que el usuario lo pida.
