"""Compara las reglas de precio sobre las mismas rondas inventadas (entrada 0057)."""

import os
import random
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

from .motor import elegir
from .reglas import REGLAS
from .simulacion import ESCENARIOS, REPARTO, ronda_al_azar

CAMBIOS = tuple(range(0, 31, 2))  # porcentajes que se prueban al declarar


_medidas = {}  # el punto estable repite muchas mediciones; `muestras` mantiene vivas las listas


@lru_cache(maxsize=None)
def muestras(escenario, rondas, semilla):
    """Las mismas rondas que `simular`, con una fecha de publicación que se va turnando."""
    azar = random.Random(semilla)
    lista = []
    for i in range(rondas):
        ronda = ronda_al_azar(azar, *ESCENARIOS[escenario], REPARTO)
        n = len(ronda["compradores"])
        ronda["publicadas"] = {c: f"2026-01-01T{(i + k) % n:02}:00:00Z" for k, c in enumerate(ronda["compradores"])}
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
        for x in REGLAS[regla](declarar(real, **cambios)):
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
    regla, escenario, rondas, semilla = tarea
    lista = muestras(escenario, rondas, semilla)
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


def comparar(rondas=1000, semillas=(42,), reglas=tuple(REGLAS), procesos=None):
    """Evalúa cada regla y escenario en paralelo. El orden de salida es fijo."""
    if rondas < 1:
        raise ValueError("rondas debe ser al menos 1")
    tareas = [(r, e, rondas, s) for s in semillas for e in ESCENARIOS for r in reglas]
    with ProcessPoolExecutor(procesos or max(1, (os.cpu_count() or 2) * 3 // 4)) as grupo:
        return list(grupo.map(evaluar, tareas))
