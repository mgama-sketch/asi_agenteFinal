"""
Punto de entrada del agente ASI (RAG + sistema experto + IA generativa).

Ejemplos:
    python -m src.main ingesta
    python -m src.main indexar
    python -m src.main consultar --pregunta "¿Puedo inscribir la práctica?" --perfil practica_ok
    python -m src.main consultar --pregunta "¿Cuándo inician las clases de 2026-2?"
    python -m src.main experto --perfil practica_ok
    python -m src.main experto --perfil cancelacion_post50 --parametros data/parametros_ejemplo.json
    python -m src.main reglas
    python -m src.main resumir --consulta "cancelación de asignaturas" --sin-llm
    python -m src.main demo
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .agente import clasificar, responder_agente
from .carga_documentos import cargar_documentos, resumen_corpus
from .config import (
    CONFIGURACIONES,
    CONFIGURACION_DEFECTO,
    DIR_DATOS,
    DIR_RESULTADOS,
    RUTA_PARAMETROS,
    RUTA_PERFILES,
    validar_configuracion,
)
from .experto import (
    cargar_perfiles,
    construir_motor,
    listar_reglas,
    parametros_pendientes,
    preparar_hechos,
)
from .generacion_respuestas import ClienteOpenRouter, resumir_normativa
from .recuperacion import Recuperador, formatear_fuentes


def _configs(texto: str | None) -> list[str]:
    ids = [c.strip().upper() for c in (texto or "").split(",") if c.strip()]
    if not ids:
        return [CONFIGURACION_DEFECTO]
    desconocidas = [c for c in ids if c not in CONFIGURACIONES]
    if desconocidas:
        raise SystemExit(f"Configuraciones desconocidas: {desconocidas}")
    return ids


def _perfil(valor: str | None) -> tuple[str, dict] | None:
    """Acepta el nombre de un perfil de ejemplo o la ruta a un JSON."""
    if not valor:
        return None
    ruta = Path(valor)
    if ruta.exists():
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        hechos = datos.get("hechos", datos)
        return ruta.stem, hechos
    perfiles = cargar_perfiles(RUTA_PERFILES)
    if valor in perfiles:
        return valor, perfiles[valor]["hechos"]
    raise SystemExit(
        f"Perfil no encontrado: {valor}. Disponibles: {', '.join(sorted(perfiles))} "
        "o una ruta a un JSON con la clave 'hechos'."
    )


def comando_ingesta(_args) -> None:
    documentos = cargar_documentos()
    resumen = resumen_corpus(documentos)
    ruta = DIR_RESULTADOS / "ingesta.json"
    ruta.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    if resumen["archivos"] < 3 or len(resumen["formatos"]) < 2:
        raise SystemExit("El corpus no cumple el mínimo de 3 archivos y 2 formatos.")
    print(f"\nResumen guardado en {ruta}")


def comando_indexar(args) -> None:
    for config_id in _configs(args.configs):
        config = CONFIGURACIONES[config_id]
        recuperador = Recuperador(config, forzar_indice=args.forzar)
        meta = recuperador.indice.meta
        print(
            f"[{config_id}] {meta['fragmentos']} fragmentos · "
            f"{meta['dimension']} dimensiones · {meta['modelo_embeddings']}"
        )


def comando_consultar(args) -> None:
    config = CONFIGURACIONES[args.config.upper()]
    datos_perfil = _perfil(args.perfil)
    motor = construir_motor(parametros=Path(args.parametros)) if args.parametros else construir_motor()
    perfil = datos_perfil[1] if datos_perfil else None

    modo = clasificar(args.pregunta, tiene_perfil=perfil is not None)

    cliente = None
    recuperador = None
    if modo != "experto" or perfil is None:
        validar_configuracion()
        cliente = ClienteOpenRouter()
        recuperador = Recuperador(config)

    respuesta = responder_agente(
        pregunta=args.pregunta,
        config=config,
        cliente=cliente,
        recuperador=recuperador,
        perfil=perfil,
        motor=motor,
        incluir_rag=not args.sin_rag,
    )

    print(f"\nModo: {respuesta.modo} · dominio: {respuesta.dominio}")
    if datos_perfil:
        print(f"Perfil: {datos_perfil[0]}")
    print("\n" + respuesta.respuesta)
    if respuesta.faltantes and respuesta.modo != "experto":
        print("\nDatos que faltan: " + ", ".join(respuesta.faltantes))
    if respuesta.corrida_rag and respuesta.corrida_rag.get("tiempo_total_s"):
        print(f"\nTiempo total RAG: {respuesta.corrida_rag['tiempo_total_s']} s")


def comando_experto(args) -> None:
    datos_perfil = _perfil(args.perfil)
    if datos_perfil is None:
        raise SystemExit("Indique un perfil con --perfil (nombre o ruta JSON).")

    motor = construir_motor(parametros=Path(args.parametros)) if args.parametros else construir_motor()
    hechos = preparar_hechos(datos_perfil[1])
    resultado = motor.evaluar(hechos)

    print(f"\nPerfil: {datos_perfil[0]}")
    print(f"Hechos: {json.dumps(hechos, ensure_ascii=False)}")
    print("\nDecisiones:")
    for regla in resultado.reglas:
        if regla.estado in {"aplicada", "alternativa"} and regla.conclusion:
            valor = regla.conclusion["valor"]
            print(f"  [{regla.id}] {regla.conclusion['campo']} = {valor} — {regla.mensaje}")
        elif regla.estado == "no_configurada":
            print(f"  [{regla.id}] NO EVALUABLE — falta {regla.detalle}")
        elif regla.estado == "datos_faltantes":
            print(f"  [{regla.id}] DATOS FALTANTES — {regla.detalle}")

    pendientes = parametros_pendientes(motor.parametros)
    if pendientes:
        print("\nParámetros sin configurar: " + ", ".join(pendientes))

    print("\nExplicación:")
    print(resultado.explicacion)


def comando_reglas(args) -> None:
    reglas = listar_reglas()
    print(f"Reglas cargadas: {len(reglas)}\n")
    for regla in reglas:
        fuente = regla["fuente"] or {}
        print(f"[{regla['id']}] {regla['nombre']} (prioridad {regla['prioridad']})")
        if regla["descripcion"]:
            print(f"    {regla['descripcion']}")
        if fuente:
            print(f"    Fuente: {fuente.get('archivo')}, {fuente.get('localizador')}")
    motor = construir_motor(parametros=Path(args.parametros)) if args.parametros else construir_motor()
    pendientes = parametros_pendientes(motor.parametros)
    print("\nParámetros sin configurar: " + (", ".join(pendientes) or "ninguno"))


def comando_resumir(args) -> None:
    config = CONFIGURACIONES[args.config.upper()]
    recuperador = Recuperador(config)
    cliente = None
    if not args.sin_llm:
        validar_configuracion()
        cliente = ClienteOpenRouter()
    resultado = resumir_normativa(
        args.consulta, config, cliente=cliente, recuperador=recuperador, k=args.k
    )
    print(f"\nModo: {resultado['modo']} · fragmentos: {len(resultado['fragmentos'])}\n")
    print(resultado["resumen"])
    print("\nFragmentos usados:")
    print(formatear_fuentes(resultado["fragmentos"]))


def comando_demo(_args) -> None:
    """Demostración sin API: evalúa los perfiles con dos juegos de parámetros."""
    perfiles = cargar_perfiles(RUTA_PERFILES)
    juegos = {
        "parametros.json (umbrales documentados)": RUTA_PARAMETROS,
        "parametros_ejemplo.json (escenario más exigente)": DIR_DATOS / "parametros_ejemplo.json",
    }
    for titulo, ruta_parametros in juegos.items():
        motor = construir_motor(parametros=ruta_parametros)
        pendientes = parametros_pendientes(motor.parametros)
        print(f"\n=== {titulo} ===")
        if pendientes:
            print("Sin configurar: " + ", ".join(pendientes))
        for nombre, datos in perfiles.items():
            resultado = motor.evaluar(preparar_hechos(datos["hechos"]))
            decisiones = [
                f"{r.conclusion['campo']}={r.conclusion['valor']}"
                for r in resultado.reglas
                if r.estado in {"aplicada", "alternativa"} and r.conclusion
            ]
            no_evaluables = [r.id for r in resultado.reglas if r.estado == "no_configurada"]
            sin_datos = [r.id for r in resultado.reglas if r.estado == "datos_faltantes"]
            linea = f"  {nombre:32} -> {', '.join(decisiones) if decisiones else 'sin decisión'}"
            if no_evaluables:
                linea += f" · no evaluable: {', '.join(no_evaluables)}"
            if sin_datos and not decisiones:
                linea += f" · faltan datos: {', '.join(sin_datos)}"
            print(linea)


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Agente ASI · RAG + sistema experto")
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("ingesta", help="Carga el corpus y muestra el resumen")
    p.set_defaults(func=comando_ingesta)

    p = sub.add_parser("indexar", help="Construye los índices vectoriales")
    p.add_argument("--configs", default=None)
    p.add_argument("--forzar", action="store_true")
    p.set_defaults(func=comando_indexar)

    p = sub.add_parser("consultar", help="Pregunta al agente (reglas o RAG)")
    p.add_argument("--pregunta", required=True)
    p.add_argument("--config", default=CONFIGURACION_DEFECTO)
    p.add_argument("--perfil", default=None, help="Nombre de perfil o ruta JSON")
    p.add_argument("--parametros", default=None, help="Ruta a un JSON de umbrales")
    p.add_argument("--sin-rag", action="store_true", help="Sólo sistema experto")
    p.set_defaults(func=comando_consultar)

    p = sub.add_parser("experto", help="Evalúa un perfil con el motor de reglas")
    p.add_argument("--perfil", required=True)
    p.add_argument("--parametros", default=None)
    p.set_defaults(func=comando_experto)

    p = sub.add_parser("reglas", help="Lista las reglas y los parámetros configurados")
    p.add_argument("--parametros", default=None)
    p.set_defaults(func=comando_reglas)

    p = sub.add_parser("resumir", help="Resume normativa con el RAG")
    p.add_argument("--consulta", required=True)
    p.add_argument("--config", default=CONFIGURACION_DEFECTO)
    p.add_argument("--k", type=int, default=5)
    p.add_argument("--sin-llm", action="store_true", help="Resumen extractivo, sin API")
    p.set_defaults(func=comando_resumir)

    p = sub.add_parser("demo", help="Demostración del sistema experto sin API")
    p.set_defaults(func=comando_demo)

    return parser


def main() -> None:
    args = construir_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
