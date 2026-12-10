"""Genera las figuras del proyecto final (sin API ni red).

Uso:
    python scripts/figura_arquitectura.py

Escribe en ``resultados/figuras/``:
- ``fig_arquitectura.png``: recorrido de una consulta por los tres componentes.
- ``fig_corpus.png``: tamaño del corpus por documento.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[1]
DIR_RESULTADOS = RAIZ / "resultados"
DIR_FIGURAS = DIR_RESULTADOS / "figuras"

AZUL = "#dbe5f1"
NARANJA = "#fce4d6"
VERDE = "#e2efda"
AMARILLO = "#fff2cc"
GRIS = "#ededed"
BORDE = "#5b6b7c"


def _caja(ax, x, y, w, h, texto, color, tam=9):
    ax.add_patch(
        mpatches.FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.03,rounding_size=0.08",
            linewidth=1.0,
            edgecolor=BORDE,
            facecolor=color,
        )
    )
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", fontsize=tam)


def _flecha(ax, x1, y1, x2, y2, estilo="-|>", color=BORDE):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(arrowstyle=estilo, color=color, linewidth=1.1, shrinkA=2, shrinkB=2),
    )


def figura_arquitectura() -> Path:
    fig, ax = plt.subplots(figsize=(12.4, 5.6))
    ax.set_xlim(0, 12.4)
    ax.set_ylim(0, 5.6)
    ax.axis("off")

    # Entrada y enrutador
    _caja(ax, 0.15, 2.35, 1.75, 0.95, "Pregunta\ndel estudiante", AMARILLO, 10)
    _caja(ax, 2.25, 2.35, 1.75, 0.95, "Enrutador\nde intención", GRIS, 10)
    _flecha(ax, 1.9, 2.82, 2.25, 2.82)

    # Tres rutas
    _caja(
        ax,
        4.55,
        4.15,
        3.0,
        1.15,
        "Sistema experto\nreglas.json + parametros.json\n(motor trazable)",
        AZUL,
        9,
    )
    _caja(ax, 4.55, 2.35, 3.0, 0.95, "Catálogo de\nprocedimientos", AZUL, 9)
    _caja(ax, 4.55, 0.35, 3.0, 1.15, "RAG\ncorpus -> índice -> recuperación", NARANJA, 9)
    _flecha(ax, 4.0, 3.05, 4.55, 4.55)
    _flecha(ax, 4.0, 2.82, 4.55, 2.82)
    _flecha(ax, 4.0, 2.55, 4.55, 1.05)

    # Salidas
    _caja(ax, 8.1, 4.15, 2.55, 1.15, "Decisión + traza\n+ base normativa", VERDE, 9)
    _caja(ax, 8.1, 2.35, 2.55, 0.95, "Pasos y\ndocumentos", VERDE, 9)
    _caja(ax, 8.1, 0.35, 2.55, 1.15, "Contexto [F1..Fk]\n-> LLM generativo", VERDE, 9)
    _flecha(ax, 7.55, 4.72, 8.1, 4.72)
    _flecha(ax, 7.55, 2.82, 8.1, 2.82)
    _flecha(ax, 7.55, 1.05, 8.1, 1.05)

    # Respuesta final
    _caja(ax, 10.95, 0.35, 1.3, 1.15, "Respuesta\nnatural con\ncitas [F#]", VERDE, 8.5)
    _flecha(ax, 10.65, 0.92, 10.95, 0.92)

    ax.text(0.15, 5.35, "Agente ASI: RAG + sistema experto + IA generativa", fontsize=14, fontweight="bold", color="#1f3b63")
    ax.text(
        0.15,
        0.15,
        "La decisión la toma el motor de reglas; el LLM redacta y cita, no decide.",
        fontsize=9,
        color="#444444",
    )

    DIR_FIGURAS.mkdir(parents=True, exist_ok=True)
    ruta = DIR_FIGURAS / "fig_arquitectura.png"
    fig.tight_layout()
    fig.savefig(ruta, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return ruta


def figura_corpus() -> Path | None:
    ruta_ingesta = DIR_RESULTADOS / "ingesta.json"
    if not ruta_ingesta.exists():
        return None
    datos = json.loads(ruta_ingesta.read_text(encoding="utf-8"))
    documentos = datos.get("detalle", [])
    if not documentos:
        return None

    nombres = [d["archivo"] for d in documentos]
    caracteres = [d["caracteres"] for d in documentos]
    orden = sorted(range(len(caracteres)), key=lambda i: caracteres[i])
    nombres = [nombres[i] for i in orden]
    caracteres = [caracteres[i] for i in orden]

    fig, ax = plt.subplots(figsize=(10.5, 4.0))
    barras = ax.barh(nombres, caracteres, color="#4f81bd", edgecolor="#1f3b63")
    for barra, valor in zip(barras, caracteres):
        ax.text(valor + max(caracteres) * 0.01, barra.get_y() + barra.get_height() / 2, f"{valor:,}".replace(",", "."), va="center", fontsize=8.5)
    ax.set_xlabel("Caracteres extraídos")
    ax.set_title(f"Corpus documental: {datos.get('archivos', len(documentos))} archivos, {datos.get('unidades', '—')} unidades", color="#1f3b63", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlim(0, max(caracteres) * 1.18)

    DIR_FIGURAS.mkdir(parents=True, exist_ok=True)
    ruta = DIR_FIGURAS / "fig_corpus.png"
    fig.tight_layout()
    fig.savefig(ruta, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return ruta


def main() -> None:
    rutas = [figura_arquitectura(), figura_corpus()]
    for ruta in rutas:
        if ruta:
            print(f"Figura escrita en {ruta}")


if __name__ == "__main__":
    main()
