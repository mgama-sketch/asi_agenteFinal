"""Prueba de humo de la interfaz web (sin abrir el navegador).

Uso (desde la raíz del proyecto):
    python scripts/probar_web.py            # comprobaciones rápidas
    python scripts/probar_web.py --completo # incluye RAG y resumen (carga el índice)

No forma parte de las 29 pruebas unitarias: es una verificación de los endpoints
con ``fastapi.testclient`` sobre la misma aplicación que sirve ``python -m web.app``.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from fastapi.testclient import TestClient  # noqa: E402

from web.app import app  # noqa: E402

HECHOS_PRACTICA = {
    "solicitud": {"tipo": "practica"},
    "creditos": {
        "aprobados": 120,
        "totales": 167,
        "profesionales_aprobados": 70,
        "profesionales_totales": 82,
    },
    "estudiante": {"matriculado": True},
}


def revisar(cliente: TestClient, nombre: str, respuesta, fallos: list[str]) -> dict | None:
    marca = "OK " if respuesta.status_code == 200 else "FALLA"
    print(f"[{marca}] {respuesta.status_code} {nombre}")
    if respuesta.status_code != 200:
        print("        ", respuesta.text[:300])
        fallos.append(nombre)
        return None
    tipo = respuesta.headers.get("content-type", "")
    return respuesta.json() if "application/json" in tipo else None


def main() -> int:
    parser = argparse.ArgumentParser(description="Prueba de humo de la web del Agente ASI")
    parser.add_argument("--completo", action="store_true", help="incluye RAG y resumen")
    args = parser.parse_args()

    cliente = TestClient(app)
    fallos: list[str] = []

    print("== Interfaz y estado ==")
    inicio = cliente.get("/")
    print(f"[{'OK ' if inicio.status_code == 200 else 'FALLA'}] {inicio.status_code} GET /")
    if inicio.status_code != 200:
        fallos.append("GET /")
    for ruta in ("/static/css/estilos.css", "/static/js/app.js"):
        respuesta = cliente.get(ruta)
        print(f"[{'OK ' if respuesta.status_code == 200 else 'FALLA'}] {respuesta.status_code} GET {ruta}")
        if respuesta.status_code != 200:
            fallos.append(ruta)

    estado = revisar(cliente, "GET /api/estado", cliente.get("/api/estado"), fallos)
    perfiles = revisar(cliente, "GET /api/perfiles", cliente.get("/api/perfiles"), fallos)
    reglas = revisar(cliente, "GET /api/reglas", cliente.get("/api/reglas"), fallos)
    corpus = revisar(cliente, "GET /api/corpus", cliente.get("/api/corpus"), fallos)

    if estado:
        print(
            "        LLM:",
            "disponible" if estado.get("llm_disponible") else "modo local",
            "| índice:",
            "listo" if estado.get("indice_disponible") else "por construir",
            "| reglas:",
            estado.get("reglas"),
            "| perfiles:",
            estado.get("perfiles"),
        )
    if reglas:
        print("        umbrales pendientes:", reglas.get("parametros_pendientes"))
    if corpus:
        print("        corpus:", corpus.get("resumen"))
    if perfiles:
        print("        perfiles:", [p["id"] for p in perfiles["perfiles"]])

    print("\n== Sistema experto ==")
    evaluacion = revisar(
        cliente,
        "POST /api/evaluar practica_ok",
        cliente.post("/api/evaluar", json={"perfil_id": "practica_ok"}),
        fallos,
    )
    if evaluacion:
        print("        respuesta:", evaluacion["respuesta"].splitlines()[0])
        print("        faltantes:", evaluacion["faltantes"])

    evaluacion = revisar(
        cliente,
        "POST /api/evaluar practica_sin_desglose",
        cliente.post("/api/evaluar", json={"perfil_id": "practica_sin_desglose"}),
        fallos,
    )
    if evaluacion:
        print("        faltantes:", evaluacion["faltantes"])

    print("\n== Agente (sin API) ==")
    for etiqueta, cuerpo in (
        ("decisión con hechos", {"pregunta": "¿Puedo inscribir la práctica?", "hechos": HECHOS_PRACTICA}),
        ("procedimiento", {"pregunta": "¿Cómo hago la cancelación de una asignatura?"}),
    ):
        respuesta = revisar(
            cliente,
            f"POST /api/chat ({etiqueta})",
            cliente.post("/api/chat", json=cuerpo),
            fallos,
        )
        if respuesta:
            print(f"        modo={respuesta['modo']} ruta={respuesta['ruta']} fuentes={len(respuesta['fuentes'])}")

    if args.completo:
        print("\n== RAG y resumen (carga el índice) ==")
        inicio_t = time.perf_counter()
        respuesta = revisar(
            cliente,
            "POST /api/resumen",
            cliente.post("/api/resumen", json={"tema": "cancelación de asignaturas"}),
            fallos,
        )
        if respuesta:
            print(
                f"        modo={respuesta['modo']} fragmentos={len(respuesta['fragmentos'])} "
                f"tiempo={time.perf_counter() - inicio_t:.1f}s"
            )
        respuesta = revisar(
            cliente,
            "POST /api/chat (documental)",
            cliente.post("/api/chat", json={"pregunta": "¿Cuál es la nota mínima para aprobar?"}),
            fallos,
        )
        if respuesta:
            print(f"        modo={respuesta['modo']} ruta={respuesta['ruta']} fuentes={len(respuesta['fuentes'])}")

    print()
    if fallos:
        print("Fallaron:", ", ".join(fallos))
        return 1
    print("Todos los endpoints respondieron correctamente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
