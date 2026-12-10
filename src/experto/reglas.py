"""Carga y validación de reglas, parámetros y perfiles.

Los archivos viven en ``data/`` y son editables sin tocar el código:
- ``reglas.json``: reglas del sistema experto y procedimientos administrativos.
- ``parametros.json``: umbrales institucionales. Un valor ``null`` significa
  "no configurado": el motor no lo inventa y lo reporta.
- ``perfiles_ejemplo.json``: perfiles para la demostración.
"""

from __future__ import annotations

import json
from pathlib import Path

from .motor import MotorExperto, aplanar

RAIZ = Path(__file__).resolve().parents[2]
DIR_DATOS = RAIZ / "data"
RUTA_REGLAS = DIR_DATOS / "reglas.json"
RUTA_PARAMETROS = DIR_DATOS / "parametros.json"


def _leer_json(ruta: Path) -> dict:
    if not ruta.exists():
        raise FileNotFoundError(f"No se encontró {ruta}")
    return json.loads(ruta.read_text(encoding="utf-8"))


def cargar_definicion(ruta: Path | None = None) -> dict:
    """Carga y valida la estructura de ``reglas.json``."""
    datos = _leer_json(Path(ruta or RUTA_REGLAS))
    if "reglas" not in datos or not isinstance(datos["reglas"], list):
        raise ValueError("reglas.json debe contener una lista 'reglas'.")
    ids = [r.get("id") for r in datos["reglas"]]
    if len(ids) != len(set(ids)):
        raise ValueError("Hay identificadores de regla duplicados.")
    datos.setdefault("procedimientos", [])
    return datos


def cargar_parametros(ruta: Path | None = None) -> dict:
    """Carga los umbrales. Los ``null`` se conservan como no configurados."""
    return _leer_json(Path(ruta or RUTA_PARAMETROS))


def construir_motor(
    ruta_reglas: Path | None = None,
    parametros: Path | None = None,
) -> MotorExperto:
    definicion = cargar_definicion(ruta_reglas)
    umbrales = cargar_parametros(parametros)
    return MotorExperto(definicion["reglas"], umbrales)


def cargar_perfiles(ruta: Path | None = None) -> dict[str, dict]:
    datos = _leer_json(Path(ruta or DIR_DATOS / "perfiles_ejemplo.json"))
    return datos.get("perfiles", {})


def parametros_pendientes(parametros: dict) -> list[str]:
    """Lista los umbrales que están en ``null`` y por tanto bloquean reglas."""
    return sorted(clave for clave, valor in aplanar(parametros).items() if valor is None)


def listar_reglas(ruta: Path | None = None) -> list[dict]:
    definicion = cargar_definicion(ruta)
    return [
        {
            "id": r["id"],
            "nombre": r["nombre"],
            "prioridad": r.get("prioridad", 0),
            "fuente": r.get("fuente", {}),
            "descripcion": r.get("descripcion", ""),
        }
        for r in definicion["reglas"]
    ]


def buscar_procedimiento(nombre: str, ruta: Path | None = None) -> dict | None:
    definicion = cargar_definicion(ruta)
    clave = nombre.strip().lower()
    for procedimiento in definicion["procedimientos"]:
        if procedimiento["id"].lower() == clave or clave in procedimiento.get("alias", []):
            return procedimiento
    return None
