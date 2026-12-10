"""Evalúa el sistema experto con los perfiles reales y escribe la tabla.

Uso:
    python scripts/evaluar_experto.py

Genera ``resultados/evaluacion_experta.md`` y ``resultados/evaluacion_experta.csv``.
No usa API ni red: sólo reglas, parámetros y perfiles del repositorio.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.config import DIR_DATOS, DIR_RESULTADOS
from src.experto import (
    cargar_definicion,
    cargar_perfiles,
    construir_motor,
    parametros_pendientes,
    preparar_hechos,
)

PARAMETROS = DIR_DATOS / "parametros.json"
PARAMETROS_ALT = DIR_DATOS / "parametros_ejemplo.json"


def _etiqueta(campo: str, valor: object) -> str:
    texto = "Sí" if valor is True else "No" if valor is False else str(valor)
    return f"{campo}={texto}"


def evaluar(ruta_parametros: Path) -> list[dict]:
    motor = construir_motor(parametros=ruta_parametros)
    perfiles = cargar_perfiles()
    filas: list[dict] = []
    for nombre, datos in perfiles.items():
        resultado = motor.evaluar(preparar_hechos(datos["hechos"]))
        decisiones = [
            _etiqueta(r.conclusion["campo"], r.conclusion["valor"])
            for r in resultado.reglas
            if r.estado in {"aplicada", "alternativa"} and r.conclusion
        ]
        no_aplicadas = [r.id for r in resultado.reglas if r.estado == "datos_faltantes"]
        sin_configurar = [r.id for r in resultado.reglas if r.estado == "no_configurada"]
        filas.append(
            {
                "perfil": nombre,
                "decisiones": "; ".join(decisiones) if decisiones else "sin decisión",
                "reglas_aplicadas": sum(
                    1 for r in resultado.reglas if r.estado in {"aplicada", "alternativa"}
                ),
                "reglas_evaluadas": len(resultado.reglas),
                "datos_faltantes": ", ".join(no_aplicadas) or "—",
                "sin_configurar": ", ".join(sin_configurar) or "—",
                "iteraciones": resultado.iteraciones,
            }
        )
    return filas


def main() -> None:
    definicion = cargar_definicion()
    perfiles = cargar_perfiles()
    filas = evaluar(PARAMETROS)
    filas_alt = evaluar(PARAMETROS_ALT)
    pendientes = parametros_pendientes(construir_motor(parametros=PARAMETROS).parametros)

    DIR_RESULTADOS.mkdir(parents=True, exist_ok=True)
    ruta_csv = DIR_RESULTADOS / "evaluacion_experta.csv"
    with open(ruta_csv, "w", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)

    decididos = sum(1 for fila in filas if fila["decisiones"] != "sin decisión")
    lineas = [
        "# Evaluación del sistema experto",
        "",
        f"- Reglas institucionales: **{len(definicion['reglas'])}**",
        f"- Procedimientos administrativos: **{len(definicion['procedimientos'])}**",
        f"- Perfiles evaluados: **{len(perfiles)}**",
        f"- Umbrales sin configurar: **{len(pendientes)}**"
        + (f" ({', '.join(pendientes)})" if pendientes else ""),
        f"- Perfiles con al menos una decisión: **{decididos} de {len(perfiles)}**",
        "",
        "## Umbrales vigentes (`data/parametros.json`)",
        "",
        "| Parámetro | Valor | Fuente |",
        "|---|---|---|",
        "| `academico.nota_minima` | 3.0 | Estatuto, Art. 30 |",
        "| `academico.evaluaciones_minimas` | 3 | Estatuto, Art. 27 |",
        "| `practica.creditos_profesionales_min` | 63 (77 % de 82) | Malla, prerrequisito C |",
        "| `cancelacion.minimo_creditos` | 10 | Estatuto, Art. 10 |",
        "| `grado.pct_min` | 100 % | Estatuto, Art. 52 |",
        "",
        "## Decisiones por perfil",
        "",
        "| Perfil | Decisión | Reglas aplicadas | Datos faltantes |",
        "|---|---|---|---|",
    ]
    for fila in filas:
        lineas.append(
            f"| `{fila['perfil']}` | {fila['decisiones']} | "
            f"{fila['reglas_aplicadas']}/{fila['reglas_evaluadas']} | "
            f"{fila['datos_faltantes']} |"
        )

    lineas += [
        "",
        "## Escenario de parametrización (`data/parametros_ejemplo.json`)",
        "",
        "El mismo motor con un umbral de práctica más exigente (74 créditos, 90 %):",
        "",
        "| Perfil | Decisión |",
        "|---|---|",
    ]
    for fila in filas_alt:
        lineas.append(f"| `{fila['perfil']}` | {fila['decisiones']} |")

    lineas += [
        "",
        "## Lectura",
        "",
        "El motor decide con hechos y umbrales documentados; cuando el perfil no",
        "trae el desglose de créditos del componente profesional, la regla queda",
        "en `datos_faltantes` y el agente pide el dato en lugar de suponerlo. El",
        "escenario alterno demuestra que cambiar un parámetro cambia la decisión",
        "sin tocar el código.",
        "",
    ]
    ruta_md = DIR_RESULTADOS / "evaluacion_experta.md"
    ruta_md.write_text("\n".join(lineas), encoding="utf-8")
    print(f"Tabla escrita en {ruta_md}")
    print(f"CSV escrito en {ruta_csv}")


if __name__ == "__main__":
    main()
