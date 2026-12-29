import copy
import itertools
import json
import random
import unittest
from pathlib import Path

from puja.comparacion import comparar, con_tope, declarar, medir, muestras
from puja.motor import RondaInvalida, elegir, huella, repartir, resolver
from puja.reglas import REGLAS, REGLAS_VENDEDOR, corte, corte_doble, orden, referencia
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
            "falta la fecha de un comprador": lambda r: r.update(publicadas={"C1": "2026-12-28T10:00:00Z"}),
            "fecha sin formato UTC": lambda r: r.update(publicadas={"C1": "2026-12-28", "C2": "2026-12-28"}),
            "demasiados actores": lambda r: r["compradores"].update({f"X{i}": 1 for i in range(6)}),
        }
        for nombre, cambiar in cambios.items():
            with self.subTest(nombre):
                ronda = copy.deepcopy(EJEMPLO)
                cambiar(ronda)
                with self.assertRaises(RondaInvalida):
                    resolver(ronda)


def ronda_4000():
    """Una venta de 4,000 MXN (C1-V2-T1) contra dos de 1,800 y 2,200 (C1-V2-T2 y C2-V1-T1)."""
    return {
        "compradores": {"C1": 1_000_000, "C2": 950_000},
        "vendedores": {"V1": 600_000, "V2": 500_000},
        "fletes": {"T1": {"V1": 130_000, "V2": 100_000}, "T2": {"V2": 320_000}},
        "reparto_pb": REPARTO,
    }


def combinaciones(ronda):
    return [(v.comprador, v.vendedor, v.transportista) for v in resolver(ronda)]


class Desempate(unittest.TestCase):
    """Casos pedidos en la revisión del PR #32 (entrada 0056)."""

    DOS_VENTAS = [("C1", "V2", "T2"), ("C2", "V1", "T1")]

    def test_4000_contra_4000_ganan_dos_ventas(self):
        self.assertEqual(combinaciones(ronda_4000()), self.DOS_VENTAS)
        self.assertEqual([v.excedente for v in resolver(ronda_4000())], [180_000, 220_000])

    def test_4001_contra_4000_gana_el_mayor_excedente(self):
        ronda = ronda_4000()
        ronda["fletes"]["T1"]["V2"] -= 100  # 1 MXN
        self.assertEqual(combinaciones(ronda), [("C1", "V2", "T1")])

    def test_mismas_ventas_decide_la_menos_favorecida(self):
        # Quedan dos opciones de dos ventas: 1,800 + 2,200 y 2,700 + 1,300.
        # Por identificador ganaría la segunda, que empieza con C1-V1.
        ronda = ronda_4000()
        del ronda["fletes"]["T1"]["V2"]
        self.assertEqual(combinaciones(ronda), self.DOS_VENTAS)

    def ronda_antiguedad(self, **publicadas):
        return {
            "compradores": {"C1": 1_000, "C2": 1_000, "C3": 1_000},
            "vendedores": {"V1": 500, "V2": 500},
            "fletes": {"T1": {"V1": 100}, "T2": {"V2": 100}},
            "reparto_pb": REPARTO,
            "publicadas": {c: f"2026-12-28T{hora}:00:00Z" for c, hora in publicadas.items()},
        }

    def test_antiguedad_ganan_las_publicadas_primero(self):
        ronda = self.ronda_antiguedad(C1="12", C2="10", C3="11")
        self.assertEqual([c for c, _, _ in combinaciones(ronda)], ["C2", "C3"])

    def test_antiguedad_si_empata_la_primera_decide_la_siguiente(self):
        ronda = self.ronda_antiguedad(C1="10", C2="12", C3="11")
        self.assertEqual([c for c, _, _ in combinaciones(ronda)], ["C1", "C3"])

    def test_misma_antiguedad_decide_el_identificador(self):
        ronda = self.ronda_antiguedad(C1="10", C2="10", C3="10")
        self.assertEqual(combinaciones(ronda), [("C1", "V1", "T1"), ("C2", "V2", "T2")])

    def test_la_antiguedad_no_le_gana_al_excedente(self):
        ronda = self.ronda_antiguedad(C1="10", C2="11", C3="12")
        ronda["compradores"].update(C2=1_001, C3=1_001)
        self.assertEqual([c for c, _, _ in combinaciones(ronda)], ["C2", "C3"])

    def test_permutar_las_entradas_no_cambia_el_resultado(self):
        azar = random.Random(56)

        def revolver(dato):
            if not isinstance(dato, dict):
                return dato
            claves = list(dato)
            azar.shuffle(claves)
            return {k: revolver(dato[k]) for k in claves}

        for i in range(200):
            # Montos muy redondos, para que haya muchos empates.
            vendedores = {f"V{n}": azar.choice([500, 600]) for n in range(1, 4)}
            ronda = {
                "compradores": {f"C{n}": azar.choice([800, 900]) for n in range(1, 4)},
                "vendedores": vendedores,
                "fletes": {f"T{n}": {v: azar.choice([100, 200]) for v in vendedores} for n in range(1, 4)},
                "reparto_pb": REPARTO,
            }
            if i % 2:
                ronda["publicadas"] = {c: f"2026-12-28T1{azar.randrange(3)}:00:00Z" for c in ronda["compradores"]}
            esperado = resolver(ronda)
            for _ in range(5):
                self.assertEqual(resolver(revolver(ronda)), esperado)


