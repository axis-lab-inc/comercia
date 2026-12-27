"""Línea de comandos: python3 -m puja resolver RONDA.json | python3 -m puja simular"""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from .motor import huella, resolver
from .simulacion import ESCENARIOS, REPARTOS, simular


def pesos(centavos):
    return f"{centavos / 100:,.2f}"


def mostrar_ronda(ruta, como_json):
    ronda = json.loads(Path(ruta).read_text(encoding="utf-8"))
    ventas = resolver(ronda)
    if como_json:
        print(json.dumps({"entrada_sha256": huella(ronda), "ventas": [asdict(v) for v in ventas]}, indent=2))
        return
    print(f"Entrada SHA-256: {huella(ronda)}")
    print(f"{'Venta':<14}{'Excedente':>12}{'Paga':>12}{'Vendedor':>12}{'Transporte':>12}{'ComercIA':>12}")
    for v in ventas:
        montos = (v.excedente, v.paga_comprador, v.recibe_vendedor, v.recibe_transportista, v.recibe_comercia)
        print(f"{f'{v.comprador}-{v.vendedor}-{v.transportista}':<14}" + "".join(f"{pesos(m):>12}" for m in montos))
    print(f"Excedente total: {pesos(sum(v.excedente for v in ventas))} MXN")


def mostrar_simulacion(rondas, semilla, nombre):
    print(f"Datos inventados · {rondas} rondas por escenario · semilla {semilla}")
    print("MXN promedio por ronda de 100 kg por venta. Vendedores y Transporte: lo que reciben sobre su mínimo.")
    for todos in (False, True):
        for escenario in ESCENARIOS:
            quien = "todos los compradores rebajan" if todos else "solo C1 rebaja"
            print(f"\nReparto {nombre} · {escenario} · {quien}")
            print(
                f"{'Rebaja':>7}{'C1 compra':>11}{'C1 gana':>11}{'Ventas':>8}"
                f"{'Vendedores':>12}{'Transporte':>12}{'ComercIA':>10}"
            )
            for f in simular(escenario, REPARTOS[nombre], rondas, semilla, todos=todos):
                print(
                    f"{f['rebaja']:>6}%{f['c1_compra']:>11.1%}{pesos(f['c1_ganancia']):>11}{f['ventas']:>8.2f}"
                    f"{pesos(f['vendedores']):>12}{pesos(f['transportistas']):>12}{pesos(f['comercia']):>10}"
                )


def main():
    parser = argparse.ArgumentParser(prog="python3 -m puja", description="Mock de la puja con datos inventados")
    ordenes = parser.add_subparsers(dest="orden", required=True)
    r = ordenes.add_parser("resolver", help="resuelve una ronda")
    r.add_argument("archivo")
    r.add_argument("--json", action="store_true", help="salida en JSON, en centavos")
    s = ordenes.add_parser("simular", help="mide qué pasa si un comprador declara menos")
    s.add_argument("--rondas", type=int, default=1000)
    s.add_argument("--semilla", type=int, default=42)
    s.add_argument(
        "--reparto",
        choices=REPARTOS,
        default="35/20/35/10",
        help="comprador/productor/transportista/ComercIA",
    )
    args = parser.parse_args()
    try:
        if args.orden == "resolver":
            mostrar_ronda(args.archivo, args.json)
        else:
            mostrar_simulacion(args.rondas, args.semilla, args.reparto)
    except (OSError, ValueError) as error:
        sys.exit(f"Error: {error}")


if __name__ == "__main__":
    main()
