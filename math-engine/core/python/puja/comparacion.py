"""Compara las reglas de precio sobre las mismas rondas inventadas (entradas 0057 y 0058)."""

import os
import random
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

from .motor import elegir
from .reglas import REGLAS, REGLAS_VENDEDOR, TOPES
from .simulacion import ESCENARIOS, REPARTO, ronda_al_azar

GRUPOS = {"precio": REGLAS, "vendedores": REGLAS_VENDEDOR}
TODAS = REGLAS | REGLAS_VENDEDOR  # los nombres repetidos son la misma regla
CAMBIOS = tuple(range(0, 31, 2))  # porcentajes que se prueban al declarar


_medidas = {}  # el punto estable repite muchas mediciones; `muestras` mantiene vivas las listas


@lru_cache(maxsize=None)
def muestras(escenario, rondas, semilla, error=10):
    """Las mismas rondas que `simular`, con una fecha de publicación que se va turnando.

    `referencias` es la estimación que ComercIA tiene del piso real de cada vendedor, con un
    error uniforme de hasta ±`error` por ciento. Usa otro azar para no alterar las rondas.
    """
    azar, ruido = random.Random(semilla), random.Random(f"referencias-{semilla}")
    lista = []
    for i in range(rondas):
        ronda = ronda_al_azar(azar, *ESCENARIOS[escenario], REPARTO)
        n = len(ronda["compradores"])
        ronda["publicadas"] = {c: f"2026-01-01T{(i + k) % n:02}:00:00Z" for k, c in enumerate(ronda["compradores"])}
        ronda["referencias"] = {
            v: round(m * (1 + ruido.uniform(-error, error) / 100)) for v, m in ronda["vendedores"].items()
        }
        lista.append(ronda)
    return lista


