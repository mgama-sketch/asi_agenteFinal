"""Pruebas del motor de reglas (sin dependencias externas)."""

from __future__ import annotations

import unittest

from src.experto.motor import MotorExperto, aplanar, comparar


REGLAS = [
    {
        "id": "T-NOTA",
        "nombre": "Nota mínima",
        "prioridad": 10,
        "cuando": [{"campo": "asignatura.nota", "op": "existe"}],
        "requiere": [{"campo": "asignatura.nota", "op": ">=", "parametro": "nota_minima"}],
        "entonces": {"campo": "asignatura.aprobada", "valor": True, "mensaje": "Aprueba."},
        "alternativa": {"campo": "asignatura.aprobada", "valor": False, "mensaje": "No aprueba."},
        "fuente": {"archivo": "estatuto.pdf", "localizador": "p. 7"},
    },
    {
        "id": "T-MATRICULA",
        "nombre": "Requiere aprobación para inscribir",
        "prioridad": 5,
        "cuando": [{"campo": "asignatura.aprobada", "op": "==", "valor": True}],
        "requiere": [{"campo": "estudiante.matriculado", "op": "==", "valor": True}],
        "entonces": {"campo": "puede_inscribir", "valor": True, "mensaje": "Puede inscribir."},
        "alternativa": {"campo": "puede_inscribir", "valor": False, "mensaje": "No puede inscribir."},
    },
]


class PruebasComparar(unittest.TestCase):
    def test_operadores(self):
        self.assertTrue(comparar(3.0, ">=", 3.0))
        self.assertFalse(comparar(2.9, ">=", 3.0))
        self.assertTrue(comparar("Practica", "==", "practica"))
        self.assertTrue(comparar(70, ">", 50))
        self.assertTrue(comparar("cancelacion", "in", ["cancelacion", "grado"]))
        self.assertTrue(comparar("grado", "not_in", ["cancelacion"]))
        self.assertTrue(comparar("x", "existe", None))
        self.assertFalse(comparar(None, "existe", None))

    def test_dato_faltante_devuelve_none(self):
        self.assertIsNone(comparar(None, ">=", 3.0))
        self.assertIsNone(comparar("no numérico", ">", 3))

    def test_operador_invalido(self):
        with self.assertRaises(ValueError):
            comparar(1, "~=", 1)

    def test_aplanar(self):
        self.assertEqual(
            aplanar({"a": {"b": 1}, "c": 2}),
            {"a.b": 1, "c": 2},
        )


class PruebasMotor(unittest.TestCase):
    def test_regla_aplicada(self):
        motor = MotorExperto(REGLAS, {"nota_minima": 3.0})
        resultado = motor.evaluar({"asignatura": {"nota": 3.5}})
        self.assertTrue(resultado.conclusiones["asignatura.aprobada"])

    def test_alternativa(self):
        motor = MotorExperto(REGLAS, {"nota_minima": 3.0})
        resultado = motor.evaluar({"asignatura": {"nota": 2.5}})
        self.assertFalse(resultado.conclusiones["asignatura.aprobada"])
        estados = {r.id: r.estado for r in resultado.reglas}
        self.assertEqual(estados["T-NOTA"], "alternativa")

    def test_parametro_no_configurado(self):
        motor = MotorExperto(REGLAS, {"nota_minima": None})
        resultado = motor.evaluar({"asignatura": {"nota": 4.0}})
        self.assertNotIn("asignatura.aprobada", resultado.conclusiones)
        estados = {r.id: r.estado for r in resultado.reglas}
        self.assertEqual(estados["T-NOTA"], "no_configurada")
        self.assertIn("no evaluable", resultado.explicacion.lower())

    def test_encadenamiento(self):
        motor = MotorExperto(REGLAS, {"nota_minima": 3.0})
        resultado = motor.evaluar({"asignatura": {"nota": 4.0}, "estudiante": {"matriculado": True}})
        self.assertTrue(resultado.conclusiones["puede_inscribir"])
        self.assertGreaterEqual(resultado.iteraciones, 2)

    def test_encadenamiento_sin_matricula(self):
        motor = MotorExperto(REGLAS, {"nota_minima": 3.0})
        resultado = motor.evaluar({"asignatura": {"nota": 4.0}, "estudiante": {"matriculado": False}})
        self.assertFalse(resultado.conclusiones["puede_inscribir"])

    def test_datos_faltantes_no_inventa(self):
        motor = MotorExperto(REGLAS, {"nota_minima": 3.0})
        resultado = motor.evaluar({})
        self.assertEqual(resultado.conclusiones, {})
        self.assertTrue(any(r.estado in {"datos_faltantes", "no_aplica"} for r in resultado.reglas))

    def test_conflicto_de_prioridad(self):
        reglas = [
            {
                "id": "A",
                "nombre": "Alta",
                "prioridad": 10,
                "cuando": [{"campo": "x", "op": "==", "valor": 1}],
                "requiere": [],
                "entonces": {"campo": "salida", "valor": "alta"},
            },
            {
                "id": "B",
                "nombre": "Baja",
                "prioridad": 1,
                "cuando": [{"campo": "x", "op": "==", "valor": 1}],
                "requiere": [],
                "entonces": {"campo": "salida", "valor": "baja"},
            },
        ]
        resultado = MotorExperto(reglas, {}).evaluar({"x": 1})
        self.assertEqual(resultado.conclusiones["salida"], "alta")
        self.assertEqual(len(resultado.conflictos), 1)

    def test_regla_invalida(self):
        with self.assertRaises(ValueError):
            MotorExperto([{"id": "X", "nombre": "x", "cuando": [], "entonces": {}}], {})
        with self.assertRaises(ValueError):
            MotorExperto(
                [{"id": "X", "nombre": "x", "cuando": [{"campo": "a", "op": "??", "valor": 1}], "entonces": {}}],
                {},
            )
        with self.assertRaises(ValueError):
            MotorExperto(
                [
                    {"id": "X", "nombre": "x", "cuando": [], "entonces": {}},
                    {"id": "X", "nombre": "y", "cuando": [], "entonces": {}},
                ],
                {},
            )


if __name__ == "__main__":
    unittest.main()
