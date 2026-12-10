"""Sistema experto: reglas institucionales con trazabilidad."""

from .motor import MotorExperto, ResultadoEvaluacion, aplanar, comparar, preparar_hechos
from .reglas import (
    buscar_procedimiento,
    cargar_definicion,
    cargar_parametros,
    cargar_perfiles,
    construir_motor,
    listar_reglas,
    parametros_pendientes,
)

__all__ = [
    "MotorExperto",
    "ResultadoEvaluacion",
    "aplanar",
    "comparar",
    "preparar_hechos",
    "buscar_procedimiento",
    "cargar_definicion",
    "cargar_parametros",
    "cargar_perfiles",
    "construir_motor",
    "listar_reglas",
    "parametros_pendientes",
]
