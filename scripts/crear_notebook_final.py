"""Genera Agente_ASI_Final.ipynb (versión corta) sin depender de nbformat.

Uso (desde la raíz del proyecto):
    python scripts/crear_notebook_final.py

Cuaderno visual y breve: portada, arquitectura, entorno, RAG + resumen,
sistema experto + agente y cierre. Cada paso trae una explicación corta,
el código y la salida que produce.
"""

from __future__ import annotations

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "Agente_ASI_Final.ipynb"


def md(texto: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": texto.strip("\n").splitlines(keepends=True),
    }


def codigo(texto: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": texto.strip("\n").splitlines(keepends=True),
    }


CELDAS = [
    # ------------------------------------------------------------------
    # PORTADA
    # ------------------------------------------------------------------
    md(
        r"""
<div style="border:3px solid #1f3b63;border-radius:14px;padding:28px 34px;background:linear-gradient(180deg,#f7fafd,#e8f0f8);">
<div style="text-align:center;">
<p style="margin:0;color:#1f3b63;letter-spacing:3px;font-size:13px;">UNIVERSIDAD NACIONAL DE COLOMBIA — SEDE MANIZALES</p>
<p style="margin:2px 0 0;color:#44546a;font-size:12px;">Facultad de Administración · Departamento de Informática y Computación</p>
<h1 style="margin:18px 0 6px;color:#1f3b63;font-size:38px;line-height:1.1;">Agente ASI</h1>
<h2 style="margin:0 0 18px;color:#2e5a88;font-size:20px;font-weight:500;">RAG + Sistema Experto + IA Generativa para reglamentos académicos</h2>
<hr style="border:none;border-top:2px solid #1f3b63;width:60%;margin:0 auto 18px;">
<p style="margin:4px 0;font-size:15px;"><b>Opción 9.</b> Agentes Inteligentes para apoyo con reglamentos académicos de ASI</p>
<p style="margin:4px 0;font-size:14px;">Curso: Sistemas Inteligentes Computacionales</p>
<p style="margin:4px 0;font-size:14px;">Profesor: Néstor Darío Duque Méndez</p>
<p style="margin:4px 0;font-size:14px;">Autores: Manuela Gama Peña · Franklin Alfonso Libreros</p>
<p style="margin:4px 0;font-size:14px;">Programa: Administración de Sistemas Informáticos</p>
<p style="margin:14px 0 0;font-size:12px;color:#666;">Proyecto final · 2026</p>
</div>
</div>

> **Cuaderno corto.** Ejecute las celdas de arriba hacia abajo. Las secciones de **sistema experto y agente** funcionan sin clave y sin internet. Las de **IA generativa** necesitan una clave de OpenRouter; si no la hay, el cuaderno lo avisa y continúa.
"""
    ),

    # ------------------------------------------------------------------
    # ÍNDICE
    # ------------------------------------------------------------------
    md(
        r"""
## Índice

1. [Problema y opción 9](#1-problema-y-opción-9)
2. [Arquitectura](#2-arquitectura)
3. [Entorno](#3-entorno)
4. [Paso 1 · Recuperación RAG](#4-paso-1--recuperación-rag)
5. [Paso 2 · Respuesta fundamentada](#5-paso-2--respuesta-fundamentada)
6. [Paso 3 · Resumen automático](#6-paso-3--resumen-automático)
7. [Paso 4 · Reglas y umbrales](#7-paso-4--reglas-y-umbrales)
8. [Paso 5 · Motor sin API](#8-paso-5--motor-sin-api)
9. [Paso 6 · Trazabilidad](#9-paso-6--trazabilidad)
10. [Paso 7 · El agente](#10-paso-7--el-agente)
11. [Paso 8 · Procedimiento](#11-paso-8--procedimiento)
12. [Resultados y límites](#12-resultados-y-límites)
13. [Cierre y guion](#13-cierre-y-guion)
14. [Referencias](#14-referencias)
"""
    ),

    # ------------------------------------------------------------------
    # 1. PROBLEMA
    # ------------------------------------------------------------------
    md(
        r"""
## 1. Problema y opción 9

Los estudiantes de Administración de Sistemas Informáticos (ASI) resuelven dudas sobre
**reglamentos, calendarios y trámites** repartidas en varios documentos. Una búsqueda
por palabras clave encuentra el documento, pero no responde *«¿puedo inscribir la
práctica?»* ni *«¿procede cancelar en la semana 12?»*. Además, una respuesta puramente
generativa puede inventar un artículo o un umbral.

El proyecto construye un **agente** con tres rutas: **reglas** (deciden), **procedimientos**
(pasos y documentos) y **RAG** (responde con evidencia citada).

| Requisito de la Opción 9 | Dónde se cumple |
|---|---|
| Indexación de reglamentos en base vectorial | `src/base_vectorial.py`, `src/embeddings.py` |
| Recuperación de fragmentos relevantes | `src/recuperacion.py` (densa e híbrida con RRF) |
| Generación fundamentada | `src/generacion_respuestas.py` (citas `[F#]` y abstención) |
| Reglas institucionales | `src/experto/`, `data/reglas.json` |
| Respuestas naturales y resumen | `responder()` y `resumir_normativa()` |
| Agente conversacional | `src/agente.py` |

> **Principio:** el LLM **redacta**, las reglas **deciden** y las fuentes **verifican**.
> Si falta un dato, el agente lo pide en lugar de inventarlo.
"""
    ),

    # ------------------------------------------------------------------
    # 2. ARQUITECTURA
    # ------------------------------------------------------------------
    md(
        r"""
## 2. Arquitectura

Una pregunta pasa por un **clasificador de intención** y toma una de tres rutas:
decisión con reglas, procedimiento administrativo o consulta documental (RAG). La
figura resume el recorrido completo.
"""
    ),
    codigo(
        r"""
from pathlib import Path
from IPython.display import Image, display

figura = Path("resultados/figuras/fig_arquitectura.png")
if not figura.exists():
    import subprocess, sys
    subprocess.run([sys.executable, "scripts/figura_arquitectura.py"], check=True)
display(Image(filename=str(figura)))
"""
    ),

    # ------------------------------------------------------------------
    # 3. ENTORNO
    # ------------------------------------------------------------------
    md(
        r"""
## 3. Entorno

En **Colab**, cambie `REPO_URL` por la URL de su repositorio. En **local**, si ya está
dentro del proyecto, no clona nada. La celda comprueba que exista `src/main.py`.

Requisitos: Python 3.10+, dependencias de `requirements.txt` y, **opcional**, una clave
de OpenRouter para la IA generativa.
"""
    ),
    codigo(
        r"""
import os
import subprocess
import sys
from pathlib import Path

# CAMBIE "USUARIO" por su usuario de GitHub antes de ejecutar en Colab.
REPO_URL = "https://github.com/USUARIO/asi_agenteFinal.git"
RAIZ = Path("/content/asi_agenteFinal")

if "USUARIO" not in REPO_URL:
    if not RAIZ.exists():
        subprocess.run(["git", "clone", "-q", REPO_URL, str(RAIZ)], check=True)
    else:
        subprocess.run(["git", "-C", str(RAIZ), "pull", "-q"], check=True)

if not (RAIZ / "src").exists():
    RAIZ = Path.cwd()

os.chdir(RAIZ)
print("Proyecto:", RAIZ)
assert (RAIZ / "src" / "main.py").exists(), "No se encontró src/main.py"
"""
    ),
    codigo(
        r"""
# En Colab instala las dependencias. En local puede omitirlo si ya las instaló.
subprocess.run(
    [sys.executable, "-m", "pip", "install", "-q", "-r", "requirements.txt"],
    check=False,
)
"""
    ),
    md(
        r"""
### Clave de OpenRouter (solo para IA generativa)

La clave se lee del entorno, de los secretos de Colab o se pide con `getpass`.
**No está escrita en el cuaderno ni en el repositorio.** Si no hay clave, el cuaderno
sigue funcionando: solo se omiten las llamadas al LLM.
"""
    ),
    codigo(
        r"""
import sys

sys.path.insert(0, str(RAIZ))

if not os.getenv("OPENROUTER_API_KEY"):
    try:
        from google.colab import userdata
        os.environ["OPENROUTER_API_KEY"] = userdata.get("OPENROUTER_API_KEY")
    except Exception:
        from getpass import getpass
        os.environ["OPENROUTER_API_KEY"] = getpass(
            "OpenRouter API key (Enter para trabajar sin LLM): "
        )

print("Clave configurada:", bool(os.getenv("OPENROUTER_API_KEY")))
"""
    ),

    # ------------------------------------------------------------------
    # PASO 1 · RECUPERACIÓN
    # ------------------------------------------------------------------
    md(
        r"""
## 4. Paso 1 · Recuperación RAG

El corpus son **6 documentos** (5 PDF + 1 DOCX) en `data/documentos_fuente/`. Cada
fragmento se codifica con `paraphrase-multilingual-MiniLM-L12-v2` y se guarda en un
índice **FAISS**. Al construir el recuperador, el índice se crea o se reutiliza de la
caché automáticamente.

- **R0 y R1:** búsqueda densa (similitud coseno).
- **R2 (producción):** búsqueda híbrida densa + TF-IDF, fusionada con RRF.

Se hace la misma pregunta a las tres configuraciones. Cada resultado trae **archivo**,
**localizador** y **puntaje**. El puntaje de R2 es una fusión RRF: no se compara con el
coseno de R0/R1.
"""
    ),
    codigo(
        r"""
from src.config import CONFIGURACIONES
from src.recuperacion import Recuperador

PREGUNTA = "¿Cuál es la nota mínima para aprobar una asignatura?"

for config_id in ["R0", "R1", "R2"]:
    recuperador = Recuperador(CONFIGURACIONES[config_id])
    print(f"\n=== {config_id} ===")
    for resultado in recuperador.buscar(PREGUNTA, k=3):
        fragmento = resultado.fragmento
        print(
            f"[F{resultado.rank}] {fragmento['archivo']} · "
            f"{fragmento['localizador']} · score={resultado.score:.4f}"
        )
"""
    ),

    # ------------------------------------------------------------------
    # PASO 2 · GENERACIÓN
    # ------------------------------------------------------------------
    md(
        r"""
## 5. Paso 2 · Respuesta fundamentada

El pipeline numera los fragmentos `[F1]`, `[F2]`, … arma un contexto con archivo y
localizador, y pide al LLM una respuesta **solo** con ese contexto, con citas y con una
frase de abstención si la evidencia no alcanza. Sin clave, la celda lo informa y no falla.
"""
    ),
    codigo(
        r"""
from src.config import validar_configuracion
from src.generacion_respuestas import ClienteOpenRouter, responder
from src.recuperacion import Recuperador

if os.getenv("OPENROUTER_API_KEY"):
    validar_configuracion()
    config_rag = CONFIGURACIONES["R2"]
    corrida = responder(
        "¿Cuáles son los requisitos para la matrícula inicial?",
        config_rag,
        ClienteOpenRouter(),
        Recuperador(config_rag),
    )
    print(corrida["respuesta_con_fuentes"])
    print(
        f"\nRecuperación: {corrida['tiempo_recuperacion_s']} s · "
        f"Generación: {corrida['tiempo_generacion_s']} s · "
        f"¿Se abstuvo?: {corrida['abstencion_detectada']}"
    )
    print("\nFragmentos usados:")
    for fragmento in corrida["contexto"]["fragmentos"]:
        print(f"[{fragmento['etiqueta']}] {fragmento['archivo']}, {fragmento['localizador']}")
else:
    print("Sin clave: se omite la llamada al LLM. Ejecute la celda de la clave para configurarla.")
"""
    ),

    # ------------------------------------------------------------------
    # PASO 3 · RESUMEN
    # ------------------------------------------------------------------
    md(
        r"""
## 6. Paso 3 · Resumen automático

La IA generativa también resume un tema disperso: pide entre 5 y 8 viñetas, cada una con
su fragmento `[F#]`. Sin clave se usa un **resumen extractivo local**, así la celda
funciona incluso sin internet.
"""
    ),
    codigo(
        r"""
from src.generacion_respuestas import resumir_normativa

resumen = resumir_normativa(
    "cancelación de asignaturas y mínimo de créditos",
    CONFIGURACIONES["R2"],
    cliente=ClienteOpenRouter() if os.getenv("OPENROUTER_API_KEY") else None,
)
print("Modo:", resumen["modo"])
print(resumen["resumen"])
"""
    ),

    # ------------------------------------------------------------------
    # PASO 4 · REGLAS
    # ------------------------------------------------------------------
    md(
        r"""
## 7. Paso 4 · Reglas y umbrales

Las reglas son **declarativas** (`data/reglas.json`): `cuando` (disparadores),
`requiere` (condiciones), `entonces`/`alternativa` (conclusión) y `fuente` (documento y
localizador). Los umbrales viven en `data/parametros.json`, **todos con fuente**:

| Parámetro | Valor | Fuente |
|---|---|---|
| `academico.nota_minima` | 3.0 | Estatuto, Art. 30 |
| `academico.evaluaciones_minimas` | 3 | Estatuto, Art. 27 |
| `practica.creditos_profesionales_min` | 63 (77 % de 82) | Malla, prerrequisito C |
| `cancelacion.minimo_creditos` | 10 | Estatuto, Art. 10 |
| `grado.pct_min` | 100 % | Estatuto, Art. 52 |

> Si un umbral no estuviera documentado se dejaría en `null` y la regla quedaría
> `no_configurada`. Hoy **no hay ningún `null`**.
"""
    ),
    codigo(
        r"""
from src.experto import construir_motor, listar_reglas, parametros_pendientes

for regla in listar_reglas():
    fuente = regla["fuente"] or {}
    print(f"[{regla['id']}] {regla['nombre']}")
    print(f"    Fuente: {fuente.get('archivo')}, {fuente.get('localizador')}")

motor_real = construir_motor()
print("\nUmbrales sin configurar:", parametros_pendientes(motor_real.parametros))
"""
    ),

    # ------------------------------------------------------------------
    # PASO 5 · MOTOR SIN API
    # ------------------------------------------------------------------
    md(
        r"""
## 8. Paso 5 · Motor sin API

**Ocho perfiles** se evalúan con el mismo motor, sin clave y sin internet. Se comparan
dos juegos de parámetros: los umbrales documentados y un escenario más exigente
(`parametros_ejemplo.json`, **no institucional**).

Tres comportamientos honestos:

- `practica_sin_creditos` → la práctica **no** está habilitada.
- `practica_sin_desglose` → el motor **no supone** los créditos del componente y pide el
  dato (`R-PRA-01`).
- `cancelacion_post50` → la cancelación **no** procede sin aprobación del Consejo.

Cambiar el JSON cambia la decisión **sin tocar el código**.
"""
    ),
    codigo(
        r"""
from src.config import DIR_DATOS
from src.experto import cargar_perfiles, preparar_hechos

perfiles = cargar_perfiles()
juegos = [
    ("parametros.json (documentados)", DIR_DATOS / "parametros.json"),
    ("parametros_ejemplo.json (más exigente)", DIR_DATOS / "parametros_ejemplo.json"),
]

for titulo, ruta in juegos:
    motor = construir_motor(parametros=ruta)
    print(f"\n=== {titulo} ===")
    for nombre, datos in perfiles.items():
        resultado = motor.evaluar(preparar_hechos(datos["hechos"]))
        veredictos = [
            f"{r.conclusion['campo']}={r.conclusion['valor']}"
            for r in resultado.reglas
            if r.estado in {"aplicada", "alternativa"} and r.conclusion
        ]
        sin_datos = [r.id for r in resultado.reglas if r.estado == "datos_faltantes"]
        linea = f"  {nombre:30} -> {', '.join(veredictos) or 'sin decisión'}"
        if sin_datos and not veredictos:
            linea += f" · faltan datos: {', '.join(sin_datos)}"
        print(linea)
"""
    ),

    # ------------------------------------------------------------------
    # PASO 6 · TRAZABILIDAD
    # ------------------------------------------------------------------
    md(
        r"""
## 9. Paso 6 · Trazabilidad

Para auditar una decisión, el motor guarda **cada condición** con su valor actual, el
esperado, el resultado y el origen (hecho o parámetro). Esta es la traza del perfil
`cancelacion_post50`.
"""
    ),
    codigo(
        r"""
import json

motor_demo = construir_motor()
hechos = preparar_hechos(perfiles["cancelacion_post50"]["hechos"])
resultado = motor_demo.evaluar(hechos)

print("Hechos:", json.dumps(hechos, ensure_ascii=False))
for regla in resultado.reglas:
    print(f"\n[{regla.id}] {regla.nombre} -> {regla.estado}")
    for condicion in regla.condiciones:
        print(
            f"    {condicion.campo} {condicion.operador} {condicion.esperado!r} | "
            f"actual={condicion.actual!r} | resultado={condicion.resultado} "
            f"({condicion.origen})"
        )
"""
    ),

    # ------------------------------------------------------------------
    # PASO 7 · AGENTE
    # ------------------------------------------------------------------
    md(
        r"""
## 10. Paso 7 · El agente

El agente enruta según la intención y **no supone datos**. Se prueban tres casos:

1. **Sin perfil:** la pregunta es una decisión, pero faltan hechos; el agente los pide.
2. **Con perfil (`practica_ok`):** decide con reglas y cita la base normativa.
3. **Sin desglose:** no puede estimar `creditos.profesionales_aprobados` y lo reporta.
"""
    ),
    codigo(
        r"""
from src.agente import responder_agente

casos = [
    ("sin perfil", None),
    ("con perfil (practica_ok)", perfiles["practica_ok"]["hechos"]),
    ("sin desglose de créditos", perfiles["practica_sin_desglose"]["hechos"]),
]

for etiqueta, hechos_perfil in casos:
    r = responder_agente(
        "¿Puedo inscribir la práctica?",
        perfil=hechos_perfil,
        motor=motor_real,
        incluir_rag=False,
    )
    print(f"\n=== {etiqueta} · modo={r.modo} ===")
    print(r.respuesta)
    if r.faltantes:
        print("Datos faltantes:", r.faltantes)
"""
    ),

    # ------------------------------------------------------------------
    # PASO 8 · PROCEDIMIENTO
    # ------------------------------------------------------------------
    md(
        r"""
## 11. Paso 8 · Procedimiento

Si la pregunta pide pasos o documentos, responde el **catálogo de procedimientos**
(`data/reglas.json` → `procedimientos`), con la fuente de cada paso. No hace falta clave.
"""
    ),
    codigo(
        r"""
r = responder_agente("¿Cómo hago la cancelación de una asignatura?", incluir_rag=False)
print("Modo:", r.modo)
print(r.respuesta)
"""
    ),

    # ------------------------------------------------------------------
    # RESULTADOS
    # ------------------------------------------------------------------
    md(
        r"""
## 12. Resultados y límites

| Indicador | Valor |
|---|---|
| Documentos del corpus | 6 (5 PDF + 1 DOCX) |
| Páginas de PDF / unidades | 38 / 68 |
| Caracteres extraídos | 74.163 |
| Fragmentos 400/60 y 200/30 | 80 y 126 |
| Reglas y procedimientos | 8 y 3 |
| Perfiles evaluados | 8 |
| Umbrales sin configurar | 0 |
| Perfiles con decisión | 7 de 8 |
| Pruebas automáticas | 29 |

**Lectura:** el único perfil sin decisión (`practica_sin_desglose`) no es un fallo: el
motor **se abstiene** en lugar de estimar un dato que falta.

**Límites:** el corpus es finito; el LLM puede variar entre corridas; la recuperación
híbrida no siempre gana; el agente **no reemplaza a la Secretaría**; la clave API no se
incluye (use `.env`).
"""
    ),

    # ------------------------------------------------------------------
    # CIERRE
    # ------------------------------------------------------------------
    md(
        r"""
## 13. Cierre y guion

### Tres preguntas para explicar cualquier decisión

1. **¿Qué fuente lo dice?** → `fuente.archivo` y `fuente.localizador`.
2. **¿Qué regla lo decide?** → `id` de la regla y su traza.
3. **¿Qué dato falta?** → `datos_faltantes` o `no_configurada`.

### Guion corto (5 minutos)

1. **Problema:** información académica dispersa en reglamentos y formatos.
2. **Solución:** agente con tres rutas (reglas, procedimientos, RAG).
3. **RAG:** corpus → índice FAISS → recuperación → LLM con citas.
4. **Sistema experto:** reglas declarativas, umbrales documentados, traza completa.
5. **Demostración:** `python -m src.main demo` y el perfil `practica_ok`.
6. **Honestidad:** si falta un dato o una norma, el sistema se abstiene.

> **Frase de cierre:** el agente no inventa la norma: la encuentra, la cita y, cuando no
> puede decidir, lo dice.
"""
    ),

    # ------------------------------------------------------------------
    # REFERENCIAS
    # ------------------------------------------------------------------
    md(
        r"""
## 14. Referencias

### Documentos del corpus

- `estatuto_estudiantil.pdf` — Estatuto estudiantil (Arts. 9, 10, 27, 30, 52).
- `MallaCurricularAcuerdo05del2023.pdf` — prerrequisito C de Práctica.
- `calendario-academico-pregrado.pdf`, `InstructivoMatriula.pdf`,
  `programa_admon_sistemas..pdf`, `faq_estudiantil.md` (DOCX con extensión `.md`).

### Estructura y reproducción

```
asi_agenteFinal/
├── Agente_ASI_Final.ipynb      # este cuaderno
├── README.md                   # instalación y uso
├── data/                       # corpus, reglas, parámetros y perfiles
├── src/                        # código fuente (RAG, experto, agente)
├── tests/                      # 29 pruebas sin API
├── scripts/                    # generadores y evaluación
├── informe/                    # Informe_Agente_ASI.md/.docx/.pdf
└── resultados/                 # ingesta, evaluación y figuras
```

```bash
python -m src.main ingesta                 # resumen del corpus
python -m src.main demo                    # sistema experto, sin API
python scripts/evaluar_experto.py          # tabla de evaluación
python -m unittest discover -s tests -t .  # 29 pruebas
```
"""
    ),
]


def main() -> None:
    notebook = {
        "cells": CELDAS,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.10"},
            "colab": {"provenance": []},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    DESTINO.write_text(
        json.dumps(notebook, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(f"Notebook escrito en {DESTINO} ({len(CELDAS)} celdas)")


if __name__ == "__main__":
    main()
