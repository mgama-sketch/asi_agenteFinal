"""Agente conversacional: enruta entre sistema experto y RAG.

Tres modos:
- ``experto``: hay un perfil con hechos y la pregunta es una decisión
  (¿puedo?, ¿me corresponde?, ¿procede?). Responde el motor de reglas; el LLM
  no decide.
- ``procedimiento``: la pregunta pide pasos o documentos. Responde el catálogo
  de procedimientos, con la fuente de cada paso.
- ``documental``: pregunta abierta sobre la normativa. Responde el pipeline RAG.

Si la pregunta es una decisión pero no hay perfil, el agente no inventa datos:
dice qué hechos faltan y, además, ofrece la respuesta documental.
"""

from __future__ import annotations

from dataclasses import dataclass

from .config import ConfiguracionRAG
from .experto import MotorExperto, ResultadoEvaluacion, buscar_procedimiento, preparar_hechos
from .experto.reglas import parametros_pendientes
from .generacion_respuestas import ClienteOpenRouter, responder
from .recuperacion import Recuperador

PALABRAS_DECISION = (
    "puedo",
    "podría",
    "podria",
    "me corresponde",
    "cumplo",
    "cumple",
    "procede",
    "aplica",
    "tengo derecho",
    "estoy obligado",
    "habilitado",
    "requisitos para",
    "qué necesito",
    "que necesito",
)
PALABRAS_PROCEDIMIENTO = (
    "cómo",
    "como se",
    "trámite",
    "tramite",
    "pasos",
    "procedimiento",
    "documentos",
    "formatos",
    "dónde",
    "donde",
    "ventanilla",
)

DOMINIOS = {
    "practica": ("practica", "práctica", "practicas", "prácticas"),
    "cancelacion": ("cancelar", "cancelación", "cancelacion", "retiro"),
    "grado": ("grado", "graduación", "graduacion", "título", "titulo"),
    "matricula": ("matrícula", "matricula", "admitido", "primer ingreso", "inscripción"),
    "nota": ("nota", "calificación", "calificacion", "aprobar", "reprobar"),
}

DATOS_REQUERIDOS = {
    "practica": [
        "creditos.aprobados",
        "creditos.totales",
        "estudiante.matriculado",
        "solicitud.tipo='practica'",
    ],
    "cancelacion": [
        "periodo.pct_transcurrido",
        "solicitud.aprobacion_consejo",
        "creditos.resultantes",
        "solicitud.tipo='cancelacion'",
    ],
    "grado": [
        "creditos.aprobados",
        "creditos.totales",
        "requisitos.adicionales",
        "solicitud.tipo='grado'",
    ],
    "matricula": [
        "documentos.identidad",
        "documentos.registro_civil",
        "pago.realizado",
        "solicitud.tipo='matricula_inicial'",
    ],
    "nota": ["asignatura.nota", "asignatura.evaluaciones_ordinarias"],
}

ETIQUETAS = {
    "asignatura.aprobada": "Asignatura aprobada",
    "asignatura.evaluaciones_cumple": "Cumple el mínimo de evaluaciones",
    "cancelacion.requiere_consejo": "Requiere autorización del Consejo de Facultad",
    "cancelacion.procede": "La cancelación procede",
    "practica.habilitada": "Habilitado por créditos para la práctica",
    "practica.puede_inscribir": "Puede inscribir la práctica",
    "grado.habilitado": "Habilitado para grado",
    "matricula.procede": "La matrícula inicial procede",
}


@dataclass
class RespuestaAgente:
    modo: str
    respuesta: str
    fuente: str
    dominio: str
    reglas: list[dict]
    faltantes: list[str]
    parametros_pendientes: list[str]
    corrida_rag: dict | None = None

    def como_dict(self) -> dict:
        return {
            "modo": self.modo,
            "respuesta": self.respuesta,
            "fuente": self.fuente,
            "dominio": self.dominio,
            "reglas": self.reglas,
            "faltantes": self.faltantes,
            "parametros_pendientes": self.parametros_pendientes,
            "corrida_rag": self.corrida_rag,
        }


def detectar_dominio(pregunta: str) -> str:
    texto = pregunta.lower()
    for dominio, palabras in DOMINIOS.items():
        if any(palabra in texto for palabra in palabras):
            return dominio
    return "general"


def clasificar(pregunta: str, tiene_perfil: bool = False) -> str:
    texto = pregunta.lower()
    if any(palabra in texto for palabra in PALABRAS_DECISION):
        return "experto"
    if any(palabra in texto for palabra in PALABRAS_PROCEDIMIENTO):
        return "procedimiento"
    return "documental"


def _fuentes(resultado: ResultadoEvaluacion) -> tuple[list[str], list[dict]]:
    vistos: set[tuple] = set()
    lineas: list[str] = []
    datos: list[dict] = []
    for regla in resultado.reglas:
        if regla.estado not in {"aplicada", "alternativa"}:
            continue
        fuente = regla.fuente or {}
        clave = (fuente.get("archivo"), fuente.get("localizador"))
        if clave in vistos:
            continue
        vistos.add(clave)
        etiqueta = f"R{len(lineas) + 1}"
        lineas.append(f"[{etiqueta}] {fuente.get('archivo', '—')}, {fuente.get('localizador', '—')}")
        datos.append({"etiqueta": etiqueta, **fuente})
    return lineas, datos


