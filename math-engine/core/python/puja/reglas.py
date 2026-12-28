"""Reglas de precio alternativas para comparar con la actual (issue #31, entradas 0057 y 0058).

- actual: gana el mayor excedente y el comprador recibe 35% como descuento sobre su máximo.
- corte: gana el mayor excedente y el comprador paga el máximo más bajo con el que habría
  ganado. Ese precio depende de los demás, no de lo que él declaró.
- orden: los compradores pasan por orden de publicación y cada uno toma la combinación más
  barata que quede, a un precio fijo.

En corte y orden, `margen_pb` es lo mínimo que se paga por encima de piso + flete, y se fija
antes de la ronda. Lo que el comprador paga sobre piso + flete se divide entre vendedor,
transportista y ComercIA en la misma proporción que hoy (20, 35 y 10 de 65).

Contra los pisos inflados (entrada 0058):

- corte_doble: además, el vendedor recibe el piso más alto con el que habría vendido. Si lo
  que paga el comprador no alcanza, la diferencia la pone ComercIA (monto negativo).
- referencia: el vendedor recibe exactamente un precio fijado antes de la ronda, y vende si
  su piso no lo supera. El margen es para el transportista y ComercIA (35 y 10 de 45). Los compradores eligen por orden de publicación, como en `orden`.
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


def _inflar(ronda, margen_pb):
    return {
        **ronda,
        "vendedores": {v: _con_margen(m, margen_pb) for v, m in ronda["vendedores"].items()},
        "fletes": {t: {v: _con_margen(m, margen_pb) for v, m in q.items()} for t, q in ronda["fletes"].items()},
    }


def _total(asignacion):
    return sum(o[3] for o in asignacion)


def _sin_comprador(ronda, c):
    menos = {**ronda, "compradores": {k: m for k, m in ronda["compradores"].items() if k != c}}
    if "publicadas" in ronda:
        menos["publicadas"] = {k: f for k, f in ronda["publicadas"].items() if k != c}
    return menos


def _sin_vendedor(ronda, v):
    return {
        **ronda,
        "vendedores": {k: m for k, m in ronda["vendedores"].items() if k != v},
        "fletes": {t: {k: m for k, m in q.items() if k != v} for t, q in ronda["fletes"].items()},
    }


def corte(ronda, margen_pb=0):
    validar(ronda)
    con_margen = _inflar(ronda, margen_pb)
    ganadora = elegir(con_margen)
    ventas = []
    for c, v, t, _ in ganadora:
        aporte = _total(ganadora) - _total(elegir(_sin_comprador(con_margen, c)))
        ventas.append(_venta(ronda, c, v, t, ronda["compradores"][c] - aporte))
    return ventas


def corte_doble(ronda, margen_pb=0):
    validar(ronda)
    con_margen = _inflar(ronda, margen_pb)
    ganadora = elegir(con_margen)
    total = _total(ganadora)
    partes = ronda["reparto_pb"]
    ventas = []
    for c, v, t, _ in ganadora:
        maximo, piso, flete = ronda["compradores"][c], ronda["vendedores"][v], ronda["fletes"][t][v]
        paga = maximo - (total - _total(elegir(_sin_comprador(con_margen, c))))
        limite = con_margen["vendedores"][v] + total - _total(elegir(_sin_vendedor(con_margen, v)))
        recibe = limite * 10_000 // (10_000 + margen_pb)  # se le quita el margen
        resto = paga - recibe - flete
        transporte = max(resto, 0) * partes["transportista"] // (partes["transportista"] + partes["plataforma"])
        ventas.append(Venta(c, v, t, maximo - piso - flete, paga, recibe, flete + transporte, resto - transporte))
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


def referencia(ronda, precio, margen_pb=0):
    validar(ronda)
    fijos = {v: precio for v, piso in ronda["vendedores"].items() if piso <= precio}
    con_precio = {
        **ronda,
        "vendedores": fijos,
        "fletes": {t: {v: m for v, m in q.items() if v in fijos} for t, q in ronda["fletes"].items()},
    }
    partes = ronda["reparto_pb"]
    ventas = []
    for x in orden(con_precio, margen_pb):
        flete = ronda["fletes"][x.transportista][x.vendedor]
        margen = x.paga_comprador - precio - flete
        plataforma = margen * partes["plataforma"] // (partes["transportista"] + partes["plataforma"])
        excedente = ronda["compradores"][x.comprador] - ronda["vendedores"][x.vendedor] - flete
        ventas.append(
            Venta(x.comprador, x.vendedor, x.transportista, excedente, x.paga_comprador, precio, flete + margen - plataforma, plataforma)
        )
    return ventas


REGLAS = {
    "actual": resolver,
    "corte": corte,
    "corte+5%": lambda r: corte(r, 500),
    "corte+10%": lambda r: corte(r, 1_000),
    "orden+5%": lambda r: orden(r, 500),
    "orden+10%": lambda r: orden(r, 1_000),
}
# Remedios contra los pisos inflados; todos los de corte llevan 5% de margen. El número tras "tope" es lo que se admite sobre la
# referencia del vendedor; el tope lo aplica `comparacion.con_tope`, antes de la puja.
REGLAS_VENDEDOR = {
    "actual": resolver,
    "actual tope 10": resolver,
    "corte+5%": REGLAS["corte+5%"],
    "corte tope 0": REGLAS["corte+5%"],
    "corte tope 5": REGLAS["corte+5%"],
    "corte tope 10": REGLAS["corte+5%"],
    "corte doble": lambda r: corte_doble(r, 500),
    "ref. 9,500": lambda r: referencia(r, 950_000, 500),
    "ref. 10,000": lambda r: referencia(r, 1_000_000, 500),
    "ref. 10,500": lambda r: referencia(r, 1_050_000, 500),
}
TOPES = {"actual tope 10": 10, "corte tope 0": 0, "corte tope 5": 5, "corte tope 10": 10}
