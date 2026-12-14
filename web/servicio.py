"""Capa de servicio de la web: adapta el núcleo ``src`` sin modificarlo.

Todo lo que necesita la interfaz web (chat, simulador de reglas, resumidor y
explorador del corpus/reglas) se construye aquí llamando a las funciones ya
existentes del proyecto:

- ``src.agente.responder_agente``
- ``src.generacion_respuestas.resumir_normativa``
- ``src.experto.construir_motor`` / ``cargar_perfiles`` / ``listar_reglas``

Si no hay ``OPENROUTER_API_KEY`` el sistema sigue funcionando: el sistema
experto y el catálogo de procedimientos son determinísticos y, para las
preguntas documentales, se devuelve un resumen extractivo local con citas
``[F#]`` en lugar de una redacción del LLM.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import unicodedata
from pathlib import Path
from typing import Any

# Permitir ejecutar ``python -m web.app`` y también importar ``web.servicio``
# desde cualquier directorio sin depender de PYTHONPATH.
RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.agente import RespuestaAgente, clasificar, detectar_dominio, responder_agente
from src.carga_documentos import cargar_documentos, resumen_corpus
from src.config import (
    CONFIGURACIONES,
    CONFIGURACION_DEFECTO,
    DIR_INDICES,
    DIR_RESULTADOS,
    FRASE_SIN_INFORMACION,
    OPENROUTER_API_KEY,
    RUTA_PARAMETROS,
)
from src.experto import (
    buscar_procedimiento,
    cargar_definicion,
    cargar_perfiles,
    construir_motor,
    parametros_pendientes,
    preparar_hechos,
)
from src.generacion_respuestas import ClienteOpenRouter, resumir_normativa
from src.recuperacion import Recuperador, construir_contexto

CONFIG = CONFIGURACIONES[CONFIGURACION_DEFECTO]

ETIQUETAS_CAMPO = {
    "asignatura.aprobada": "Asignatura aprobada",
    "asignatura.evaluaciones_cumple": "Cumple el mínimo de evaluaciones",
    "cancelacion.requiere_consejo": "Requiere autorización del Consejo de Facultad",
    "cancelacion.procede": "La cancelación procede",
    "practica.habilitada": "Habilitado por créditos para la práctica",
    "practica.puede_inscribir": "Puede inscribir la práctica",
    "grado.habilitado": "Habilitado para grado",
    "matricula.procede": "La matrícula inicial procede",
}

_ESTADOS_RELEVANTES = {"aplicada", "alternativa", "datos_faltantes", "no_configurada", "conflicto"}

# ---------------------------------------------------------------------------
# Singleton del motor y del recuperador (evita reconstruir en cada petición)
# ---------------------------------------------------------------------------
_motor = None
_recuperador = None
_lock_motor = threading.Lock()
_lock_recuperador = threading.Lock()


def motor_por_defecto():
    global _motor
    if _motor is None:
        with _lock_motor:
            if _motor is None:
                _motor = construir_motor()
    return _motor


def obtener_recuperador() -> Recuperador:
    """Crea (o reutiliza) el recuperador de producción R2.

    La primera vez construye el índice FAISS y lo guarda en ``resultados/indices``;
    después se carga desde la caché.
    """
    global _recuperador
    if _recuperador is None:
        with _lock_recuperador:
            if _recuperador is None:
                _recuperador = Recuperador(CONFIG)
    return _recuperador


def llm_disponible() -> bool:
    return bool(OPENROUTER_API_KEY or os.getenv("OPENROUTER_API_KEY", "").strip())


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def _leer_json(ruta: Path, defecto: Any = None) -> Any:
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except Exception:
        return defecto


def _ingesta() -> dict:
    datos = _leer_json(DIR_RESULTADOS / "ingesta.json")
    if isinstance(datos, dict) and datos.get("detalle"):
        return datos
    try:
        return resumen_corpus(cargar_documentos())
    except Exception:
        return {
            "archivos": 0,
            "formatos": [],
            "paginas_pdf": 0,
            "unidades": 0,
            "caracteres": 0,
            "detalle": [],
        }


def _indice_disponible() -> bool:
    try:
        return DIR_INDICES.exists() and any(DIR_INDICES.iterdir())
    except Exception:
        return False


def _resolver_perfil(perfil_id: str | None, hechos: dict | None) -> dict | None:
    """Devuelve los hechos del estudiante (formulario o perfil de ejemplo)."""
    if hechos is not None:
        if not isinstance(hechos, dict):
            raise ValueError("Los hechos deben ser un objeto JSON.")
        return hechos
    if perfil_id:
        perfiles = cargar_perfiles()
        if perfil_id not in perfiles:
            raise KeyError(f"Perfil no encontrado: {perfil_id}")
        return perfiles[perfil_id].get("hechos", {})
    return None


def _fuente_fragmento(fragmento: dict, citada: bool = True) -> dict:
    texto = fragmento.get("texto") or ""
    return {
        "tipo": "rag",
        "etiqueta": fragmento.get("etiqueta", ""),
        "archivo": fragmento.get("archivo", "—"),
        "localizador": fragmento.get("localizador", "—"),
        "score": fragmento.get("score"),
        "extracto": texto[:280].strip() + ("…" if len(texto) > 280 else ""),
        "citada": citada,
    }


def _fuentes_rag(corrida: dict | None) -> list[dict]:
    if not corrida:
        return []
    citadas = corrida.get("citas") or []
    if citadas:
        return [_fuente_fragmento(f, True) for f in citadas]
    fragmentos = (corrida.get("contexto") or {}).get("fragmentos") or []
    return [_fuente_fragmento(f, False) for f in fragmentos]


def _fuentes_expertas(reglas: list[dict]) -> list[dict]:
    vistas: set[tuple] = set()
    fuentes: list[dict] = []
    for regla in reglas:
        if regla.get("estado") not in {"aplicada", "alternativa"}:
            continue
        fuente = regla.get("fuente") or {}
        clave = (fuente.get("archivo"), fuente.get("localizador"))
        if clave in vistas:
            continue
        vistas.add(clave)
        fuentes.append(
            {
                "tipo": "regla",
                "etiqueta": f"R{len(fuentes) + 1}",
                "archivo": fuente.get("archivo", "—"),
                "localizador": fuente.get("localizador", "—"),
                "cita": fuente.get("cita", ""),
                "regla_id": regla.get("id"),
            }
        )
    return fuentes


def _fuentes_procedimiento(procedimiento: dict | None) -> list[dict]:
    if not procedimiento:
        return []
    fuentes: list[dict] = []
    for numero, paso in enumerate(procedimiento.get("pasos", []), start=1):
        referencia = paso.get("fuente", "") or ""
        archivo, _, localizador = referencia.partition(", ")
        fuentes.append(
            {
                "tipo": "procedimiento",
                "etiqueta": f"Paso {numero}",
                "archivo": archivo or "—",
                "localizador": localizador or ("—" if not archivo else ""),
                "cita": paso.get("detalle", ""),
            }
        )
    return fuentes


def _resumen_corrida(corrida: dict | None) -> dict | None:
    if not corrida:
        return None
    contexto = corrida.get("contexto") or {}
    return {
        "configuracion": corrida.get("configuracion"),
        "modelo_llm": corrida.get("modelo_llm"),
        "abstencion_detectada": corrida.get("abstencion_detectada"),
        "citas_numeros": corrida.get("citas_numeros", []),
        "citas_invalidas": corrida.get("citas_invalidas", []),
        "fragmentos_recuperados": len(corrida.get("fragmentos_recuperados") or []),
        "fragmentos_en_contexto": len(contexto.get("fragmentos") or []),
        "tokens_contexto": contexto.get("tokens"),
        "truncado": contexto.get("truncado"),
        "tiempo_recuperacion_s": corrida.get("tiempo_recuperacion_s"),
        "tiempo_generacion_s": corrida.get("tiempo_generacion_s"),
        "tiempo_total_s": corrida.get("tiempo_total_s"),
        "error": corrida.get("error"),
    }


def _ruta(modo: str, llm_usado: bool, ruta: str | None = None) -> str:
    if ruta:
        return ruta
    if modo == "experto":
        return "Sistema Experto"
    if modo == "experto_sin_datos":
        return "Sistema Experto"
    if modo == "procedimiento":
        return "Procedimiento"
    return "RAG" if llm_usado else "RAG · extractivo local"


def _paquete(
    resp,
    fuentes: list[dict],
    llm_usado: bool,
    aviso: str | None = None,
    respuesta: str | None = None,
    corrida_rag: dict | None = None,
    ruta: str | None = None,
) -> dict:
    return {
        "modo": resp.modo,
        "ruta": _ruta(resp.modo, llm_usado, ruta),
        "dominio": resp.dominio,
        "respuesta": resp.respuesta if respuesta is None else respuesta,
        "fuente": resp.fuente,
        "fuentes": fuentes,
        "reglas": resp.reglas or [],
        "faltantes": resp.faltantes or [],
        "parametros_pendientes": resp.parametros_pendientes or [],
        "corrida_rag": _resumen_corrida(corrida_rag if corrida_rag is not None else resp.corrida_rag),
        "llm_usado": bool(llm_usado),
        "aviso": aviso,
    }


def _primera_oracion(texto: str, minimo: int = 40) -> str:
    import re

    for oracion in re.split(r"(?<=[.!?])\s+", (texto or "").strip()):
        oracion = " ".join(oracion.split())
        if len(oracion) >= minimo:
            return oracion
    limpio = " ".join((texto or "").split())
    return limpio[:240] + ("…" if len(limpio) > 240 else "")


def _respuesta_extractiva(pregunta: str, k: int = 5) -> tuple[str, list[dict]]:
    """Respuesta sin LLM: oraciones de los fragmentos recuperados, con citas [F#]."""
    recuperador = obtener_recuperador()
    resultados = recuperador.buscar(pregunta, k=k)
    contexto = construir_contexto(resultados, CONFIG.max_tokens_contexto)
    fragmentos = contexto.get("fragmentos") or []
    fuentes = [_fuente_fragmento(f, True) for f in fragmentos]
    if not fragmentos:
        return FRASE_SIN_INFORMACION, []

    lineas: list[str] = []
    for fragmento in fragmentos:
        oracion = _primera_oracion(fragmento.get("texto", ""))
        if oracion:
            lineas.append(f"- [{fragmento['etiqueta']}] {oracion}")
    if not lineas:
        return FRASE_SIN_INFORMACION, fuentes

    texto = (
        "**Modo extractivo local (sin clave de OpenRouter).** No se redacta con un LLM; "
        "se muestran las oraciones más relevantes de los fragmentos recuperados, con su cita:\n\n"
        + "\n".join(lineas)
    )
    return texto, fuentes


# ---------------------------------------------------------------------------
# Datos para la interfaz
# ---------------------------------------------------------------------------
def estado() -> dict:
    ingesta = _ingesta()
    motor = motor_por_defecto()
    try:
        definicion = cargar_definicion()
        total_reglas = len(definicion.get("reglas", []))
        total_procedimientos = len(definicion.get("procedimientos", []))
    except Exception:
        total_reglas = 0
        total_procedimientos = 0
    try:
        total_perfiles = len(cargar_perfiles())
    except Exception:
        total_perfiles = 0
    return {
        "app": "Agente ASI · Web",
        "llm_disponible": llm_disponible(),
        "modelo_llm": CONFIG.modelo_llm,
        "modelo_embeddings": CONFIG.modelo_embeddings,
        "configuracion": CONFIG.id,
        "configuracion_nombre": CONFIG.nombre,
        "corpus": {
            "archivos": ingesta.get("archivos", 0),
            "formatos": ingesta.get("formatos", []),
            "paginas_pdf": ingesta.get("paginas_pdf", 0),
            "unidades": ingesta.get("unidades", 0),
            "caracteres": ingesta.get("caracteres", 0),
        },
        "reglas": total_reglas,
        "procedimientos": total_procedimientos,
        "perfiles": total_perfiles,
        "parametros_pendientes": parametros_pendientes(motor.parametros),
        "indice_disponible": _indice_disponible(),
    }


def listar_perfiles_web() -> list[dict]:
    perfiles = cargar_perfiles()
    return [
        {
            "id": nombre,
            "descripcion": datos.get("descripcion", ""),
            "hechos": datos.get("hechos", {}),
        }
        for nombre, datos in perfiles.items()
    ]


def explorar_reglas() -> dict:
    definicion = cargar_definicion()
    parametros = _leer_json(RUTA_PARAMETROS, {}) or {}
    parametros_limpios = {k: v for k, v in parametros.items() if not k.startswith("_")}
    motor = motor_por_defecto()
    return {
        "reglas": definicion.get("reglas", []),
        "procedimientos": definicion.get("procedimientos", []),
        "parametros": parametros_limpios,
        "parametros_pendientes": parametros_pendientes(motor.parametros),
    }


def explorar_corpus() -> dict:
    ingesta = _ingesta()
    return {
        "resumen": {
            "archivos": ingesta.get("archivos", 0),
            "formatos": ingesta.get("formatos", []),
            "paginas_pdf": ingesta.get("paginas_pdf", 0),
            "unidades": ingesta.get("unidades", 0),
            "caracteres": ingesta.get("caracteres", 0),
        },
        "documentos": ingesta.get("detalle", []),
        "configuraciones": [
            {
                "id": cfg.id,
                "nombre": cfg.nombre,
                "descripcion": cfg.descripcion,
                "tipo_recuperacion": cfg.tipo_recuperacion,
                "chunk_tokens": cfg.chunk_tokens,
                "chunk_overlap": cfg.chunk_overlap,
                "k": cfg.k,
                "modelo_embeddings": cfg.modelo_embeddings,
                "es_produccion": cfg.id == CONFIG.id,
            }
            for cfg in CONFIGURACIONES.values()
        ],
    }


# ---------------------------------------------------------------------------
# Acciones
# ---------------------------------------------------------------------------
_PALABRAS_PROCEDIMIENTO_SIN_ACENTO = (
    "como ",
    "pasos",
    "tramite",
    "procedimiento",
    "documentos",
    "donde",
    "ventanilla",
)


def _sin_acentos(texto: str) -> str:
    normalizado = unicodedata.normalize("NFD", (texto or "").lower())
    return "".join(c for c in normalizado if unicodedata.category(c) != "Mn")


def _clasificar_web(pregunta: str, tiene_perfil: bool) -> str:
    """Refina la intención para preguntas de trámite escritas sin tildes.

    ``src.agente.clasificar`` reconoce «cómo» con tilde; aquí se acepta también
    «como hago…», «pasos…», «trámite…» cuando existe un procedimiento para el
    dominio detectado. Las decisiones con reglas mantienen su prioridad.
    """
    modo = clasificar(pregunta, tiene_perfil=tiene_perfil)
    if modo == "documental":
        normalizada = _sin_acentos(pregunta)
        if any(p in normalizada for p in _PALABRAS_PROCEDIMIENTO_SIN_ACENTO):
            if buscar_procedimiento(detectar_dominio(pregunta)) is not None:
                return "procedimiento"
    return modo


def _respuesta_experta_desde_agente(pregunta: str, perfil: dict, motor) -> dict:
    return responder_agente(
        pregunta,
        perfil=perfil,
        motor=motor,
        incluir_rag=False,
    )


def _texto_procedimiento_web(procedimiento: dict) -> str:
    """Mismo formato que ``src.agente._texto_procedimiento`` para el catálogo."""
    lineas = [f"**{procedimiento['nombre']}**", ""]
    for numero, paso in enumerate(procedimiento.get("pasos", []), start=1):
        lineas.append(f"{numero}. {paso.get('accion', '')}. {paso.get('detalle', '')}".strip())
        if paso.get("fuente"):
            lineas.append(f"   Fuente: {paso['fuente']}")
    if procedimiento.get("nota"):
        lineas.append("")
        lineas.append(f"Nota: {procedimiento['nota']}")
    return "\n".join(lineas)


def _respuesta_procedimiento_web(pregunta: str, procedimiento: dict) -> RespuestaAgente:
    """Procedimiento cuando la pregunta no usa las palabras clave de ``src``."""
    return RespuestaAgente(
        modo="procedimiento",
        respuesta=_texto_procedimiento_web(procedimiento),
        fuente="procedimientos",
        dominio=detectar_dominio(pregunta),
        reglas=[],
        faltantes=[],
        parametros_pendientes=[],
    )


def chat(pregunta: str, perfil_id: str | None = None, hechos: dict | None = None) -> dict:
    pregunta = (pregunta or "").strip()
    if not pregunta:
        raise ValueError("La pregunta está vacía.")

    motor = motor_por_defecto()
    perfil = _resolver_perfil(perfil_id, hechos)
    modo_previsto = _clasificar_web(pregunta, tiene_perfil=perfil is not None)
    llm = llm_disponible()

    # 1) Procedimiento: catálogo declarativo, sin LLM ni RAG.
    if modo_previsto == "procedimiento":
        procedimiento = buscar_procedimiento(
            detectar_dominio(pregunta)
        ) or buscar_procedimiento("matricula" if "matric" in pregunta.lower() else "")
        if procedimiento is not None:
            if clasificar(pregunta, tiene_perfil=perfil is not None) == "procedimiento":
                resp = responder_agente(
                    pregunta,
                    config=CONFIG,
                    cliente=None,
                    recuperador=None,
                    perfil=perfil,
                    motor=motor,
                    incluir_rag=False,
                )
            else:
                resp = _respuesta_procedimiento_web(pregunta, procedimiento)
            return _paquete(resp, _fuentes_procedimiento(procedimiento), llm_usado=False)
        # No hay procedimiento para ese dominio: se trata como consulta documental.
        modo_previsto = "documental"

    # 2) Decisión con perfil: responde el motor de reglas (nunca el LLM).
    if modo_previsto == "experto" and perfil is not None:
        resp = _respuesta_experta_desde_agente(pregunta, perfil, motor)
        return _paquete(resp, _fuentes_expertas(resp.reglas), llm_usado=False)

    aviso: str | None = None
    cliente = None
    recuperador = None

    # 3) Pregunta documental o decisión sin perfil: intentar RAG con LLM si hay clave.
    if llm:
        try:
            cliente = ClienteOpenRouter()
            recuperador = obtener_recuperador()
        except Exception as error:  # noqa: BLE001 - se informa al usuario
            cliente = None
            recuperador = None
            aviso = f"No se pudo preparar el cliente/índice: {type(error).__name__}: {error}"

    if cliente is not None and recuperador is not None:
        resp = responder_agente(
            pregunta,
            config=CONFIG,
            cliente=cliente,
            recuperador=recuperador,
            perfil=perfil,
            motor=motor,
            incluir_rag=True,
        )
        corrida = resp.corrida_rag or {}
        fallo = bool(corrida.get("error")) or not (corrida.get("respuesta") or "").strip()
        if not fallo:
            return _paquete(resp, _fuentes_rag(corrida), llm_usado=True)
        aviso = "El LLM no respondió; se usa el modo extractivo local."

    # 4) Respaldo determinístico/extractivo (sin clave o si el LLM falló).
    if modo_previsto == "experto":  # decisión sin perfil: pedir datos + extracto
        base = responder_agente(
            pregunta,
            perfil=None,
            motor=motor,
            incluir_rag=False,
        )
        texto = base.respuesta
        fuentes: list[dict] = []
        ruta = "Sistema Experto"
        try:
            extracto, fuentes = _respuesta_extractiva(pregunta)
            texto = f"{texto}\n\n---\n\n{extracto}"
            ruta = "Sistema Experto + RAG · extractivo"
        except Exception as error:  # noqa: BLE001
            aviso = aviso or f"Índice RAG no disponible: {type(error).__name__}: {error}"
        return _paquete(
            base,
            fuentes,
            llm_usado=False,
            aviso=aviso or "Sin clave de OpenRouter: se combinó el sistema experto con el extracto documental local.",
            respuesta=texto,
            ruta=ruta,
        )

    # Documental sin LLM
    try:
        extracto, fuentes = _respuesta_extractiva(pregunta)
        return {
            "modo": "documental",
            "ruta": "RAG · extractivo local",
            "dominio": "general",
            "respuesta": extracto,
            "fuente": "rag",
            "fuentes": fuentes,
            "reglas": [],
            "faltantes": [],
            "parametros_pendientes": [],
            "corrida_rag": None,
            "llm_usado": False,
            "aviso": aviso or "Sin clave de OpenRouter: respuesta extractiva local con citas [F#].",
        }
    except Exception as error:  # noqa: BLE001
        return {
            "modo": "documental",
            "ruta": "RAG",
            "dominio": "general",
            "respuesta": FRASE_SIN_INFORMACION,
            "fuente": "ninguna",
            "fuentes": [],
            "reglas": [],
            "faltantes": [],
            "parametros_pendientes": [],
            "corrida_rag": None,
            "llm_usado": False,
            "aviso": f"No hay clave de OpenRouter y el índice RAG no está disponible: {type(error).__name__}: {error}",
        }


def evaluar_experto(perfil_id: str | None = None, hechos: dict | None = None) -> dict:
    perfil = _resolver_perfil(perfil_id, hechos)
    if perfil is None:
        raise ValueError("Indique un perfil de ejemplo o los hechos del estudiante.")

    motor = motor_por_defecto()
    resultado = motor.evaluar(preparar_hechos(perfil))
    tipo = str((perfil.get("solicitud") or {}).get("tipo", "")).strip().lower()
    pregunta_por_tipo = {
        "practica": "¿Puedo inscribir la práctica?",
        "cancelacion": "¿Procede la cancelación de la asignatura?",
        "grado": "¿Puedo solicitar el grado?",
        "matricula_inicial": "¿Procede la matrícula inicial?",
    }
    pregunta = pregunta_por_tipo.get(tipo, "¿La asignatura se aprueba?")
    resp = responder_agente(
        pregunta,
        perfil=perfil,
        motor=motor,
        incluir_rag=False,
    )
    return {
        "resultado": resultado.como_dict(),
        "explicacion": resultado.explicacion,
        "respuesta": resp.respuesta,
        "fuentes": _fuentes_expertas(resp.reglas),
        "etiquetas": ETIQUETAS_CAMPO,
        "faltantes": sorted(resultado.faltantes),
        "no_configuradas": sorted(resultado.no_configuradas),
        "conflictos": resultado.conflictos,
        "parametros_pendientes": parametros_pendientes(motor.parametros),
    }


def resumen(tema: str) -> dict:
    tema = (tema or "").strip()
    if not tema:
        raise ValueError("Indique un tema para resumir.")

    recuperador = obtener_recuperador()
    cliente = None
    aviso: str | None = None

    if llm_disponible():
        try:
            cliente = ClienteOpenRouter()
        except Exception as error:  # noqa: BLE001
            aviso = f"LLM no disponible: {type(error).__name__}: {error}"

    result = resumir_normativa(tema, CONFIG, cliente=cliente, recuperador=recuperador)
    if result.get("modo") == "llm" and (
        not result.get("resumen") or result["resumen"].startswith("No se pudo")
    ):
        result = resumir_normativa(tema, CONFIG, cliente=None, recuperador=recuperador)
        aviso = "El LLM no respondió; se usó el resumen extractivo local."

    return {
        "consulta": result.get("consulta", tema),
        "modo": result.get("modo", "extractivo"),
        "resumen": result.get("resumen", ""),
        "fragmentos": [_fuente_fragmento(f, True) for f in result.get("fragmentos", [])],
        "tokens_contexto": result.get("tokens_contexto", 0),
        "truncado": result.get("truncado", False),
        "tiempo_generacion_s": result.get("tiempo_generacion_s", 0.0),
        "llm_usado": result.get("modo") == "llm",
        "aviso": aviso,
    }