class ReglasDePrecio(unittest.TestCase):
    """Alternativas a la regla actual (entrada 0057)."""

    ALTERNATIVAS = [r for r in REGLAS if r != "actual"]

    def rondas(self, cuantas):
        for escenario in ESCENARIOS:
            yield from muestras(escenario, cuantas, 57)

    def test_nadie_sale_de_sus_limites_y_la_cuenta_cierra(self):
        for ronda in self.rondas(40):
            for regla in self.ALTERNATIVAS:
                ventas = REGLAS[regla](ronda)
                for lado in ("comprador", "vendedor", "transportista"):
                    ids = [getattr(v, lado) for v in ventas]
                    self.assertEqual(len(ids), len(set(ids)))
                for v in ventas:
                    self.assertEqual(v.paga_comprador, v.recibe_vendedor + v.recibe_transportista + v.recibe_comercia)
                    self.assertLessEqual(v.paga_comprador, ronda["compradores"][v.comprador])
                    self.assertGreaterEqual(v.recibe_vendedor, ronda["vendedores"][v.vendedor])
                    self.assertGreaterEqual(v.recibe_transportista, ronda["fletes"][v.transportista][v.vendedor])
                    self.assertGreaterEqual(v.recibe_comercia, 0)

    def ganancia(self, regla, real, comprador, declarado):
        ronda = {**real, "compradores": {**real["compradores"], comprador: declarado}}
        return sum(real["compradores"][comprador] - v.paga_comprador for v in REGLAS[regla](ronda) if v.comprador == comprador)

    def test_a_ningun_comprador_le_conviene_mentir(self):
        # Ronda por ronda, al centavo: ni declarar menos ni declarar más.
        azar = random.Random(31)
        for real in self.rondas(25):
            for regla in self.ALTERNATIVAS:
                for c, maximo in real["compradores"].items():
                    honesto = self.ganancia(regla, real, c, maximo)
                    for _ in range(4):
                        self.assertLessEqual(self.ganancia(regla, real, c, maximo * azar.randint(70, 130) // 100), honesto)

    def test_la_regla_actual_si_premia_mentir(self):
        self.assertTrue(
            any(self.ganancia("actual", r, "C1", r["compradores"]["C1"] * 9 // 10) > self.ganancia("actual", r, "C1", r["compradores"]["C1"]) for r in self.rondas(10))
        )

    def test_el_precio_de_corte_es_el_minimo_para_ganar(self):
        for real in self.rondas(15):
            for v in corte(real, 500):
                for declarado, gana in ((v.paga_comprador + 1, True), (v.paga_comprador - 1, False)):
                    ronda = {**real, "compradores": {**real["compradores"], v.comprador: declarado}}
                    self.assertEqual(v.comprador in {x.comprador for x in corte(ronda, 500)}, gana)

    def test_corte_sin_margen_elige_lo_mismo_que_la_regla_actual(self):
        for ronda in self.rondas(20):
            self.assertEqual([(v.comprador, v.vendedor, v.transportista) for v in corte(ronda)], [o[:3] for o in elegir(ronda)])

    def test_corte_con_un_solo_comprador_paga_costo_mas_margen(self):
        ronda = {"compradores": {"C1": 20_000}, "vendedores": {"V1": 9_000}, "fletes": {"T1": {"V1": 1_000}}, "reparto_pb": REPARTO}
        self.assertEqual(corte(ronda)[0].paga_comprador, 10_000)
        venta = corte(ronda, 650)[0]
        self.assertEqual((venta.paga_comprador, venta.recibe_vendedor, venta.recibe_transportista, venta.recibe_comercia), (10_650, 9_200, 1_350, 100))

    def test_orden_respeta_la_publicacion(self):
        ronda = {
            "compradores": {"C1": 20_000, "C2": 11_000},
            "vendedores": {"V1": 9_000},
            "fletes": {"T1": {"V1": 1_000}},
            "reparto_pb": REPARTO,
            "publicadas": {"C1": "2026-12-28T11:00:00Z", "C2": "2026-12-28T10:00:00Z"},
        }
        (venta,) = orden(ronda, 500)
        self.assertEqual((venta.comprador, venta.paga_comprador), ("C2", 10_500))

    def test_el_ahorro_se_reparte_completo_si_son_honestos(self):
        lista = muestras("equilibrado", 30, 57)
        m = medir("corte", lista)
        total = sum(m[k] for k in ("compradores", "vendedores", "transportistas", "comercia"))
        self.assertAlmostEqual(total, sum(o[3] for r in lista for o in elegir(r)) / 30, places=3)

    def test_comparar_es_reproducible(self):
        a = comparar(5, reglas=("actual", "corte+5%"), procesos=1)
        self.assertEqual(a, comparar(5, reglas=("actual", "corte+5%"), procesos=2))


class PisosInflados(unittest.TestCase):
    """Remedios para que al vendedor no le convenga inflar su piso (entrada 0058)."""

    SIN_VENTAJA = ("corte doble", "ref. 10,000")

    def rondas(self, cuantas):
        for escenario in ESCENARIOS:
            yield from muestras(escenario, cuantas, 58)

    def test_ni_comprador_ni_vendedor_ganan_al_mentir(self):
        azar = random.Random(58)
        for real in self.rondas(20):
            for nombre in self.SIN_VENTAJA:
                regla = REGLAS_VENDEDOR[nombre]
                honesta = regla(real)
                for lado, actor in [("compradores", c) for c in real["compradores"]] + [("vendedores", v) for v in real["vendedores"]]:
                    def gana(ventas):
                        if lado == "compradores":
                            return sum(real[lado][actor] - v.paga_comprador for v in ventas if v.comprador == actor)
                        return sum(v.recibe_vendedor - real[lado][actor] for v in ventas if v.vendedor == actor)

                    for _ in range(3):
                        falsa = {**real, lado: {**real[lado], actor: real[lado][actor] * azar.randint(75, 130) // 100}}
                        self.assertLessEqual(gana(regla(falsa)), gana(honesta))

    def test_limites_y_cuentas(self):
        for real in self.rondas(30):
            for nombre in self.SIN_VENTAJA:
                for v in REGLAS_VENDEDOR[nombre](real):
                    self.assertEqual(v.paga_comprador, v.recibe_vendedor + v.recibe_transportista + v.recibe_comercia)
                    self.assertLessEqual(v.paga_comprador, real["compradores"][v.comprador])
                    self.assertGreaterEqual(v.recibe_vendedor, real["vendedores"][v.vendedor])
                    self.assertGreaterEqual(v.recibe_transportista, real["fletes"][v.transportista][v.vendedor])

    def test_en_corte_doble_comercia_puede_poner_dinero(self):
        ronda = {"compradores": {"C1": 20_000}, "vendedores": {"V1": 9_000}, "fletes": {"T1": {"V1": 1_000}}, "reparto_pb": REPARTO}
        (v,) = corte_doble(ronda)
        # Sin competencia, el comprador paga 10,000 y el vendedor recibe 19,000.
        self.assertEqual((v.paga_comprador, v.recibe_vendedor, v.recibe_transportista, v.recibe_comercia), (10_000, 19_000, 1_000, -10_000))

    def test_un_nombre_repetido_es_la_misma_regla(self):
        for nombre in REGLAS.keys() & REGLAS_VENDEDOR.keys():
            self.assertIs(REGLAS[nombre], REGLAS_VENDEDOR[nombre])

    def test_referencia_deja_fuera_al_piso_mayor(self):
        ronda = {"compradores": {"C1": 20_000}, "vendedores": {"V1": 9_000}, "fletes": {"T1": {"V1": 1_000}}, "reparto_pb": REPARTO}
        self.assertEqual(referencia(ronda, 8_999), [])
        self.assertEqual(referencia(ronda, 9_500)[0].paga_comprador, 10_500)

    def test_tope(self):
        real = {
            "compradores": {"C1": 20_000},
            "vendedores": {"V1": 9_000, "V2": 9_000},
            "fletes": {"T1": {"V1": 1_000, "V2": 1_000}},
            "reparto_pb": REPARTO,
            "referencias": {"V1": 9_000, "V2": 8_000},
        }
        limitada = con_tope(real, declarar(real, v1=30), 10)
        # V1 quería 11,700 y baja a 9,900. V2 no cabe en 8,800 y queda fuera.
        self.assertEqual((limitada["vendedores"], limitada["fletes"]), ({"V1": 9_900}, {"T1": {"V1": 1_000}}))
        self.assertEqual(con_tope(real, declarar(real), 10)["vendedores"], {"V1": 9_000})


class Simulacion(unittest.TestCase):
    def test_misma_semilla_mismo_resultado(self):
        self.assertEqual(simular("equilibrado", rondas=20), simular("equilibrado", rondas=20))

    def test_rebajar_nunca_aumenta_las_compras_de_c1(self):
        compras = [f["c1_compra"] for f in simular("falta café", rondas=100)]
        self.assertEqual(compras, sorted(compras, reverse=True))


if __name__ == "__main__":
    unittest.main()
