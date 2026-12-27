"""Mide qué gana un comprador si declara un máximo menor al real.

Los datos son inventados: sirven para comparar reglas, no para predecir precios.
Supone que vendedores y transportistas declaran sus montos reales.
"""

import random

from .motor import resolver

REPARTO = {"comprador": 3500, "vendedor": 2000, "transportista": 3500, "plataforma": 1000}
REPARTOS = {
    "35/20/35/10": REPARTO,
    "30/40/20/10": {"comprador": 3000, "vendedor": 4000, "transportista": 2000, "plataforma": 1000},
}
ESCENARIOS = {  # compradores, vendedores, transportistas
    "sobra café": (2, 4, 4),
    "equilibrado": (3, 3, 3),
    "falta café": (4, 2, 3),
}
REBAJAS = (0, 2, 5, 10, 15, 20)


def ronda_al_azar(azar, compradores, vendedores, transportistas, reparto):
    """Montos por 100 kg, en centavos, con distribución uniforme."""
    vs = [f"V{i}" for i in range(1, vendedores + 1)]
    return {
        "compradores": {f"C{i}": azar.randint(1_050_000, 1_500_000) for i in range(1, compradores + 1)},
        "vendedores": {v: azar.randint(850_000, 1_150_000) for v in vs},
        "fletes": {
            f"T{i}": {v: azar.randint(100_000, 200_000) for v in vs} for i in range(1, transportistas + 1)
        },
        "reparto_pb": reparto,
    }


def _rebajar(ronda, quienes, porcentaje):
    declarados = {
        c: m * (100 - porcentaje) // 100 if c in quienes else m for c, m in ronda["compradores"].items()
    }
    return {**ronda, "compradores": declarados}


def simular(escenario, reparto=REPARTO, rondas=1000, semilla=42, rebajas=REBAJAS, todos=False):
    """Promedios por ronda, en centavos. Todas las rebajas usan las mismas rondas.

    Rebaja C1 o, con todos=True, todos los compradores. La ganancia de C1 es su
    máximo real menos lo que paga, o 0 si no compra.
    """
    if rondas < 1:
        raise ValueError("rondas debe ser al menos 1")
    azar = random.Random(semilla)
    muestras = [ronda_al_azar(azar, *ESCENARIOS[escenario], reparto) for _ in range(rondas)]
    filas = []
    for rebaja in rebajas:
        ganancia = compras = ventas_totales = vendedores = transportistas = comercia = 0
        for real in muestras:
            quienes = real["compradores"] if todos else ("C1",)
            for venta in resolver(_rebajar(real, quienes, rebaja)):
                ventas_totales += 1
                piso = real["vendedores"][venta.vendedor]
                flete = real["fletes"][venta.transportista][venta.vendedor]
                vendedores += venta.recibe_vendedor - piso
                transportistas += venta.recibe_transportista - flete
                comercia += venta.recibe_comercia
                if venta.comprador == "C1":
                    compras += 1
                    ganancia += real["compradores"]["C1"] - venta.paga_comprador
        filas.append(
            {
                "rebaja": rebaja,
                "c1_compra": compras / rondas,
                "c1_ganancia": ganancia / rondas,
                "ventas": ventas_totales / rondas,
                "vendedores": vendedores / rondas,
                "transportistas": transportistas / rondas,
                "comercia": comercia / rondas,
            }
        )
    return filas
