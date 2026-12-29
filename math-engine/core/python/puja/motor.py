"""Resuelve una ronda de puja probando todas las combinaciones.

Reglas: docs/whitepaper.md y docs/maquina-de-estados.md (entradas 0048, 0050, 0054 y 0056).
Los montos son enteros en centavos y los porcentajes, puntos base (35% = 3500).
"""

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime

PARTES = {"comprador", "vendedor", "transportista", "plataforma"}
MAX_POR_LADO = 5  # la búsqueda es exhaustiva: con más actores tarda demasiado


class RondaInvalida(ValueError):
    """La entrada no cumple el formato o las reglas."""


@dataclass(frozen=True)
class Venta:
    comprador: str
    vendedor: str
    transportista: str
    excedente: int
    paga_comprador: int
    recibe_vendedor: int
    recibe_transportista: int
    recibe_comercia: int


def _monto(valor, nombre):
    if type(valor) is not int or valor < 0:
        raise RondaInvalida(f"{nombre} debe ser un entero en centavos, mayor o igual a 0")


def _fecha(valor, nombre):
    try:
        return datetime.strptime(valor, "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        raise RondaInvalida(f"{nombre} debe ser una fecha UTC como 2026-12-28T15:00:00Z") from None


def validar(ronda):
    try:
        compradores, vendedores = ronda["compradores"], ronda["vendedores"]
        fletes, reparto = ronda["fletes"], ronda["reparto_pb"]
    except KeyError as falta:
        raise RondaInvalida(f"falta el campo {falta}") from None
    if set(reparto) != PARTES:
        raise RondaInvalida(f"reparto_pb debe tener exactamente: {sorted(PARTES)}")
    for parte, pb in reparto.items():
        _monto(pb, f"reparto_pb.{parte}")
    if sum(reparto.values()) != 10_000:
        raise RondaInvalida("reparto_pb debe sumar 10000 (100%)")
    for nombre, lado in (("compradores", compradores), ("vendedores", vendedores), ("fletes", fletes)):
        if len(lado) > MAX_POR_LADO:
            raise RondaInvalida(f"{nombre}: máximo {MAX_POR_LADO} en este mock")
    for grupo in (compradores, vendedores):
        for actor, monto in grupo.items():
            _monto(monto, actor)
    for transportista, cotizaciones in fletes.items():
        for vendedor, monto in cotizaciones.items():
            if vendedor not in vendedores:
                raise RondaInvalida(f"{transportista} cotiza a un vendedor desconocido: {vendedor}")
            _monto(monto, f"{transportista}-{vendedor}")
    if "publicadas" in ronda:
        if set(ronda["publicadas"]) != set(compradores):
            raise RondaInvalida("publicadas debe tener una fecha por cada comprador, sin sobrantes")
        for comprador, fecha in ronda["publicadas"].items():
            _fecha(fecha, f"publicadas.{comprador}")


def repartir(maximo, piso, flete, reparto):
    """Devuelve (paga comprador, recibe vendedor, recibe transportista, recibe ComercIA)."""
    excedente = maximo - piso - flete
    if excedente < 0:
        raise RondaInvalida("la combinación no es viable")
    descuento = excedente * reparto["comprador"] // 10_000
    transporte = excedente * reparto["transportista"] // 10_000
    plataforma = excedente * reparto["plataforma"] // 10_000
    # Los centavos sobrantes van al vendedor.
    vendedor = excedente - descuento - transporte - plataforma
    return maximo - descuento, piso + vendedor, flete + transporte, plataforma


def _asignaciones(ronda):
    """Genera todas las asignaciones; cada actor participa como máximo una vez."""
    compradores = sorted(ronda["compradores"])
    opciones = {
        c: [
            (c, v, t, ronda["compradores"][c] - ronda["vendedores"][v] - flete)
            for t, cotizaciones in sorted(ronda["fletes"].items())
            for v, flete in sorted(cotizaciones.items())
            if ronda["compradores"][c] - ronda["vendedores"][v] - flete >= 0
        ]
        for c in compradores
    }

    def avanzar(i, usados, elegidas):
        if i == len(compradores):
            yield elegidas
            return
        yield from avanzar(i + 1, usados, elegidas)
        for opcion in opciones[compradores[i]]:
            v, t = ("v", opcion[1]), ("t", opcion[2])
            if v not in usados and t not in usados:
                yield from avanzar(i + 1, usados | {v, t}, elegidas + (opcion,))

    return avanzar(0, frozenset(), ())


def elegir(ronda):
    """Devuelve la asignación ganadora: tuplas (comprador, vendedor, transportista, excedente).

    Orden: mayor excedente total, más ventas, mayor excedente de la venta menos
    favorecida, operaciones publicadas primero e identificador menor.

    Antigüedad: se ordenan las fechas de publicación de los compradores que sí compran, de
    la más antigua a la más reciente, y se comparan una por una. Si la ronda no trae
    "publicadas", ese criterio se omite.
    """
    validar(ronda)
    fechas = {c: _fecha(f, c) for c, f in ronda.get("publicadas", {}).items()}

    def prioridad(asignacion):
        excedentes = [o[3] for o in asignacion]
        return (
            -len(excedentes),
            -min(excedentes, default=0),
            sorted(fechas[o[0]] for o in asignacion) if fechas else [],
            [o[:3] for o in asignacion],
        )

    # Primero solo el excedente total: el desempate se calcula para las que empatan.
    mejor, empatadas = -1, []
    for asignacion in _asignaciones(ronda):
        total = sum([o[3] for o in asignacion])
        if total > mejor:
            mejor, empatadas = total, [asignacion]
        elif total == mejor:
            empatadas.append(asignacion)
    return min(empatadas, key=prioridad)


def resolver(ronda):
    """Elige la asignación ganadora, reparte el excedente y devuelve sus ventas."""
    ventas = []
    for c, v, t, excedente in elegir(ronda):
        cuenta = repartir(
            ronda["compradores"][c], ronda["vendedores"][v], ronda["fletes"][t][v], ronda["reparto_pb"]
        )
        ventas.append(Venta(c, v, t, excedente, *cuenta))
    return ventas


def huella(ronda):
    """SHA-256 del JSON con claves ordenadas y sin espacios.

    Solo identifica la entrada; no es todavía el contrato de corridas del issue #2.
    """
    texto = json.dumps(ronda, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(texto.encode()).hexdigest()
