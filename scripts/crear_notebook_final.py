"""Genera Agente_ASI_Final.ipynb sin depender de nbformat.

Uso (desde la raíz del proyecto):
    python scripts/crear_notebook_final.py

El cuaderno está pensado para leerse y ejecutarse de arriba a abajo:
cada paso trae explicación, código y la salida que produce.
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

> **Cómo usar este cuaderno.** Ejecute las celdas de arriba hacia abajo. Las celdas marcadas como **sin API** funcionan sin clave y sin internet. Las celdas de **IA generativa** necesitan una clave de OpenRouter; si no la hay, el cuaderno lo avisa y continúa sin fallar.
"""
    ),

    # ------------------------------------------------------------------
    # ÍNDICE
    # ------------------------------------------------------------------
    md(
        r"""
## Índice

1. [Problema, objetivo y opción 9](#1-problema-objetivo-y-opción-9)
2. [Arquitectura de la solución](#2-arquitectura-de-la-solución)
3. [Requisitos y formas de ejecución](#3-requisitos-y-formas-de-ejecución)
4. [Paso 0 · Preparar el entorno](#4-paso-0--preparar-el-entorno)
5. [Paso 0b · Clave de OpenRouter](#5-paso-0b--clave-de-openrouter)
6. [Paso 1 · Cargar el corpus documental](#6-paso-1--cargar-el-corpus-documental)
7. [Paso 2 · Fragmentar los documentos](#7-paso-2--fragmentar-los-documentos)
8. [Paso 3 · Construir el índice vectorial](#8-paso-3--construir-el-índice-vectorial)
9. [Paso 4 · Recuperar fragmentos relevantes](#9-paso-4--recuperar-fragmentos-relevantes)
10. [Paso 5 · Generar una respuesta fundamentada](#10-paso-5--generar-una-respuesta-fundamentada)
11. [Paso 6 · Resumen automático de normativa](#11-paso-6--resumen-automático-de-normativa)
12. [Paso 7 · Sistema experto: reglas y umbrales](#12-paso-7--sistema-experto-reglas-y-umbrales)
13. [Paso 8 · Motor de reglas sin API](#13-paso-8--motor-de-reglas-sin-api)
14. [Paso 9 · Trazabilidad de una decisión](#14-paso-9--trazabilidad-de-una-decisión)
15. [Paso 10 · El agente pide los datos que faltan](#15-paso-10--el-agente-pide-los-datos-que-faltan)
16. [Paso 11 · El agente decide con un perfil](#16-paso-11--el-agente-decide-con-un-perfil)
17. [Paso 12 · Procedimiento administrativo](#17-paso-12--procedimiento-administrativo)
18. [Paso 13 · Arquitectura visual del agente](#18-paso-13--arquitectura-visual-del-agente)
19. [Paso 14 · Evaluación del sistema experto](#19-paso-14--evaluación-del-sistema-experto)
20. [Paso 15 · Pruebas automáticas](#20-paso-15--pruebas-automáticas)
21. [Paso 16 · Parametrización](#21-paso-16--parametrización)
22. [Resultados, límites y decisiones de diseño](#22-resultados-límites-y-decisiones-de-diseño)
23. [Cierre y guion de defensa](#23-cierre-y-guion-de-defensa)
24. [Referencias y estructura del repositorio](#24-referencias-y-estructura-del-repositorio)
"""
    ),

    # ------------------------------------------------------------------
    # 1. PROBLEMA
    # ------------------------------------------------------------------
    md(
        r"""
## 1. Problema, objetivo y opción 9

### El problema

Los estudiantes de Administración de Sistemas Informáticos (ASI) necesitan resolver
dudas sobre **reglamentos, normativas, formatos, calendarios y procedimientos
administrativos**. Esa información está repartida en varios documentos y no siempre
es fácil encontrar el artículo, la página o el paso exacto.

### El objetivo

Desarrollar un **agente conversacional** que responda preguntas usando **documentos
institucionales**, y que además sepa **decidir** cuando la pregunta depende de reglas
(por ejemplo, si un estudiante puede inscribir la práctica).

### La opción 9 del enunciado

| Requisito del enunciado | Cómo se cumple en este proyecto |
|---|---|
| **RAG:** indexación de reglamentos en una base vectorial | `src/carga_documentos.py`, `src/procesamiento_texto.py`, `src/embeddings.py`, `src/base_vectorial.py` |
| **RAG:** recuperación de fragmentos relevantes | `src/recuperacion.py` (búsqueda densa e híbrida con fusión RRF) |
| **RAG:** generación de respuestas fundamentadas | `src/generacion_respuestas.py` (prompt con citas `[F#]` y abstención) |
| **Sistemas expertos:** reglas institucionales | `src/experto/motor.py`, `src/experto/reglas.py`, `data/reglas.json` |
| **IA generativa:** respuestas naturales y resumen de normativas | `responder()` y `resumir_normativa()` en `src/generacion_respuestas.py` |
| **Agente conversacional** | `src/agente.py` enruta entre decisión, procedimiento y consulta documental |

> **Principio de diseño:** el LLM **no decide**. La decisión institucional la toma el
> motor de reglas con umbrales documentados; el LLM redacta y cita. Si falta un dato,
> el agente lo pide en lugar de inventarlo.
"""
    ),

    # ------------------------------------------------------------------
    # 2. ARQUITECTURA
    # ------------------------------------------------------------------
    md(
        r"""
## 2. Arquitectura de la solución

El agente tiene tres rutas de respuesta:

1. **Decisión con reglas.** Si la pregunta es una decisión (`¿puedo…?`, `¿procede…?`)
   y hay un perfil del estudiante, responde el **sistema experto**. Devuelve decisión,
   traza y base normativa.
2. **Procedimiento.** Si la pregunta pide pasos o documentos, responde el **catálogo
   de procedimientos** con la fuente de cada paso.
3. **Consulta documental.** Si es una pregunta abierta, responde el **RAG**: recupera
   fragmentos, arma el contexto y el LLM genera una respuesta con citas o se abstiene.

La figura siguiente resume el recorrido. La decisión la toma el motor de reglas; el
LLM redacta y cita, no decide.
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
    # 3. REQUISITOS
    # ------------------------------------------------------------------
    md(
        r"""
## 3. Requisitos y formas de ejecución

### Requisitos

- Python 3.10 o superior.
- Las dependencias de `requirements.txt` (`pymupdf`, `sentence-transformers`,
  `faiss-cpu`, `scikit-learn`, `openai`, `python-docx`, `matplotlib`, `jupyter`).
- **Opcional:** una clave de OpenRouter para las respuestas con IA generativa.
- El sistema experto, las pruebas y la evaluación **no necesitan clave ni internet**.

### Tres formas de ejecutar

| Forma | Comando | Qué necesita |
|---|---|---|
| Cuaderno (esta libreta) | abrir `Agente_ASI_Final.ipynb` | Jupyter o Colab |
| Línea de comandos | `python -m src.main demo` | nada (sin API) |
| Línea de comandos con RAG | `python -m src.main consultar --pregunta "..."` | clave y corpus |

### Instalación local

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env          # y escriba su OPENROUTER_API_KEY
```
"""
    ),

    # ------------------------------------------------------------------
    # 4. PREPARAR ENTORNO
    # ------------------------------------------------------------------
    md(
        r"""
## 4. Paso 0 · Preparar el entorno

En **Google Colab**, cambie `REPO_URL` por la dirección de su repositorio y ejecute la
celda. En **local**, si ya está dentro de la carpeta del proyecto, la celda no clona
nada. La celda también comprueba que exista `src/main.py` antes de continuar.
"""
    ),
    codigo(
        r"""
import os
from pathlib import Path

# CAMBIE "USUARIO" por su usuario de GitHub antes de ejecutar en Colab.
REPO_URL = "https://github.com/USUARIO/asi_agenteFinal.git"
RAIZ = Path("/content/asi_agenteFinal")

if "USUARIO" not in REPO_URL:
    if not RAIZ.exists():
        !git clone -q {REPO_URL} {RAIZ}
    else:
        !git -C {RAIZ} pull -q

if not (RAIZ / "src").exists():
    RAIZ = Path.cwd()

os.chdir(RAIZ)
print("Proyecto:", RAIZ)
assert (RAIZ / "src" / "main.py").exists(), "No se encontró src/main.py"
"""
    ),
    codigo(
        r"""
# En Colab instala las dependencias. En local puede omitirlo si ya ejecutó
# pip install -r requirements.txt
!pip install -q -r requirements.txt
"""
    ),

    # ------------------------------------------------------------------
    # 5. CLAVE
    # ------------------------------------------------------------------
    md(
        r"""
## 5. Paso 0b · Clave de OpenRouter

La clave se lee del entorno, de los secretos de Colab (`OPENROUTER_API_KEY`) o se pide
con `getpass`. **No está escrita en el cuaderno ni en el repositorio.**

Si no hay clave, el cuaderno sigue funcionando: solo se omiten las llamadas al LLM.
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
    # 6. CORPUS
    # ------------------------------------------------------------------
    md(
        r"""
## 6. Paso 1 · Cargar el corpus documental

El corpus vive en `data/documentos_fuente/`. Tiene **seis documentos**: cinco PDF y un
DOCX de preguntas frecuentes guardado con extensión `.md`. El cargador detecta el
formato por los **bytes de cabecera**, no por la extensión, y conserva la página o la
sección para poder citar.

**Qué debe observar en la salida:** 6 archivos, 2 formatos, 38 páginas de PDF,
68 unidades de texto y 74.163 caracteres.
"""
    ),
    codigo(
        r"""
import json

from src.carga_documentos import cargar_documentos, resumen_corpus

documentos = cargar_documentos()
resumen = resumen_corpus(documentos)
print(json.dumps(resumen, ensure_ascii=False, indent=2))
print("\nDocumentos cargados:", len(documentos))
"""
    ),
    md(
        r"""
La tabla siguiente se genera a partir de `resultados/ingesta.json` y muestra cuánto
aporta cada documento. Es útil para explicar por qué el Estatuto es la fuente
principal de reglas y por qué la malla curricular solo aporta una página.
"""
    ),
    codigo(
        r"""
from pathlib import Path
from IPython.display import Image, display

figura = Path("resultados/figuras/fig_corpus.png")
if not figura.exists():
    import subprocess, sys
    subprocess.run([sys.executable, "scripts/figura_arquitectura.py"], check=True)
display(Image(filename=str(figura)))
"""
    ),

    # ------------------------------------------------------------------
    # 7. FRAGMENTACIÓN
    # ------------------------------------------------------------------
    md(
        r"""
## 7. Paso 2 · Fragmentar los documentos

Un modelo de embeddings no recibe documentos completos: recibe **fragmentos**. Se
comparan dos tamaños para mostrar la parametrización:

- **400/60** (configuraciones R0 y R2): fragmentos grandes, más contexto por bloque.
- **200/30** (configuración R1): fragmentos pequeños, más precisión factual.

El segundo número es el **solapamiento**: 15 % del tamaño, para no cortar una idea en
la frontera entre dos fragmentos. La tabla muestra los fragmentos efectivos, no los
nominales: **80** y **126**.
"""
    ),
    codigo(
        r"""
from src.procesamiento_texto import estadisticas_fragmentos, fragmentar_documentos

for max_tokens, overlap in [(400, 60), (200, 30)]:
    fragmentos = fragmentar_documentos(documentos, max_tokens=max_tokens, overlap=overlap)
    est = estadisticas_fragmentos(fragmentos)
    print(
        f"{max_tokens}/{overlap}: {est['fragmentos']} fragmentos · "
        f"mediana {est['tokens_mediana']} tokens · máx {est['tokens_max']} · "
        f"localizadores únicos {est['localizadores_unicos']}"
    )
"""
    ),
    md(
        r"""
**Para defender:** el tamaño del fragmento es una decisión de diseño, no un detalle.
Con 400 tokens se conserva el contexto de un artículo; con 200 se gana precisión pero
se corre el riesgo de partir una norma en dos. Por eso el sistema deja el parámetro
en `src/config.py` y lo documenta.
"""
    ),

    # ------------------------------------------------------------------
    # 8. ÍNDICE
    # ------------------------------------------------------------------
    md(
        r"""
## 8. Paso 3 · Construir el índice vectorial

Cada fragmento se convierte en un vector con
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, un modelo multilingüe
que representa bien el español. Los vectores se guardan en un índice **FAISS** para
buscar por similitud coseno.

- **R0 y R1** usan búsqueda densa.
- **R2** usa búsqueda híbrida: densa + léxica TF-IDF, fusionadas con *Reciprocal Rank
  Fusion* (RRF). Así se rescatan códigos, fechas y frases exactas que la semántica
  puede diluir.

La primera ejecución descarga el modelo y puede tardar unos minutos; después se
reutiliza la caché de `resultados/indices/`.
"""
    ),
    codigo(
        r"""
from src.config import CONFIGURACIONES
from src.recuperacion import Recuperador

for config_id in ["R0", "R1", "R2"]:
    recuperador = Recuperador(CONFIGURACIONES[config_id])
    meta = recuperador.indice.meta
    print(
        f"[{config_id}] {meta['fragmentos']} fragmentos · "
        f"{meta['dimension']} dimensiones · {meta['modelo_embeddings']}"
    )
"""
    ),

    # ------------------------------------------------------------------
    # 9. RECUPERACIÓN
    # ------------------------------------------------------------------
    md(
        r"""
## 9. Paso 4 · Recuperar fragmentos relevantes

Se hace la misma pregunta a las tres configuraciones. Observe que cada resultado trae
**archivo**, **localizador** (página o sección) y **puntaje**. En R2 el puntaje es una
fusión RRF y **no se compara** con la similitud coseno de R0/R1: son escalas distintas.

Pregunta de ejemplo: *¿Cuál es la nota mínima para aprobar una asignatura?*
"""
    ),
    codigo(
        r"""
PREGUNTA_RECUPERACION = "¿Cuál es la nota mínima para aprobar una asignatura?"

for config_id in ["R0", "R1", "R2"]:
    recuperador = Recuperador(CONFIGURACIONES[config_id])
    print(f"\n=== {config_id} ===")
    for resultado in recuperador.buscar(PREGUNTA_RECUPERACION, k=4):
        fragmento = resultado.fragmento
        print(
            f"[F{resultado.rank}] {fragmento['archivo']} · "
            f"{fragmento['localizador']} · score={resultado.score:.4f}"
        )
"""
    ),
    md(
        r"""
**Lectura:** si el fragmento correcto aparece en el top-4, el LLM tiene evidencia para
responder. Si no aparece, el sistema debe abstenerse. Esa es la conexión entre
recuperación y respuesta fundamentada.
"""
    ),

    # ------------------------------------------------------------------
    # 10. GENERACIÓN
    # ------------------------------------------------------------------
    md(
        r"""
## 10. Paso 5 · Generar una respuesta fundamentada

El pipeline completo hace tres cosas:

1. Recupera fragmentos y los numera `[F1]`, `[F2]`, …
2. Arma un contexto con archivo y localizador.
3. Pide al LLM una respuesta **solo** con ese contexto, con citas y con una frase de
   abstención si la evidencia no alcanza.

Si no hay clave, la celda lo informa y no falla.
"""
    ),
    codigo(
        r"""
from src.config import CONFIGURACIONES, validar_configuracion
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
    print("Sin clave: se omite la llamada al LLM. Ejecute la celda 5 para configurarla.")
"""
    ),
    md(
        r"""
**Para defender:** la respuesta no es "lo que el modelo cree", sino "lo que dicen los
fragmentos". Las citas permiten verificar cada afirmación. Cuando no hay evidencia, la
frase de abstención es una decisión del prompt, no un fallo.
"""
    ),

    # ------------------------------------------------------------------
    # 11. RESUMEN
    # ------------------------------------------------------------------
    md(
        r"""
## 11. Paso 6 · Resumen automático de normativa

La IA generativa también sirve para **resumir** un tema disperso. El prompt pide entre
5 y 8 viñetas, cada una con su fragmento `[F#]`, y una viñeta final `No cubierto:` si
falta un dato importante.

Sin clave, se usa un **resumen extractivo local**: toma la primera oración útil de
cada fragmento. Así la celda funciona incluso sin internet.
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
    # 12. REGLAS
    # ------------------------------------------------------------------
    md(
        r"""
## 12. Paso 7 · Sistema experto: reglas y umbrales

Las reglas son **declarativas** y viven en `data/reglas.json`. Cada regla tiene:

- `cuando`: disparadores que definen si la regla es pertinente.
- `requiere`: condiciones necesarias; si falta un hecho, la regla queda en
  `datos_faltantes`.
- `entonces` / `alternativa`: conclusión cuando se cumple o no.
- `fuente`: documento y localizador que la sustentan.

Los umbrales están en `data/parametros.json`, **todos con fuente**:

| Parámetro | Valor | Fuente |
|---|---|---|
| `academico.nota_minima` | 3.0 | Estatuto, Art. 30 |
| `academico.evaluaciones_minimas` | 3 | Estatuto, Art. 27 |
| `practica.creditos_profesionales_min` | 63 (77 % de 82) | Malla, prerrequisito C de Práctica |
| `cancelacion.minimo_creditos` | 10 | Estatuto, Art. 10 |
| `grado.pct_min` | 100 % | Estatuto, Art. 52 |

> **Política:** si un umbral no estuviera documentado, se dejaría en `null` y el motor
> marcaría la regla como `no_configurada`. Hoy no hay ningún `null`: cada valor está
> respaldado por el corpus.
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
    # 13. DEMO
    # ------------------------------------------------------------------
    md(
        r"""
## 13. Paso 8 · Motor de reglas sin API

Esta es la demostración más importante para la defensa: **ocho perfiles** se evalúan
con el mismo motor, sin clave y sin internet. Cada línea muestra la decisión y, si
aplica, la regla que pidió un dato o la que no pudo evaluarse.

Observe tres comportamientos honestos:

- `practica_sin_creditos` → la práctica **no** está habilitada.
- `practica_sin_desglose` → el motor **no supone** los créditos del componente
  profesional y pide el dato (`R-PRA-01`).
- `cancelacion_post50` → la cancelación **no** procede sin aprobación del Consejo y
  con menos de 10 créditos restantes.
"""
    ),
    codigo(
        r"""
from src.config import DIR_DATOS
from src.experto import cargar_perfiles, preparar_hechos

perfiles = cargar_perfiles()
juegos = [
    ("parametros.json (umbrales documentados)", DIR_DATOS / "parametros.json"),
    ("parametros_ejemplo.json (escenario más exigente)", DIR_DATOS / "parametros_ejemplo.json"),
]

for titulo, ruta in juegos:
    motor = construir_motor(parametros=ruta)
    print(f"\n=== {titulo} ===")
    print("Sin configurar:", parametros_pendientes(motor.parametros) or "ninguno")
    for nombre, datos in perfiles.items():
        resultado = motor.evaluar(preparar_hechos(datos["hechos"]))
        veredictos = [
            f"{r.conclusion['campo']}={r.conclusion['valor']}"
            for r in resultado.reglas
            if r.estado in {"aplicada", "alternativa"} and r.conclusion
        ]
        no_evaluables = [r.id for r in resultado.reglas if r.estado == "no_configurada"]
        sin_datos = [r.id for r in resultado.reglas if r.estado == "datos_faltantes"]
        linea = f"  {nombre:30} -> {', '.join(veredictos) or 'sin decisión'}"
        if no_evaluables:
            linea += f" · no evaluable: {', '.join(no_evaluables)}"
        if sin_datos and not veredictos:
            linea += f" · faltan datos: {', '.join(sin_datos)}"
        print(linea)
"""
    ),
    md(
        r"""
**Lo que demuestra:** el motor decide con hechos y umbrales; no con la creatividad del
LLM. Cambiar un umbral cambia la decisión sin tocar el código.
"""
    ),

    # ------------------------------------------------------------------
    # 14. TRAZABILIDAD
    # ------------------------------------------------------------------
    md(
        r"""
## 14. Paso 9 · Trazabilidad de una decisión

Para auditar una decisión, el motor guarda **cada condición** con su valor actual, el
valor esperado, el resultado y el origen (hecho o parámetro). Esta es la traza del
perfil `cancelacion_post50`.
"""
    ),
    codigo(
        r"""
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
    # 15. AGENTE SIN PERFIL
    # ------------------------------------------------------------------
    md(
        r"""
## 15. Paso 10 · El agente pide los datos que faltan

La pregunta es una decisión (`¿Puedo inscribir la práctica?`), pero no hay datos del
estudiante. El agente **no supone** hechos: dice qué necesita y ofrece la vía
documental. Este comportamiento es parte del diseño ético del sistema.
"""
    ),
    codigo(
        r"""
from src.agente import responder_agente

respuesta = responder_agente(
    "¿Puedo inscribir la práctica?",
    motor=construir_motor(),
    incluir_rag=False,
)
print("Modo:", respuesta.modo)
print(respuesta.respuesta)
"""
    ),

    # ------------------------------------------------------------------
    # 16. AGENTE CON PERFIL
    # ------------------------------------------------------------------
    md(
        r"""
## 16. Paso 11 · El agente decide con un perfil

Ahora el estudiante entrega sus datos. El motor de reglas decide; el agente redacta la
decisión con su base normativa. El perfil `practica_ok` tiene 70 de 82 créditos del
componente profesional (85,4 %), por encima de los 63 exigidos.
"""
    ),
    codigo(
        r"""
respuesta = responder_agente(
    "¿Puedo inscribir la práctica?",
    perfil=perfiles["practica_ok"]["hechos"],
    motor=motor_real,
    incluir_rag=False,
)
print("Modo:", respuesta.modo)
print(respuesta.respuesta)
print("\nParámetros pendientes:", respuesta.parametros_pendientes)
"""
    ),
    md(
        r"""
El perfil `practica_sin_desglose` ilustra la otra cara: el estudiante tiene 120 de 167
créditos, pero el sistema **no puede** aplicar la regla porque falta el desglose por
componente. El agente pide `creditos.profesionales_aprobados` en lugar de estimarlo.
"""
    ),
    codigo(
        r"""
respuesta = responder_agente(
    "¿Puedo inscribir la práctica?",
    perfil=perfiles["practica_sin_desglose"]["hechos"],
    motor=motor_real,
    incluir_rag=False,
)
print("Modo:", respuesta.modo)
print(respuesta.respuesta)
print("Datos faltantes:", respuesta.faltantes)
"""
    ),

    # ------------------------------------------------------------------
    # 17. PROCEDIMIENTO
    # ------------------------------------------------------------------
    md(
        r"""
## 17. Paso 12 · Procedimiento administrativo

Cuando la pregunta pide pasos o documentos, responde el **catálogo de procedimientos**
(`data/reglas.json` → `procedimientos`), con la fuente de cada paso. No hace falta
clave ni LLM.
"""
    ),
    codigo(
        r"""
respuesta = responder_agente(
    "¿Cómo hago la cancelación de una asignatura?",
    incluir_rag=False,
)
print("Modo:", respuesta.modo)
print(respuesta.respuesta)
"""
    ),

    # ------------------------------------------------------------------
    # 18. ARQUITECTURA VISUAL
    # ------------------------------------------------------------------
    md(
        r"""
## 18. Paso 13 · Arquitectura visual del agente

La siguiente figura sintetiza el recorrido completo y sirve como diapositiva de
apertura en la sustentación. Se regenera con
`python scripts/figura_arquitectura.py`.
"""
    ),
    codigo(
        r"""
import subprocess, sys
from pathlib import Path
from IPython.display import Image, display

ruta_figura = Path("resultados/figuras/fig_arquitectura.png")
if not ruta_figura.exists():
    subprocess.run([sys.executable, "scripts/figura_arquitectura.py"], check=True)
display(Image(filename=str(ruta_figura)))
print("Figura:", ruta_figura)
"""
    ),

    # ------------------------------------------------------------------
    # 19. EVALUACIÓN EXPERTA
    # ------------------------------------------------------------------
    md(
        r"""
## 19. Paso 14 · Evaluación del sistema experto

La evaluación es **offline** y reproducible: ocho perfiles × ocho reglas. El script
`scripts/evaluar_experto.py` escribe la tabla en
`resultados/evaluacion_experta.md` y el CSV correspondiente.

**Resultados de esta versión:** 8 reglas, 3 procedimientos, 8 perfiles, **0 umbrales
sin configurar** y **7 de 8 perfiles con al menos una decisión**. El octavo pide el
desglose de créditos, que es el comportamiento correcto.
"""
    ),
    codigo(
        r"""
import subprocess, sys
from pathlib import Path
from IPython.display import Markdown, display

subprocess.run([sys.executable, "scripts/evaluar_experto.py"], check=True)
ruta = Path("resultados/evaluacion_experta.md")
display(Markdown(ruta.read_text(encoding="utf-8")))
"""
    ),
    md(
        r"""
**Cómo leer la tabla:** una fila sin decisión no es un error. `practica_sin_desglose`
no trae `creditos.profesionales_aprobados`; el motor lo reporta como
`datos_faltantes` y el agente pide el dato. Esa abstención es una garantía, no una
debilidad.
"""
    ),

    # ------------------------------------------------------------------
    # 20. PRUEBAS
    # ------------------------------------------------------------------
    md(
        r"""
## 20. Paso 15 · Pruebas automáticas

Las pruebas cubren el motor de reglas, los operadores, los datos faltantes, el
encadenamiento, los conflictos de prioridad y las reglas institucionales reales.
**No usan API ni red.**
"""
    ),
    codigo(
        r"""
import subprocess, sys

resultado = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-q"],
    capture_output=True,
    text=True,
)
print(resultado.stderr or resultado.stdout)
print("Código de salida:", resultado.returncode)
assert resultado.returncode == 0, "Fallaron las pruebas"
"""
    ),
    md(
        r"""
**Resultado esperado:** `Ran 29 tests ... OK`. Si alguna prueba falla, el cuaderno se
detiene en la aserción y no continúa como si todo estuviera bien.
"""
    ),

    # ------------------------------------------------------------------
    # 21. PARAMETRIZACIÓN
    # ------------------------------------------------------------------
    md(
        r"""
## 21. Paso 16 · Parametrización

El sistema es parametrizable en dos niveles:

1. **RAG:** tamaño de fragmento, solapamiento, `k`, tipo de recuperación y modelo.
2. **Sistema experto:** umbrales en `data/parametros.json`.

El escenario `data/parametros_ejemplo.json` **no es institucional**: sube el requisito
de práctica a 74 créditos del componente profesional (90 % de 82) para demostrar que
la decisión cambia sin tocar el código. El perfil `practica_ok` pasa de habilitado a
no habilitado.
"""
    ),
    codigo(
        r"""
motor_estricto = construir_motor(parametros=DIR_DATOS / "parametros_ejemplo.json")
for nombre in ["practica_ok", "practica_sin_creditos", "grado_ok"]:
    resultado = motor_estricto.evaluar(preparar_hechos(perfiles[nombre]["hechos"]))
    decisiones = [
        f"{r.conclusion['campo']}={r.conclusion['valor']}"
        for r in resultado.reglas
        if r.estado in {"aplicada", "alternativa"} and r.conclusion
    ]
    print(f"{nombre:24} -> {', '.join(decisiones) or 'sin decisión'}")
"""
    ),

    # ------------------------------------------------------------------
    # 22. RESULTADOS
    # ------------------------------------------------------------------
    md(
        r"""
## 22. Resultados, límites y decisiones de diseño

### Lo que quedó demostrado

- **RAG:** el corpus se carga, se fragmenta, se indexa y se recupera con archivo y
  localizador verificables.
- **Generación fundamentada:** el LLM responde solo con los fragmentos y cita `[F#]`;
  si no hay evidencia, se abstiene.
- **Sistema experto:** decide con reglas trazables, resuelve conflictos por prioridad y
  **no inventa** umbrales ni datos.
- **Agente:** enruta entre decisión, procedimiento y consulta documental.
- **IA generativa:** redacta respuestas naturales y resume normativa.

### Resultados cuantitativos de esta versión

| Indicador | Valor |
|---|---|
| Documentos del corpus | 6 (5 PDF + 1 DOCX) |
| Páginas de PDF procesadas | 38 |
| Unidades de texto | 68 |
| Caracteres extraídos | 74.163 |
| Fragmentos 400/60 | 80 |
| Fragmentos 200/30 | 126 |
| Reglas institucionales | 8 |
| Procedimientos administrativos | 3 |
| Perfiles de evaluación | 8 |
| Umbrales sin configurar | 0 |
| Perfiles con decisión | 7 de 8 |
| Pruebas automáticas | 29 |

### Límites honestos

1. **El perfil debe traer el desglose de créditos por componente.** Si solo informa
   créditos totales, `R-PRA-01` queda en `datos_faltantes`; el agente pide el dato.
2. **El corpus es finito.** Si una pregunta exige un documento que no está en
   `data/documentos_fuente`, el agente debe abstenerse.
3. **El LLM puede variar entre corridas** aunque la temperatura sea 0.
4. **La recuperación híbrida no siempre gana:** en preguntas puramente conceptuales
   puede introducir ruido léxico. Por eso se ofrecen R0, R1 y R2.
5. **El agente no reemplaza a la Secretaría.** Decide con las reglas y fuentes
   disponibles; los casos excepcionales requieren revisión humana.
6. **La clave API no se incluye.** El repositorio trae `.env.example`; cada usuario
   configura la suya.

### Decisiones de diseño que conviene defender

- Los umbrales **no se codifican**: viven en JSON y citan su fuente.
- El LLM **no decide**: solo redacta y cita.
- Si falta un dato, el sistema **se abstiene** y lo dice.
- La evaluación del sistema experto es **offline y reproducible**.
"""
    ),

    # ------------------------------------------------------------------
    # 23. CIERRE
    # ------------------------------------------------------------------
    md(
        r"""
## 23. Cierre y guion de defensa

### Tres preguntas para explicar cualquier decisión

1. **¿Qué fuente lo dice?** → `fuente.archivo` y `fuente.localizador` de la regla.
2. **¿Qué regla lo decide?** → `id` de la regla y su traza de condiciones.
3. **¿Qué dato falta?** → `datos_faltantes` o `no_configurada`.

### Guion corto (5 minutos)

1. **Problema:** la información académica está dispersa en reglamentos y formatos.
2. **Solución:** agente con tres rutas (reglas, procedimientos, RAG).
3. **RAG:** corpus → fragmentos → índice FAISS → recuperación → LLM con citas.
4. **Sistema experto:** reglas declarativas, umbrales documentados, traza completa.
5. **Demostración:** `python -m src.main demo` y el perfil `practica_ok`.
6. **Honestidad:** si falta un dato o una norma, el sistema se abstiene.
7. **Cierre:** el agente ayuda a encontrar y aplicar la norma, no reemplaza a la
   Secretaría.

### Frase de cierre

> "El agente no inventa la norma: la encuentra, la cita y, cuando no puede decidir,
> lo dice."
"""
    ),

    # ------------------------------------------------------------------
    # 24. REFERENCIAS
    # ------------------------------------------------------------------
    md(
        r"""
## 24. Referencias y estructura del repositorio

### Documentos del corpus

- `estatuto_estudiantil.pdf` — Estatuto estudiantil (Arts. 9, 10, 27, 30, 52).
- `MallaCurricularAcuerdo05del2023.pdf` — Malla curricular, prerrequisito C de Práctica.
- `calendario-academico-pregrado.pdf` — Calendario académico.
- `InstructivoMatriula.pdf` — Instructivo de matrícula.
- `programa_admon_sistemas..pdf` — Documento del programa.
- `faq_estudiantil.md` — Preguntas frecuentes (DOCX con extensión `.md`).

### Estructura

```
asi_agenteFinal/
├── Agente_ASI_Final.ipynb      # este cuaderno
├── README.md                   # guía de instalación y uso
├── requirements.txt
├── .env.example
├── data/
│   ├── documentos_fuente/      # corpus (6 documentos)
│   ├── reglas.json             # 8 reglas + 3 procedimientos
│   ├── parametros.json         # umbrales documentados
│   ├── parametros_ejemplo.json # escenario de parametrización (no institucional)
│   └── perfiles_ejemplo.json   # 8 perfiles de demostración
├── src/
│   ├── carga_documentos.py
│   ├── procesamiento_texto.py
│   ├── embeddings.py
│   ├── base_vectorial.py
│   ├── recuperacion.py
│   ├── generacion_respuestas.py
│   ├── agente.py
│   ├── config.py
│   ├── main.py
│   └── experto/
│       ├── motor.py
│       └── reglas.py
├── tests/
├── scripts/
│   ├── crear_notebook_final.py
│   ├── evaluar_experto.py
│   ├── figura_arquitectura.py
│   └── generar_informe_docx.py
├── informe/
│   └── Informe_Agente_ASI.md/.docx/.pdf
└── resultados/
    ├── ingesta.json
    ├── evaluacion_experta.md/.csv
    └── figuras/
```

### Reproducibilidad

```bash
python -m src.main ingesta                 # resumen del corpus
python -m src.main indexar                 # índice de R2
python -m src.main demo                    # sistema experto, sin API
python scripts/evaluar_experto.py          # tabla de evaluación
python scripts/figura_arquitectura.py      # figuras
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
