"""Pruebas con las reglas y los perfiles reales del proyecto."""

from __future__ import annotations

import unittest
from pathlib import Path

from src.experto import (
    buscar_procedimiento,
    cargar_definicion,
    cargar_perfiles,
    construir_motor,
    parametros_pendientes,
    preparar_hechos,
)

RAIZ = Path(__file__).resolve().parents[1]
PARAMETROS = RAIZ / "data" / "parametros.json"
PARAMETROS_EJEMPLO = RAIZ / "data" / "parametros_ejemplo.json"


class PruebasDefinicion(unittest.TestCase):
    def test_estructura(self):
        definicion = cargar_definicion()
        self.assertGreaterEqual(len(definicion["reglas"]), 8)
        self.assertGreaterEqual(len(definicion["procedimientos"]), 3)
        ids = {r["id"] for r in definicion["reglas"]}
        self.assertIn("R-NOTA-01", ids)
        self.assertIn("R-CAN-02", ids)
        self.assertIn("R-PRA-01", ids)

    def test_todas_las_reglas_citan_fuente(self):
        for regla in cargar_definicion()["reglas"]:
            fuente = regla.get("fuente") or {}
            self.assertTrue(fuente.get("archivo"), regla["id"])
            self.assertTrue(fuente.get("localizador"), regla["id"])

    def test_parametros_documentados(self):
        pendientes = parametros_pendientes(construir_motor().parametros)
        self.assertEqual(pendientes, [])

    def test_parametros_ejemplo_completos(self):
        motor = construir_motor(parametros=PARAMETROS_EJEMPLO)
        self.assertEqual(parametros_pendientes(motor.parametros), [])

    def test_procedimiento_por_alias(self):
        self.assertEqual(buscar_procedimiento("matricula")["id"], "matricula_inicial")
        self.assertEqual(buscar_procedimiento("cancelacion")["id"], "cancelacion")
        self.assertIsNone(buscar_procedimiento("inexistente"))


class PruebasPerfiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.perfiles = cargar_perfiles()
        cls.motor_ejemplo = construir_motor(parametros=PARAMETROS_EJEMPLO)
        cls.motor_real = construir_motor(parametros=PARAMETROS)

    def _evaluar(self, nombre: str, motor=None):
        motor = motor or self.motor_ejemplo
        return motor.evaluar(preparar_hechos(self.perfiles[nombre]["hechos"]))

    def test_porcentajes_calculados(self):
        hechos = preparar_hechos(self.perfiles["practica_ok"]["hechos"])
        self.assertAlmostEqual(hechos["creditos.pct_aprobados"], 71.9, places=1)
        self.assertAlmostEqual(hechos["creditos.pct_profesional"], 85.4, places=1)

    def test_practica_habilitada(self):
        resultado = self._evaluar("practica_ok", self.motor_real)
        self.assertTrue(resultado.conclusiones["practica.habilitada"])
        self.assertTrue(resultado.conclusiones["practica.puede_inscribir"])

    def test_practica_sin_creditos(self):
        resultado = self._evaluar("practica_sin_creditos", self.motor_real)
        self.assertFalse(resultado.conclusiones["practica.habilitada"])
        self.assertNotIn("practica.puede_inscribir", resultado.conclusiones)

    def test_practica_sin_desglose_pide_datos(self):
        resultado = self._evaluar("practica_sin_desglose", self.motor_real)
        self.assertNotIn("practica.habilitada", resultado.conclusiones)
        estados = {r.id: r.estado for r in resultado.reglas}
        self.assertEqual(estados["R-PRA-01"], "datos_faltantes")
        self.assertIn("creditos.profesionales_aprobados", resultado.explicacion)

    def test_practica_umbral_configurable(self):
        resultado = self._evaluar("practica_ok", self.motor_ejemplo)
        self.assertFalse(resultado.conclusiones["practica.habilitada"])

    def test_cancelacion_no_procede(self):
        resultado = self._evaluar("cancelacion_post50")
        self.assertFalse(resultado.conclusiones["cancelacion.procede"])

    def test_cancelacion_aprobada(self):
        resultado = self._evaluar("cancelacion_post50_aprobada")
        self.assertTrue(resultado.conclusiones["cancelacion.procede"])

    def test_cancelacion_minimo_documentado(self):
        resultado = self._evaluar("cancelacion_post50_aprobada", self.motor_real)
        self.assertTrue(resultado.conclusiones["cancelacion.procede"])
        resultado = self._evaluar("cancelacion_post50", self.motor_real)
        self.assertFalse(resultado.conclusiones["cancelacion.procede"])

    def test_nota_baja(self):
        resultado = self._evaluar("nota_baja")
        self.assertFalse(resultado.conclusiones["asignatura.aprobada"])
        self.assertFalse(resultado.conclusiones["asignatura.evaluaciones_cumple"])

    def test_grado_habilitado(self):
        resultado = self._evaluar("grado_ok")
        self.assertTrue(resultado.conclusiones["grado.habilitado"])

    def test_matricula_incompleta(self):
        resultado = self._evaluar("matricula_incompleta")
        self.assertFalse(resultado.conclusiones["matricula.procede"])

    def test_explicacion_reporta_fuentes(self):
        resultado = self._evaluar("nota_baja")
        texto = resultado.explicacion.lower()
        self.assertIn("r-nota-01", texto)
        self.assertIn("no se aprueba", texto)


if __name__ == "__main__":
    unittest.main()
