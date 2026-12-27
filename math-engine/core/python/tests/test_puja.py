import copy
import itertools
import json
import random
import unittest
from pathlib import Path

from puja.motor import RondaInvalida, huella, repartir, resolver
from puja.simulacion import ESCENARIOS, REPARTO, ronda_al_azar, simular

EJEMPLO = json.loads((Path(__file__).parent.parent / "puja/ejemplos/ronda.json").read_text(encoding="utf-8"))


def fuerza_bruta(ronda):
    """Mayor excedente total, calculado de otra forma para contrastar."""
    vs, ts = list(ronda["vendedores"]), list(ronda["fletes"])
    cs = list(ronda["compradores"])
    mejor = 0
    for k in range(1, min(len(cs), len(vs), len(ts)) + 1):
        for c in itertools.combinations(cs, k):
            for v in itertools.permutations(vs, k):
                for t in itertools.permutations(ts, k):
                    s = [ronda["compradores"][a] - ronda["vendedores"][b] - ronda["fletes"][d][b] for a, b, d in zip(c, v, t)]
                    if min(s) >= 0:
                        mejor = max(mejor, sum(s))
    return mejor


class RondaDeEjemplo(unittest.TestCase):
    """La ronda resuelta en docs/maquina-de-estados.md."""

    def test_resultado(self):
        filas = [
            (v.comprador, v.vendedor, v.transportista, v.excedente, v.paga_comprador, v.recibe_vendedor, v.recibe_transportista, v.recibe_comercia)
            for v in resolver(EJEMPLO)
        ]
        self.assertEqual(
            filas,
            [
                ("C1", "V2", "T2", 330_000, 1_284_500, 1_026_000, 225_500, 33_000),
                ("C2", "V1", "T1", 280_000, 1_202_000, 956_000, 218_000, 28_000),
            ],
        )

    def test_huella(self):
        self.assertEqual(huella(EJEMPLO), "f2071f5dd75ed1644abba90ef7eb7ab735ba181c79cfdaea7bf4e0cf50e73cc5")


class Reglas(unittest.TestCase):
    def test_invariantes_en_rondas_al_azar(self):
        azar = random.Random(7)
        for i in range(300):
            ronda = ronda_al_azar(azar, *list(ESCENARIOS.values())[i % 3], REPARTO)
            ventas = resolver(ronda)
            self.assertEqual(sum(v.excedente for v in ventas), fuerza_bruta(ronda))
            for lado in ("comprador", "vendedor", "transportista"):
                ids = [getattr(v, lado) for v in ventas]
                self.assertEqual(len(ids), len(set(ids)))
            for v in ventas:
                self.assertEqual(v.paga_comprador, v.recibe_vendedor + v.recibe_transportista + v.recibe_comercia)
                self.assertLessEqual(v.paga_comprador, ronda["compradores"][v.comprador])
                self.assertGreaterEqual(v.recibe_vendedor, ronda["vendedores"][v.vendedor])
                self.assertGreaterEqual(v.recibe_transportista, ronda["fletes"][v.transportista][v.vendedor])

    def test_centavos_sobrantes_al_vendedor(self):
        self.assertEqual(repartir(1_003, 900, 100, REPARTO), (1_002, 901, 101, 0))

    def test_empate_completo_gana_el_id_menor_sin_importar_el_orden(self):
        ronda = {
            "compradores": {"C2": 1_000, "C1": 1_000},
            "vendedores": {"V1": 500},
            "fletes": {"T2": {"V1": 100}, "T1": {"V1": 100}},
            "reparto_pb": REPARTO,
        }
        (venta,) = resolver(ronda)
        self.assertEqual((venta.comprador, venta.transportista), ("C1", "T1"))

    def test_sin_combinacion_viable(self):
        ronda = copy.deepcopy(EJEMPLO)
        ronda["compradores"] = {"C1": 1}
        self.assertEqual(resolver(ronda), [])

    def test_empate_prefiere_mas_ventas(self):
        # C1 con V1 deja 100; C1 con V2 y C2 con V1 también suman 100, pero venden dos.
        ronda = {
            "compradores": {"C1": 200, "C2": 150},
            "vendedores": {"V1": 100, "V2": 150},
            "fletes": {"T1": {"V1": 0, "V2": 0}, "T2": {"V1": 0, "V2": 0}},
            "reparto_pb": REPARTO,
        }
        self.assertEqual([(v.comprador, v.vendedor) for v in resolver(ronda)], [("C1", "V2"), ("C2", "V1")])

    def test_excedente_cero_si_se_vende(self):
        ronda = {"compradores": {"C1": 600}, "vendedores": {"V1": 500}, "fletes": {"T1": {"V1": 100}}, "reparto_pb": REPARTO}
        (venta,) = resolver(ronda)
        self.assertEqual((venta.paga_comprador, venta.recibe_comercia), (600, 0))

    def test_entradas_invalidas(self):
        cambios = {
            "reparto que no suma 100%": lambda r: r["reparto_pb"].update(plataforma=0),
            "monto negativo": lambda r: r["vendedores"].update(V1=-1),
            "monto con decimales": lambda r: r["compradores"].update(C1=1.5),
            "flete a vendedor desconocido": lambda r: r["fletes"]["T1"].update(V9=1),
            "campo faltante": lambda r: r.pop("fletes"),
            "demasiados actores": lambda r: r["compradores"].update({f"X{i}": 1 for i in range(6)}),
        }
        for nombre, cambiar in cambios.items():
            with self.subTest(nombre):
                ronda = copy.deepcopy(EJEMPLO)
                cambiar(ronda)
                with self.assertRaises(RondaInvalida):
                    resolver(ronda)


class Simulacion(unittest.TestCase):
    def test_misma_semilla_mismo_resultado(self):
        self.assertEqual(simular("equilibrado", rondas=20), simular("equilibrado", rondas=20))

    def test_rebajar_nunca_aumenta_las_compras_de_c1(self):
        compras = [f["c1_compra"] for f in simular("falta café", rondas=100)]
        self.assertEqual(compras, sorted(compras, reverse=True))


if __name__ == "__main__":
    unittest.main()
