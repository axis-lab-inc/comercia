# 0060 · Relevo: respuestas de Octavio y tareas para la siguiente sesión

- **Fecha:** 2026-12-28
- **Autor de la petición:** Fozz (droidark)
- **Entrada anterior:** 0059-medir-referencia-antes-del-tope.md

## Petición

> Vamos a continuar mañana, guarda todo para que la sesión de mañana tenga el contexto necesario para reanudar las tareas

## Estado

- `main` está en `6630d1df6a773243a2d85b58bf317db8f4b4ad1f`. Los PR #38 (0056), #39 (0057) y #40 (0058 a 0060) están abiertos, apilados y sin fusionar. Se fusionan en ese orden.
- Octavio respondió en el PR #39 las tres preguntas de la 0057 ([comentario](https://github.com/axis-lab-inc/comercia/pull/39#issuecomment-8164655001)), como revisión técnica preliminar:
  1. **Cálculo de `corte`:** coherente con un precio tipo VCG para el comprador, dentro del modelo actual. Pide comprobar piso efectivo, presupuesto, empates, ausencia de alternativa y redondeo del margen por componente frente al total.
  2. **Supuestos:** válidos como línea base sintética. Para extender conclusiones pide cantidades y utilidades heterogéneas, cambios en ambos sentidos, más semillas, estrategias simultáneas, reservas, caducidad y logística. El punto estable del experimento no prueba un equilibrio de Nash general.
  3. **Quitar el 35% fijo del comprador:** no lo aprueba en esta revisión; requiere validación comercial con los socios.
- Octavio pidió además, con prioridad, una [recomendación de arquitectura](https://github.com/axis-lab-inc/comercia/pull/39#issuecomment-8165025301) y que [tome en cuenta el registro de auditoría F6](https://github.com/axis-lab-inc/comercia/pull/39#issuecomment-8165955358). Todavía no se le contestó.
- Los temas a futuro están en `axis-lab-inc/axis-state-machine`: #51 (F4, riesgo económico), #53 (F5, Price Balance Engine) y #55 (F6, registro de auditoría). Son FUTURE: no autorizan implementación.

## Decisiones

- Ninguna nueva. Siguen vigentes el reparto 35/20/35/10 (0054) y medir la referencia antes de poner un tope (0059).
- **Postura inicial de Claude, sin aprobar ni publicar como respuesta a Octavio:** arquitectura híbrida. Un solo backend con módulos separados, el optimizador de ComercIA aparte y servicios nuevos solo cuando las métricas lo justifiquen. Se propuso sin haber leído a fondo los issues #51, #53 y #55.

## Cambios

- Solo esta entrada.

## Pendientes

Puede hacerlo Claude, cuando Fozz lo pida:

- [ ] Recomendación de arquitectura para Octavio (ADR breve, sin código), como respuesta en el PR #39. Debe elegir A (monolito modular), B (microservicios selectivos) o C (híbrida) y cubrir: responsabilidades de Axis State Machine y del optimizador de ComercIA, sin duplicarlo ni crear dependencias circulares; contratos, sincronía, propiedad de datos, consistencia de reservas e idempotencia; timeouts, fallos, vigencia de snapshots y replay; costos y beneficios; métricas para extraer un servicio; aislamiento del registro F6; diagrama y supuestos pendientes. Fozz todavía no ha contestado si quiere que se redacte y publique.
- [ ] Comprobar los casos límite de `corte` que pidió Octavio y cerrar sus observaciones en el PR #39.
- [ ] Restaurar la línea de resumen del PR #38 cuando Octavio responda; hoy tiene el aviso urgente. Texto original: «Administrative summary: queda decidido que, si dos opciones de la puja empatan en ahorro total, gana la que cierra más ventas. Se agregan las pruebas que pidió Octavio en el #32.»

Depende de Fozz:

- [ ] Llevar a los socios la decisión sobre el 35% del comprador y `corte+5%`.
- [ ] Enviar las 11 preguntas a Mercado Pago y Stripe (issue #29). No hay registro de que se hayan enviado.

Depende de otros:

- [ ] Octavio: confirmar la definición de antigüedad (PR #38). Es una `OBSERVATION` abierta y detiene la fusión.
- [ ] PR #21 (enrolamiento): faltan el token `node-droidark` y el `enrollment_id`, que dependen del nodo C.
- [ ] PR #5 (datasets): en borrador.

## Prompt de continuación

Haz el checkpoint del protocolo. Si el PR #40 sigue abierto, trabaja sobre `feat/vendedores-piso-0058`, porque las entradas 0056 a 0060 todavía no están en `main`. Lee las entradas 0056 a 0060 y los comentarios de los PR #38, #39 y #40, por si Octavio escribió algo nuevo. Resume a Fozz lo que cambió y pregunta si quiere que redactes y publiques la recomendación de arquitectura; antes de escribirla, lee completos los issues #51, #53 y #55 de `axis-lab-inc/axis-state-machine`. No cambies el reparto ni la regla de precio.