def declarar(real, c1=0, v1=0, t1=0, otros_c=0, otros_v=0, otros_t=0):
    """Porcentajes: los compradores bajan su máximo; vendedores y transportistas suben su mínimo."""
    return {
        **real,
        "compradores": {
            c: m * (100 - (c1 if c == "C1" else otros_c)) // 100 for c, m in real["compradores"].items()
        },
        "vendedores": {v: m * (100 + (v1 if v == "V1" else otros_v)) // 100 for v, m in real["vendedores"].items()},
        "fletes": {
            t: {v: m * (100 + (t1 if t == "T1" else otros_t)) // 100 for v, m in q.items()}
            for t, q in real["fletes"].items()
        },
    }


def con_tope(real, declarada, tope):
    """Limita cada piso a la referencia más `tope` por ciento.

    Quien quería declarar más baja hasta el tope si su piso real cabe; si no cabe, se queda
    fuera de la ronda (en la práctica, tendría que presentar evidencia).
    """
    limites = {v: r * (100 + tope) // 100 for v, r in real["referencias"].items()}
    pisos = {v: min(m, limites[v]) for v, m in declarada["vendedores"].items() if real["vendedores"][v] <= limites[v]}
    return {
        **declarada,
        "vendedores": pisos,
        "fletes": {t: {v: m for v, m in q.items() if v in pisos} for t, q in declarada["fletes"].items()},
    }


def medir(regla, lista, **cambios):
    """Promedios por ronda, en centavos, contra los montos reales de cada actor."""
    clave = (regla, id(lista), tuple(cambios.get(k, 0) for k in ("c1", "v1", "t1", "otros_c", "otros_v", "otros_t")))
    if clave not in _medidas:
        _medidas[clave] = _medir(regla, lista, cambios)
    return _medidas[clave]


def _medir(regla, lista, cambios):
    claves = ("ventas", "compradores", "vendedores", "transportistas", "comercia", "C1", "V1", "T1")
    suma = dict.fromkeys(claves, 0)
    for real in lista:
        ronda = declarar(real, **cambios)
        if regla in TOPES:
            ronda = con_tope(real, ronda, TOPES[regla])
        for x in TODAS[regla](ronda):
            c = real["compradores"][x.comprador] - x.paga_comprador
            v = x.recibe_vendedor - real["vendedores"][x.vendedor]
            t = x.recibe_transportista - real["fletes"][x.transportista][x.vendedor]
            for clave, monto in (("ventas", 1), ("compradores", c), ("vendedores", v), ("transportistas", t), ("comercia", x.recibe_comercia)):
                suma[clave] += monto
            for actor, monto in ((x.comprador, c), (x.vendedor, v), (x.transportista, t)):
                if actor in suma:
                    suma[actor] += monto
    return {k: n / len(lista) for k, n in suma.items()}


def mejor_cambio(regla, lista, quien, **fijos):
    """(porcentaje que más le conviene a `quien`, ganancia relativa contra ser honesto)."""
    ganancias = {x: medir(regla, lista, **{**fijos, quien.lower(): x})[quien] for x in CAMBIOS}
    mejor = max(CAMBIOS, key=lambda x: (ganancias[x], -x))
    return mejor, (ganancias[mejor] / ganancias[0] - 1 if ganancias[0] else 0.0)


def punto_estable(regla, lista, lados):
    """Porcentajes en que a nadie de `lados` le conviene cambiar por más de 1%, y si se llegó a ese punto.

    Si las respuestas se repiten en ciclo, devuelve el promedio redondeado del ciclo y False.
    Todos los actores de un lado usan el mismo porcentaje. `lados` es una parte de "cvt".
    """
    nivel = dict.fromkeys("cvt", 0)
    vistos = []
    while tuple(nivel.values()) not in vistos:
        vistos.append(tuple(nivel.values()))
        quieto = True
        for lado in lados:
            actor = lado.upper() + "1"
            fijos = todos(nivel)
            ahora = medir(regla, lista, **fijos)[actor]
            mejor, _ = mejor_cambio(regla, lista, actor, **fijos)
            if medir(regla, lista, **{**fijos, actor.lower(): mejor})[actor] > ahora * 1.01:
                nivel[lado] = mejor
                quieto = False
        if quieto:
            return nivel, True
    ciclo = vistos[vistos.index(tuple(nivel.values())) :]
    return {lado: round(sum(n[i] for n in ciclo) / len(ciclo)) for i, lado in enumerate("cvt")}, False


def todos(nivel):
    return {f"{lado}1": x for lado, x in nivel.items()} | {f"otros_{lado}": x for lado, x in nivel.items()}


def evaluar(tarea):
    regla, escenario, rondas, semilla, error = tarea
    lista = muestras(escenario, rondas, semilla, error)
    fila = {
        "regla": regla,
        "escenario": escenario,
        "semilla": semilla,
        "comprador": mejor_cambio(regla, lista, "C1"),
        "vendedor": mejor_cambio(regla, lista, "V1"),
        "transportista": mejor_cambio(regla, lista, "T1"),
        "maximo_posible": sum(o[3] for real in lista for o in elegir(real)) / rondas,
        "honestos": medir(regla, lista),
    }
    for nombre, lados in (("compradores", "c"), ("todos", "cvt")):
        nivel, estable = punto_estable(regla, lista, lados)
        fila[nombre] = {"nivel": nivel, "estable": estable, "resultado": medir(regla, lista, **todos(nivel))}
    return fila


def comparar(rondas=1000, semillas=(42,), reglas=tuple(REGLAS), procesos=None, error=10):
    """Evalúa cada regla y escenario en paralelo. El orden de salida es fijo."""
    if rondas < 1:
        raise ValueError("rondas debe ser al menos 1")
    tareas = [(r, e, rondas, s, error) for s in semillas for e in ESCENARIOS for r in reglas]
    with ProcessPoolExecutor(procesos or max(1, (os.cpu_count() or 2) * 3 // 4)) as grupo:
        return list(grupo.map(evaluar, tareas))
