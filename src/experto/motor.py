"""Motor de reglas del sistema experto.

El motor evalúa un conjunto de hechos (el perfil del estudiante y su solicitud)
contra reglas declarativas cargadas desde ``data/reglas.json``. No "adivina":
si una regla depende de un umbral que no está configurado o de un dato que el
usuario no suministró, la regla se marca como ``no_configurada`` o
``datos_faltantes`` y el agente lo dice explícitamente.

Características:
- Encadenamiento hacia adelante: una regla puede producir hechos que activan otras.
- Traza completa: por cada regla se registra qué condición se evaluó, con qué
  valor y con qué resultado.
- Resolución de conflictos: si dos reglas concluyen valores distintos para el
  mismo campo, gana la de mayor prioridad y el conflicto se reporta.
- Operadores: ==, !=, >, >=, <, <=, in, not_in, existe.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

OPERADORES = {"==", "!=", ">", ">=", "<", "<=", "in", "not_in", "existe"}


# ---------------------------------------------------------------------------
# Hechos
# ---------------------------------------------------------------------------
def aplanar(datos: dict, prefijo: str = "") -> dict[str, Any]:
    """Convierte un diccionario anidado en claves con punto: ``a.b.c``."""
    plano: dict[str, Any] = {}
    for clave, valor in datos.items():
        nombre = f"{prefijo}{clave}"
        if isinstance(valor, dict):
            plano.update(aplanar(valor, f"{nombre}."))
        else:
            plano[nombre] = valor
    return plano


def preparar_hechos(datos: dict) -> dict:
    """Aplana el perfil y calcula porcentajes de créditos si es posible."""
    hechos = aplanar(datos)
    aprobados = hechos.get("creditos.aprobados")
    totales = hechos.get("creditos.totales")
    if "creditos.pct_aprobados" not in hechos and aprobados and totales:
        hechos["creditos.pct_aprobados"] = round(100 * float(aprobados) / float(totales), 1)
    profesionales = hechos.get("creditos.profesionales_aprobados")
    profesionales_totales = hechos.get("creditos.profesionales_totales")
    if (
        "creditos.pct_profesional" not in hechos
        and profesionales
        and profesionales_totales
    ):
        hechos["creditos.pct_profesional"] = round(
            100 * float(profesionales) / float(profesionales_totales), 1
        )
    return hechos


def _numero(valor: Any) -> float | None:
    if isinstance(valor, bool) or valor is None:
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    try:
        return float(str(valor).replace(",", ".").strip())
    except (TypeError, ValueError):
        return None


def comparar(actual: Any, operador: str, esperado: Any) -> bool | None:
    """Devuelve True/False, o None si falta un dato o el operador no aplica."""
    if operador not in OPERADORES:
        raise ValueError(f"Operador no soportado: {operador}")

    if operador == "existe":
        return actual is not None

    if actual is None:
        return None

    if operador in {"in", "not_in"}:
        if esperado is None:
            return None
        contenido = actual in esperado if isinstance(esperado, (list, tuple, set, str)) else False
        return contenido if operador == "in" else not contenido

    if operador in {">", ">=", "<", "<="}:
        a, b = _numero(actual), _numero(esperado)
        if a is None or b is None:
            return None
        return {">": a > b, ">=": a >= b, "<": a < b, "<=": a <= b}[operador]

    if operador == "==":
        a, b = _numero(actual), _numero(esperado)
        if a is not None and b is not None:
            return a == b
        return str(actual).strip().lower() == str(esperado).strip().lower()

    # !=
    resultado = comparar(actual, "==", esperado)
    return None if resultado is None else not resultado


# ---------------------------------------------------------------------------
# Estructuras de resultado
# ---------------------------------------------------------------------------
@dataclass
class EvaluacionCondicion:
    campo: str
    operador: str
    esperado: Any
    actual: Any
    resultado: bool | None
    origen: str = "hecho"  # "hecho" | "parametro"
    parametro: str | None = None

    def como_dict(self) -> dict:
        return {
            "campo": self.campo,
            "operador": self.operador,
            "esperado": self.esperado,
            "actual": self.actual,
            "resultado": self.resultado,
            "origen": self.origen,
            "parametro": self.parametro,
        }


@dataclass
class EvaluacionRegla:
    id: str
    nombre: str
    prioridad: int
    estado: str
    condiciones: list[EvaluacionCondicion] = field(default_factory=list)
    conclusion: dict | None = None
    mensaje: str = ""
    fuente: dict | None = None
    detalle: str = ""

    def como_dict(self) -> dict:
        return {
            "id": self.id,
            "nombre": self.nombre,
            "prioridad": self.prioridad,
            "estado": self.estado,
            "condiciones": [c.como_dict() for c in self.condiciones],
            "conclusion": self.conclusion,
            "mensaje": self.mensaje,
            "fuente": self.fuente,
            "detalle": self.detalle,
        }


@dataclass
class ResultadoEvaluacion:
    hechos: dict
    reglas: list[EvaluacionRegla]
    conclusiones: dict
    conflictos: list[dict]
    faltantes: list[str]
    no_configuradas: list[str]
    iteraciones: int

    @property
    def explicacion(self) -> str:
        lineas = []
        for regla in self.reglas:
            if regla.estado in {"aplicada", "alternativa"}:
                lineas.append(f"• {regla.id} — {regla.nombre}: {regla.mensaje}")
            elif regla.estado == "no_configurada":
                lineas.append(
                    f"• {regla.id} — {regla.nombre}: no evaluable "
                    f"(falta configurar {regla.detalle})."
                )
        if self.faltantes:
            lineas.append(
                "Datos faltantes para completar la evaluación: " + ", ".join(sorted(self.faltantes))
            )
        if self.conflictos:
            for conflicto in self.conflictos:
                lineas.append(
                    f"• Conflicto en {conflicto['campo']}: {conflicto['detalle']} "
                    f"Se conservó el valor de la regla {conflicto['ganadora']}."
                )
        return "\n".join(lineas) if lineas else "Ninguna regla aplicó con los datos suministrados."

    def como_dict(self) -> dict:
        return {
            "hechos": self.hechos,
            "conclusiones": self.conclusiones,
            "reglas": [r.como_dict() for r in self.reglas],
            "conflictos": self.conflictos,
            "faltantes": sorted(self.faltantes),
            "no_configuradas": sorted(self.no_configuradas),
            "iteraciones": self.iteraciones,
            "explicacion": self.explicacion,
        }


# ---------------------------------------------------------------------------
# Motor
# ---------------------------------------------------------------------------
class MotorExperto:
    """Evalúa reglas declarativas sobre hechos con trazabilidad completa."""

    def __init__(self, reglas: list[dict], parametros: dict | None = None):
        self.reglas = sorted(reglas, key=lambda r: (-int(r.get("prioridad", 0)), r["id"]))
        self.parametros = aplanar(parametros or {})
        self._validar()
        self.campos_derivados = {
            regla[clave]["campo"]
            for regla in self.reglas
            for clave in ("entonces", "alternativa")
            if clave in regla and "campo" in regla[clave]
        }

    # -- validación ---------------------------------------------------------
    def _validar(self) -> None:
        vistos = set()
        for regla in self.reglas:
            for campo in ("id", "nombre", "cuando", "entonces"):
                if campo not in regla:
                    raise ValueError(f"Regla sin '{campo}': {regla}")
            if regla["id"] in vistos:
                raise ValueError(f"Identificador de regla duplicado: {regla['id']}")
            vistos.add(regla["id"])
            for clave in ("entonces", "alternativa"):
                if clave in regla and "campo" not in regla[clave]:
                    raise ValueError(f"Regla {regla['id']}: '{clave}' sin 'campo'")
            for condicion in list(regla["cuando"]) + list(regla.get("requiere", [])):
                if condicion.get("op") not in OPERADORES:
                    raise ValueError(
                        f"Regla {regla['id']}: operador inválido {condicion.get('op')!r}"
                    )
                if "campo" not in condicion:
                    raise ValueError(f"Regla {regla['id']}: condición sin 'campo'")
                if "valor" not in condicion and "parametro" not in condicion and condicion.get("op") != "existe":
                    raise ValueError(
                        f"Regla {regla['id']}: condición sin 'valor' ni 'parametro'"
                    )

    # -- utilidades ---------------------------------------------------------
    def _valor_esperado(self, condicion: dict) -> tuple[Any, str]:
        if "parametro" in condicion:
            nombre = condicion["parametro"]
            return self.parametros.get(nombre), "parametro"
        return condicion.get("valor"), "hecho"

    def _evaluar_condiciones(
        self, condiciones: list[dict], hechos: dict
    ) -> tuple[list[EvaluacionCondicion], str | None]:
        """Devuelve las condiciones evaluadas y un estado global.

        El estado es ``None`` si todas se cumplen, ``"datos_faltantes"`` si falta
        un hecho y ``"no_configurada"`` si falta un parámetro.
        """
        evaluadas: list[EvaluacionCondicion] = []
        for condicion in condiciones:
            esperado, origen = self._valor_esperado(condicion)
            actual = hechos.get(condicion["campo"])
            resultado = comparar(actual, condicion["op"], esperado)
            evaluadas.append(
                EvaluacionCondicion(
                    campo=condicion["campo"],
                    operador=condicion["op"],
                    esperado=esperado,
                    actual=actual,
                    resultado=resultado,
                    origen=origen,
                    parametro=condicion.get("parametro"),
                )
            )

        # Lo decisivo manda: un False explícito no se tapa con un dato faltante.
        if any(c.resultado is False for c in evaluadas):
            return evaluadas, "no_cumple"
        # Sólo es "no configurada" si el parámetro no tiene valor. Si el
        # parámetro existe pero falta el hecho, es "datos_faltantes".
        if any(
            c.resultado is None and c.origen == "parametro" and c.esperado is None
            for c in evaluadas
        ):
            return evaluadas, "no_configurada"
        if any(c.resultado is None for c in evaluadas):
            return evaluadas, "datos_faltantes"
        return evaluadas, None

    # -- evaluación ---------------------------------------------------------
    def evaluar(self, hechos: dict) -> ResultadoEvaluacion:
        actuales = aplanar(hechos)
        evaluadas: dict[str, EvaluacionRegla] = {}
        conclusiones: dict[str, Any] = {}
        conflictos: list[dict] = []
        faltantes: set[str] = set()
        no_configuradas: set[str] = set()
        max_iteraciones = max(1, len(self.reglas) * 2)
        iteraciones = 0

        for iteraciones in range(1, max_iteraciones + 1):
            cambios = False
            for regla in self.reglas:
                if regla["id"] in evaluadas and evaluadas[regla["id"]].estado in {
                    "aplicada",
                    "alternativa",
                    "conflicto",
                }:
                    continue

                condiciones_cuando, estado_cuando = self._evaluar_condiciones(
                    regla["cuando"], actuales
                )
                # Los disparadores definen si la regla es pertinente: si no se
                # conocen, la regla no aplica (no se le piden datos al usuario
                # por reglas de otro trámite). Los datos faltantes se reportan
                # sólo en las condiciones necesarias (`requiere`).
                if estado_cuando == "datos_faltantes":
                    estado_cuando = "no_aplica"
                if estado_cuando == "no_aplica":
                    evaluadas[regla["id"]] = EvaluacionRegla(
                        id=regla["id"],
                        nombre=regla["nombre"],
                        prioridad=int(regla.get("prioridad", 0)),
                        estado="no_aplica",
                        condiciones=condiciones_cuando,
                        fuente=regla.get("fuente"),
                    )
                    continue
                if estado_cuando in {"datos_faltantes", "no_configurada"}:
                    evaluadas[regla["id"]] = EvaluacionRegla(
                        id=regla["id"],
                        nombre=regla["nombre"],
                        prioridad=int(regla.get("prioridad", 0)),
                        estado=estado_cuando,
                        condiciones=condiciones_cuando,
                        fuente=regla.get("fuente"),
                        detalle=self._detalle(condiciones_cuando, estado_cuando),
                    )
                    faltantes.update(
                        c.campo
                        for c in condiciones_cuando
                        if c.resultado is None
                        and c.actual is None
                        and c.campo not in self.campos_derivados
                    )
                    no_configuradas.update(
                        (c.parametro or c.campo)
                        for c in condiciones_cuando
                        if c.resultado is None
                        and c.origen == "parametro"
                        and c.esperado is None
                    )
                    continue
                if estado_cuando == "no_cumple":
                    evaluadas[regla["id"]] = EvaluacionRegla(
                        id=regla["id"],
                        nombre=regla["nombre"],
                        prioridad=int(regla.get("prioridad", 0)),
                        estado="no_aplica",
                        condiciones=condiciones_cuando,
                        fuente=regla.get("fuente"),
                    )
                    continue

                condiciones_requiere, estado_requiere = self._evaluar_condiciones(
                    regla.get("requiere", []), actuales
                )
                todas = condiciones_cuando + condiciones_requiere

                if estado_requiere in {"datos_faltantes", "no_configurada"}:
                    evaluadas[regla["id"]] = EvaluacionRegla(
                        id=regla["id"],
                        nombre=regla["nombre"],
                        prioridad=int(regla.get("prioridad", 0)),
                        estado=estado_requiere,
                        condiciones=todas,
                        fuente=regla.get("fuente"),
                        detalle=self._detalle(condiciones_requiere, estado_requiere),
                    )
                    faltantes.update(
                        c.campo
                        for c in condiciones_requiere
                        if c.resultado is None
                        and c.actual is None
                        and c.campo not in self.campos_derivados
                    )
                    no_configuradas.update(
                        (c.parametro or c.campo)
                        for c in condiciones_requiere
                        if c.resultado is None
                        and c.origen == "parametro"
                        and c.esperado is None
                    )
                    continue

                if estado_requiere == "no_cumple" and "alternativa" in regla:
                    salida = regla["alternativa"]
                    estado = "alternativa"
                elif estado_requiere == "no_cumple":
                    evaluadas[regla["id"]] = EvaluacionRegla(
                        id=regla["id"],
                        nombre=regla["nombre"],
                        prioridad=int(regla.get("prioridad", 0)),
                        estado="no_cumple",
                        condiciones=todas,
                        fuente=regla.get("fuente"),
                    )
                    continue
                else:
                    salida = regla["entonces"]
                    estado = "aplicada"

                campo = salida["campo"]
                valor = salida.get("valor")
                if campo in conclusiones and conclusiones[campo] != valor:
                    conflictos.append(
                        {
                            "campo": campo,
                            "detalle": f"{conclusiones[campo]!r} frente a {valor!r}.",
                            "ganadora": next(
                                r.id for r in evaluadas.values() if r.conclusion and r.conclusion["campo"] == campo
                            ),
                            "perdedora": regla["id"],
                        }
                    )
                    evaluadas[regla["id"]] = EvaluacionRegla(
                        id=regla["id"],
                        nombre=regla["nombre"],
                        prioridad=int(regla.get("prioridad", 0)),
                        estado="conflicto",
                        condiciones=todas,
                        fuente=regla.get("fuente"),
                        detalle=f"conclusión descartada para {campo}",
                    )
                    continue

                conclusiones[campo] = valor
                actuales[campo] = valor
                cambios = True
                evaluadas[regla["id"]] = EvaluacionRegla(
                    id=regla["id"],
                    nombre=regla["nombre"],
                    prioridad=int(regla.get("prioridad", 0)),
                    estado=estado,
                    condiciones=todas,
                    conclusion={"campo": campo, "valor": valor},
                    mensaje=salida.get("mensaje", ""),
                    fuente=regla.get("fuente") or regla.get("entonces", {}).get("fuente"),
                )

            if not cambios:
                break

        return ResultadoEvaluacion(
            hechos=actuales,
            reglas=sorted(evaluadas.values(), key=lambda r: r.id),
            conclusiones=conclusiones,
            conflictos=conflictos,
            faltantes=faltantes,
            no_configuradas=no_configuradas,
            iteraciones=iteraciones,
        )

    @staticmethod
    def _detalle(condiciones: list[EvaluacionCondicion], estado: str) -> str:
        pendientes = [c for c in condiciones if c.resultado is None]
        if estado == "no_configurada":
            parametros = [c.parametro for c in pendientes if c.origen == "parametro" and c.parametro]
            return ", ".join(parametros) if parametros else "un parámetro"
        campos = [c.campo for c in pendientes if c.origen == "hecho"]
        return ", ".join(campos) if campos else "un dato"
