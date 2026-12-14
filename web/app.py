"""Servidor web del Agente ASI (FastAPI).

Arranque:
    python -m web.app

Variables de entorno opcionales:
    HOST   (por defecto 127.0.0.1)
    PORT   (por defecto 8000)
    OPENROUTER_API_KEY  (si falta, el sistema responde en modo extractivo local)

La aplicación no modifica el núcleo ``src``: sólo lo importa a través de
``web.servicio``. Los endpoints son síncronos para que FastAPI los ejecute en su
pool de hilos, porque la recuperación y el LLM son operaciones bloqueantes.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from web import servicio

STATIC = Path(__file__).resolve().parent / "static"

app = FastAPI(
    title="Agente ASI · Web",
    description=(
        "Asistente inteligente de reglamentos, trámites y requisitos académicos "
        "del programa de Administración de Sistemas Informáticos (RAG + sistema "
        "experto + IA generativa)."
    ),
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url=None,
)


# ---------------------------------------------------------------------------
# Esquemas de entrada
# ---------------------------------------------------------------------------
class PreguntaIn(BaseModel):
    pregunta: str = Field(..., min_length=1, max_length=1200)
    perfil_id: str | None = None
    hechos: dict | None = None


class EvaluacionIn(BaseModel):
    perfil_id: str | None = None
    hechos: dict | None = None


class TemaIn(BaseModel):
    tema: str = Field(..., min_length=1, max_length=300)


def _error(error: Exception) -> HTTPException:
    if isinstance(error, KeyError):
        return HTTPException(status_code=404, detail=str(error).strip("'\""))
    if isinstance(error, ValueError):
        return HTTPException(status_code=400, detail=str(error))
    return HTTPException(
        status_code=500,
        detail=f"{type(error).__name__}: {error}",
    )


# ---------------------------------------------------------------------------
# Interfaz
# ---------------------------------------------------------------------------
@app.get("/", include_in_schema=False)
def portada() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/api/salud")
def salud() -> dict:
    return {"ok": True, "servicio": "agente-asi-web"}


@app.get("/api/estado")
def estado() -> dict:
    try:
        return servicio.estado()
    except Exception as error:  # noqa: BLE001 - se devuelve un mensaje claro
        raise _error(error) from error


@app.get("/api/perfiles")
def perfiles() -> dict:
    try:
        return {"perfiles": servicio.listar_perfiles_web()}
    except Exception as error:  # noqa: BLE001
        raise _error(error) from error


@app.get("/api/reglas")
def reglas() -> dict:
    try:
        return servicio.explorar_reglas()
    except Exception as error:  # noqa: BLE001
        raise _error(error) from error


@app.get("/api/corpus")
def corpus() -> dict:
    try:
        return servicio.explorar_corpus()
    except Exception as error:  # noqa: BLE001
        raise _error(error) from error


@app.post("/api/chat")
def chat(datos: PreguntaIn) -> dict:
    try:
        return servicio.chat(datos.pregunta, datos.perfil_id, datos.hechos)
    except Exception as error:  # noqa: BLE001
        raise _error(error) from error


@app.post("/api/evaluar")
def evaluar(datos: EvaluacionIn) -> dict:
    try:
        return servicio.evaluar_experto(datos.perfil_id, datos.hechos)
    except Exception as error:  # noqa: BLE001
        raise _error(error) from error


@app.post("/api/resumen")
def resumen(datos: TemaIn) -> dict:
    try:
        return servicio.resumen(datos.tema)
    except Exception as error:  # noqa: BLE001
        raise _error(error) from error


@app.exception_handler(404)
def no_encontrado(_request, _exc) -> JSONResponse:  # pragma: no cover - borde
    return JSONResponse(status_code=404, content={"detail": "Recurso no encontrado."})


app.mount("/static", StaticFiles(directory=STATIC), name="static")


def main() -> None:
    import uvicorn

    host = os.getenv("HOST", "127.0.0.1")
    puerto = int(os.getenv("PORT", "8000"))
    print(f"Agente ASI · Web en http://{host}:{puerto} (Ctrl+C para detener)")
    uvicorn.run("web.app:app", host=host, port=puerto, reload=False)


if __name__ == "__main__":
    main()
