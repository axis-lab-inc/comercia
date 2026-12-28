"""Reglas de precio alternativas para comparar con la actual (issue #31, entrada 0057).

- actual: gana el mayor excedente y el comprador recibe 35% como descuento sobre su máximo.
- corte: gana el mayor excedente y el comprador paga el máximo más bajo con el que habría
  ganado. Ese precio depende de los demás, no de lo que él declaró.
- orden: los compradores pasan por orden de publicación y cada uno toma la combinación más
  barata que quede, a un precio fijo.

En corte y orden, `margen_pb` es lo mínimo que se paga por encima de piso + flete, y se fija
antes de la ronda. Lo que el comprador paga sobre piso + flete se divide entre vendedor,
transportista y ComercIA en la misma proporción que hoy (20, 35 y 10 de 65).
"""

from .motor import Venta, elegir, resolver, validar


def _con_margen(monto, margen_pb):
    return -(-monto * (10_000 + margen_pb) // 10_000)  # redondea hacia arriba


def _venta(ronda, c, v, t, precio):
    maximo, piso, flete = ronda["compradores"][c], ronda["vendedores"][v], ronda["fletes"][t][v]
    partes = ronda["reparto_pb"]
    base = partes["vendedor"] + partes["transportista"] + partes["plataforma"]
    extra = precio - piso - flete
    transporte = extra * partes["transportista"] // base
    plataforma = extra * partes["plataforma"] // base
    vendedor = extra - transporte - plataforma  # incluye los centavos sobrantes
    return Venta(c, v, t, maximo - piso - flete, precio, piso + vendedor, flete + transporte, plataforma)


def corte(ronda, margen_pb=0):
    validar(ronda)
    con_margen = {
        **ronda,
        "vendedores": {v: _con_margen(m, margen_pb) for v, m in ronda["vendedores"].items()},
        "fletes": {t: {v: _con_margen(m, margen_pb) for v, m in q.items()} for t, q in ronda["fletes"].items()},
    }
    ganadora = elegir(con_margen)
    total = sum(o[3] for o in ganadora)
    ventas = []
    for c, v, t, _ in ganadora:
        sin_c = {**con_margen, "compradores": {k: m for k, m in ronda["compradores"].items() if k != c}}
        if "publicadas" in ronda:
            sin_c["publicadas"] = {k: f for k, f in ronda["publicadas"].items() if k != c}
        aporte = total - sum(o[3] for o in elegir(sin_c))
        ventas.append(_venta(ronda, c, v, t, ronda["compradores"][c] - aporte))
    return ventas


def orden(ronda, margen_pb=0):
    validar(ronda)
    fechas = ronda.get("publicadas", {})
    libres_v, libres_t = set(ronda["vendedores"]), set(ronda["fletes"])
    ventas = []
    for c in sorted(ronda["compradores"], key=lambda c: (fechas.get(c, ""), c)):
        opciones = [
            (_con_margen(ronda["vendedores"][v] + flete, margen_pb), v, t)
            for t in libres_t
            for v, flete in ronda["fletes"][t].items()
            if v in libres_v
        ]
        if opciones and min(opciones)[0] <= ronda["compradores"][c]:
            precio, v, t = min(opciones)
            libres_v.remove(v)
            libres_t.remove(t)
            ventas.append(_venta(ronda, c, v, t, precio))
    return ventas


REGLAS = {
    "actual": resolver,
    "corte": corte,
    "corte+5%": lambda r: corte(r, 500),
    "corte+10%": lambda r: corte(r, 1_000),
    "orden+5%": lambda r: orden(r, 500),
    "orden+10%": lambda r: orden(r, 1_000),
}