def _texto_experto(
    resultado: ResultadoEvaluacion,
    etiquetas: dict | None = None,
) -> str:
    etiquetas = etiquetas or ETIQUETAS
    aplicadas = [r for r in resultado.reglas if r.estado in {"aplicada", "alternativa"}]

    if not aplicadas and not resultado.no_configuradas and not resultado.faltantes:
        return "No hay una regla que decida esta consulta con los datos suministrados."

    lineas: list[str] = ["**Decisión basada en reglas institucionales**", ""]

    for regla in aplicadas:
        valor = regla.conclusion["valor"] if regla.conclusion else None
        etiqueta = etiquetas.get(regla.conclusion["campo"], regla.conclusion["campo"]) if regla.conclusion else ""
        marca = "Sí" if valor is True else "No" if valor is False else str(valor)
        lineas.append(f"- {etiqueta}: **{marca}**. {regla.mensaje}")

    if resultado.no_configuradas:
        lineas.append("")
        lineas.append(
            "**No evaluable todavía:** falta configurar el umbral "
            + ", ".join(sorted(resultado.no_configuradas))
            + ". El sistema no supone el valor."
        )
    if resultado.faltantes:
        lineas.append("")
        lineas.append(
            "**Datos faltantes:** " + ", ".join(sorted(resultado.faltantes)) + "."
        )

    fuentes, _ = _fuentes(resultado)
    if fuentes:
        lineas.append("")
        lineas.append("**Base normativa**")
        lineas.extend(fuentes)

    return "\n".join(lineas)


def _texto_procedimiento(procedimiento: dict) -> str:
    lineas = [f"**{procedimiento['nombre']}**", ""]
    for numero, paso in enumerate(procedimiento["pasos"], start=1):
        lineas.append(f"{numero}. {paso['accion']}. {paso.get('detalle', '')}".strip())
        if paso.get("fuente"):
            lineas.append(f"   Fuente: {paso['fuente']}")
    if procedimiento.get("nota"):
        lineas.append("")
        lineas.append(f"Nota: {procedimiento['nota']}")
    return "\n".join(lineas)


def responder_agente(
    pregunta: str,
    config: ConfiguracionRAG | None = None,
    cliente: ClienteOpenRouter | None = None,
    recuperador: Recuperador | None = None,
    perfil: dict | None = None,
    motor: MotorExperto | None = None,
    incluir_rag: bool = True,
) -> RespuestaAgente:
    """Responde combinando reglas, procedimientos y RAG según la intención."""
    dominio = detectar_dominio(pregunta)
    modo = clasificar(pregunta, tiene_perfil=perfil is not None)

    if modo == "experto" and perfil is not None and motor is not None:
        hechos = preparar_hechos(perfil)
        resultado = motor.evaluar(hechos)
        pendientes = parametros_pendientes(motor.parametros)
        return RespuestaAgente(
            modo="experto",
            respuesta=_texto_experto(resultado),
            fuente="reglas",
            dominio=dominio,
            reglas=[r.como_dict() for r in resultado.reglas],
            faltantes=sorted(resultado.faltantes),
            parametros_pendientes=pendientes,
        )

    if modo == "experto" and perfil is None:
        requeridos = DATOS_REQUERIDOS.get(dominio, [])
        lineas = [
            "**Necesito datos para decidir con reglas**",
            "",
            "Esta pregunta es una decisión (¿puedo?, ¿procede?) y el sistema experto "
            "no supone hechos. Para evaluarla necesito:",
            "",
        ]
        lineas.extend(f"- {dato}" for dato in requeridos)
        lineas.append("")
        lineas.append(
            "Puede suministrarlos con `--perfil archivo.json` o ver la respuesta "
            "documental a continuación."
        )
        texto = "\n".join(lineas)

        corrida = None
        if incluir_rag and config is not None and cliente is not None:
            corrida = responder(pregunta, config, cliente, recuperador)
            texto += "\n\n---\n\n" + (corrida.get("respuesta_con_fuentes") or corrida.get("respuesta", ""))

        return RespuestaAgente(
            modo="experto_sin_datos",
            respuesta=texto,
            fuente="mixta" if corrida else "ninguna",
            dominio=dominio,
            reglas=[],
            faltantes=requeridos,
            parametros_pendientes=[],
            corrida_rag=corrida,
        )

    if modo == "procedimiento":
        procedimiento = buscar_procedimiento(dominio) or buscar_procedimiento(
            "matricula" if "matric" in pregunta.lower() else ""
        )
        if procedimiento:
            return RespuestaAgente(
                modo="procedimiento",
                respuesta=_texto_procedimiento(procedimiento),
                fuente="procedimientos",
                dominio=dominio,
                reglas=[],
                faltantes=[],
                parametros_pendientes=[],
            )

    if config is None or cliente is None:
        raise ValueError("Se requiere configuración y cliente para responder con RAG.")

    corrida = responder(pregunta, config, cliente, recuperador)
    return RespuestaAgente(
        modo="documental",
        respuesta=corrida.get("respuesta_con_fuentes") or corrida.get("respuesta", ""),
        fuente="rag",
        dominio=dominio,
        reglas=[],
        faltantes=[],
        parametros_pendientes=[],
        corrida_rag=corrida,
    )
