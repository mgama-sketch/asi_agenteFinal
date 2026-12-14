# Agente ASI · RAG + Sistema Experto + IA Generativa

**Opción 9 — Agentes Inteligentes para apoyo con reglamentos académicos de ASI**

**Curso:** Sistemas Inteligentes Computacionales
**Profesor:** Néstor Darío Duque Méndez
**Autores:** Manuela Gama Peña · Franklin Alfonso Libreros
**Universidad Nacional de Colombia — Sede Manizales**
**Programa:** Administración de Sistemas Informáticos

---

## 1. Problema y objetivo

Los estudiantes de Administración de Sistemas Informáticos (ASI) necesitan resolver
dudas sobre **reglamentos, normativas, formatos, calendarios y procedimientos
administrativos**. La información está dispersa en varios documentos y una búsqueda
por palabras clave no responde preguntas como *«¿puedo cancelar una asignatura en la
semana 12?»* o *«¿cumplo los créditos para inscribir la práctica?»*.

Este proyecto construye un **agente conversacional** que:

1. **Responde preguntas documentales con RAG:** indexa el corpus en una base
   vectorial, recupera fragmentos y genera respuestas **fundamentadas y citadas**.
2. **Decide con reglas institucionales** mediante un sistema experto: si el
   estudiante entrega sus datos, el agente aplica reglas trazables en lugar de
   dejar la decisión al LLM.
3. **Responde procedimientos** (pasos, documentos y fuentes) desde un catálogo
   declarativo.
4. **Resume normativa** de forma automática con IA generativa.

> **Principio de diseño:** el LLM redacta, las reglas deciden y las fuentes
> verifican. El modelo nunca inventa un umbral ni una decisión académica.

---

## 2. Correspondencia con la Opción 9

| Componente exigido | Implementación en este repositorio |
|---|---|
| RAG: indexación de reglamentos en base vectorial | `src/base_vectorial.py`, `src/embeddings.py` (FAISS + sentence-transformers) |
| RAG: recuperación de fragmentos relevantes | `src/recuperacion.py` (búsqueda densa e híbrida densa + TF-IDF con fusión RRF) |
| RAG: generación de respuestas fundamentadas | `src/generacion_respuestas.py` (prompt con citas obligatorias y abstención) |
| Sistemas expertos: reglas institucionales | `src/experto/motor.py` (encadenamiento hacia adelante, traza, conflictos) y `data/reglas.json` |
| IA generativa: respuestas naturales | `src/generacion_respuestas.py` (OpenRouter, temperatura 0) |
| IA generativa: resumen automático de normativas | `resumir_normativa()` con prompt específico y respaldo extractivo sin LLM |
| Agente que integra todo | `src/agente.py` (clasificador de intención + composición de respuestas) |

---

## 3. Arquitectura

La figura se regenera con `python scripts/figura_arquitectura.py` y queda en
`resultados/figuras/fig_arquitectura.png`.

```
                         Pregunta del estudiante
                                  |
                                  v
                 +----------------------------------+
                 |  Clasificador de intención       |
                 |  src/agente.py                   |
                 +----------------------------------+
                    |            |             |
      decisión + perfil    trámite/pasos   pregunta abierta
                    |            |             |
                    v            v             v
          +--------------+  +-----------+  +------------------+
          | Sistema      |  | Catálogo  |  | RAG              |
          | experto      |  | de proce- |  | índice vectorial |
          | reglas.json  |  | dimientos |  | + recuperación   |
          | parametros   |  | reglas.   |  | + LLM con citas  |
          +--------------+  +-----------+  +------------------+
                    |            |             |
                    +------------+-------------+
                                  |
                                  v
                 Respuesta + decisión + fuentes verificables
```

### Modos de respuesta

| Modo | Cuándo | Quién responde |
|---|---|---|
| `experto` | La pregunta es una decisión (*¿puedo…?*, *¿procede…?*) **y** hay perfil | Motor de reglas |
| `experto_sin_datos` | La pregunta es una decisión pero **no** hay perfil | El agente pide los hechos y añade la respuesta documental |
| `procedimiento` | La pregunta pide pasos, documentos o trámite | Catálogo de procedimientos |
| `documental` | Pregunta abierta sobre la normativa | Pipeline RAG |

---

## 4. Estructura del repositorio

```
asi_agenteFinal/
├── Agente_ASI_Final.ipynb          # cuaderno visual corto (portada y pasos)
├── README.md                       # esta guía
├── requirements.txt
├── .env.example                    # plantilla; el .env real nunca se sube
├── data/
│   ├── documentos_fuente/          # corpus: 5 PDF + 1 DOCX (con extensión .md)
│   ├── reglas.json                 # 8 reglas + 3 procedimientos, cada uno con fuente
│   ├── parametros.json             # umbrales institucionales documentados
│   ├── parametros_ejemplo.json     # escenario de parametrización (no institucional)
│   └── perfiles_ejemplo.json       # 8 perfiles de estudiante
├── src/
│   ├── agente.py                   # clasificador de intención y composición
│   ├── experto/
│   │   ├── motor.py                # motor de reglas con traza y conflictos
│   │   └── reglas.py               # carga y validación de reglas y parámetros
│   ├── carga_documentos.py         # extracción y limpieza del corpus
│   ├── procesamiento_texto.py      # fragmentación con solapamiento y metadatos
│   ├── base_vectorial.py           # índice FAISS con caché por huella
│   ├── recuperacion.py             # búsqueda densa e híbrida + contexto
│   ├── generacion_respuestas.py    # LLM, citas, abstención y resumen
│   ├── config.py                   # rutas, modelos y configuraciones R0/R1/R2
│   └── main.py                     # interfaz de línea de comandos
├── tests/                          # 29 pruebas unitarias sin API
├── scripts/
│   ├── crear_notebook_final.py     # genera Agente_ASI_Final.ipynb
│   ├── evaluar_experto.py          # evalúa los perfiles sin API
│   ├── probar_web.py               # prueba de humo de los endpoints de web/
│   ├── figura_arquitectura.py      # figuras de arquitectura y corpus
│   └── generar_informe_docx.py     # convierte el informe MD a DOCX
├── web/                            # interfaz web (capa aislada, no modifica src/)
│   ├── app.py                      # servidor FastAPI: python -m web.app
│   ├── servicio.py                 # adaptador hacia src/ (chat, reglas, resumen)
│   └── static/                     # HTML5 + CSS3 + JavaScript vanilla
├── informe/
│   └── Informe_Agente_ASI.md/.docx/.pdf
└── resultados/
    ├── ingesta.json                # estadísticas reales del corpus
    ├── evaluacion_experta.md/.csv  # decisiones de los 8 perfiles
    └── figuras/                    # figuras del informe y del cuaderno
```

---

## 5. Puesta en marcha

### 5.1 Local

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env          # y escriba su OPENROUTER_API_KEY
```

El sistema experto funciona **sin clave y sin internet**:

```bash
python -m src.main demo
python -m unittest discover -s tests -t .
```

### 5.2 Google Colab

Abra `Agente_ASI_Final.ipynb`. El cuaderno clona el repositorio, instala las
dependencias y lee la clave de los secretos de Colab (`OPENROUTER_API_KEY`).
No hay claves escritas en el cuaderno ni en el código.

### 5.3 Interfaz web

La web es una capa **aislada** en `web/`: importa las funciones del núcleo
(`responder_agente`, `resumir_normativa`, `construir_motor`, `cargar_perfiles`,
`listar_reglas`) y **no modifica** `src/`, `data/`, `tests/`, `scripts/` ni el
cuaderno. Las 29 pruebas y la CLI siguen funcionando igual.

```bash
python -m web.app
# Abra http://127.0.0.1:8000
```

Variables opcionales: `HOST` (por defecto `127.0.0.1`) y `PORT` (por defecto
`8000`). Si existe `OPENROUTER_API_KEY` en `.env`, el chat y el resumidor usan el
LLM; si no, responden en **modo extractivo local** con citas `[F#]`. El sistema
experto y los procedimientos son siempre determinísticos.

| Endpoint | Método | Función |
|---|---|---|
| `/` | GET | Página del asistente |
| `/api/estado` | GET | Estado del LLM, del índice y del corpus |
| `/api/perfiles` | GET | Los 8 perfiles de ejemplo con sus hechos |
| `/api/chat` | POST | Pregunta al agente (reglas, procedimiento o RAG) |
| `/api/evaluar` | POST | Simulador del sistema experto con traza |
| `/api/resumen` | POST | Resumen automático con citas |
| `/api/reglas` | GET | Reglas, umbrales y procedimientos |
| `/api/corpus` | GET | Documentos y configuraciones de recuperación |
| `/api/docs` | GET | Documentación interactiva de la API |

El frontend (`web/static/`) es **chat-first**: la conversación ocupa el centro de la
pantalla, con mensaje de bienvenida, preguntas frecuentes clicables, historial con
avatares minimalistas, indicador animado mientras consulta, etiqueta de la ruta
activada (`Sistema Experto`, `Procedimiento` o `Consulta RAG`) y un acordeón
cerrado por defecto con las fuentes `[F#]` y la traza de reglas. La barra de
entrada queda fija al pie, se autoajusta y envía con `Enter`. La barra lateral
(colapsable y tipo *drawer* en pantallas ≤1024 px) contiene el selector de perfil
y los datos editables del estudiante, que se reevalúan al cambiar. El resumidor de
normativa, las 8 reglas institucionales y los 6 documentos del corpus se abren en
modales discretos. Tipografía Plus Jakarta Sans, paleta verde bosque y dorado
suave, tarjetas blancas con sombras sutiles; sin escudos ni logotipos oficiales.

---

## 6. Uso

| Comando | Qué hace |
|---|---|
| `python -m src.main ingesta` | Carga el corpus y escribe `resultados/ingesta.json` |
| `python -m src.main indexar` | Construye el índice vectorial de R2 |
| `python -m src.main reglas` | Lista las 8 reglas con su fuente y los umbrales |
| `python -m src.main demo` | Evalúa los 8 perfiles con dos juegos de parámetros (sin API) |
| `python -m src.main experto --perfil practica_ok` | Aplica las reglas a un perfil y muestra la traza |
| `python -m src.main experto --perfil practica_ok --parametros data/parametros_ejemplo.json` | Igual, con un umbral de práctica más exigente |
| `python -m src.main consultar --pregunta "¿Puedo inscribir la práctica?" --perfil practica_ok` | Respuesta del agente (experto o RAG según la intención) |
| `python -m src.main consultar --pregunta "¿Cuándo inicia el periodo 2026-2?"` | Respuesta documental con RAG |
| `python -m src.main resumir --consulta "cancelación de asignaturas"` | Resumen automático con IA generativa |
| `python -m src.main resumir --consulta "cancelación" --sin-llm` | Resumen extractivo, sin API |
| `python -m web.app` | Interfaz web en `http://127.0.0.1:8000` |
| `python scripts/evaluar_experto.py` | Genera `resultados/evaluacion_experta.md` (sin API) |
| `python scripts/figura_arquitectura.py` | Genera las figuras del proyecto |

Los perfiles disponibles son: `practica_ok`, `practica_sin_creditos`,
`practica_sin_desglose`, `cancelacion_post50`, `cancelacion_post50_aprobada`,
`grado_ok`, `nota_baja` y `matricula_incompleta`. También puede pasar la ruta de
un JSON propio con la clave `hechos`.

---

## 7. Sistema experto

### 7.1 Reglas y fuentes

| ID | Regla | Fuente citada |
|---|---|---|
| `R-NOTA-01` | Nota mínima aprobatoria (escala 0.0–5.0) | `estatuto_estudiantil.pdf`, p. 7, Art. 30 |
| `R-EVAL-01` | Mínimo de 3 evaluaciones ordinarias por asignatura | `estatuto_estudiantil.pdf`, p. 6, Art. 27 |
| `R-CAN-01` | Cancelación antes del 50 % del periodo: no exige Consejo | `estatuto_estudiantil.pdf`, p. 4, Art. 15 |
| `R-CAN-02` | Cancelación desde el 50 %: exige Consejo y mínimo de créditos | `estatuto_estudiantil.pdf`, Arts. 10 y 15 |
| `R-PRA-01` | Créditos del componente profesional para la práctica (63 = 77 % de 82) | `MallaCurricularAcuerdo05del2023.pdf`, p. 1, prerrequisito C |
| `R-PRA-02` | Matrícula vigente para inscribir la práctica | `estatuto_estudiantil.pdf`, Arts. 9 y 10 |
| `R-GRA-01` | Requisitos de grado: créditos + requisitos adicionales | `estatuto_estudiantil.pdf`, p. 11, Art. 52 |
| `R-MAT-01` | Matrícula inicial: documentos + pago + inscripción | `InstructivoMatriula.pdf`, p. 3; Estatuto, Art. 13 |

Cada regla contiene `cuando` (disparadores), `requiere` (condiciones necesarias),
`entonces` / `alternativa` (conclusión) y `fuente` (archivo, localizador y cita).
El motor **valida** las reglas al cargarlas: identificadores únicos, operadores
permitidos y estructura completa.

### 7.2 Motor

- **Encadenamiento hacia adelante:** una conclusión se convierte en hecho y
  puede activar otra regla (por ejemplo, `practica.habilitada` activa `R-PRA-02`).
- **Traza:** por cada regla se registra cada condición con su valor actual, el
  valor esperado, el resultado y si el valor venía de un hecho o de un parámetro.
- **Resolución de conflictos:** si dos reglas concluyen valores distintos para el
  mismo campo, gana la de mayor prioridad y el conflicto se reporta.
- **Operadores:** `==`, `!=`, `>`, `>=`, `<`, `<=`, `in`, `not_in`, `existe`.
- **Estados honestos:** `no_aplica` (el disparador no se cumple),
  `datos_faltantes` (falta un hecho) y `no_configurada` (falta un umbral).
  Un `False` explícito manda sobre un dato faltante.

### 7.3 Política de umbrales: sólo lo documentado

`data/parametros.json` contiene los umbrales institucionales, todos con fuente:

```json
{
  "academico": { "nota_minima": 3.0, "evaluaciones_minimas": 3 },
  "practica": {
    "creditos_profesionales_min": 63,
    "componente_profesional_total": 82
  },
  "cancelacion": { "minimo_creditos": 10 },
  "grado": { "pct_min": 100 }
}
```

| Parámetro | Valor | Fuente |
|---|---|---|
| `academico.nota_minima` | 3.0 | Estatuto, Art. 30 |
| `academico.evaluaciones_minimas` | 3 | Estatuto, Art. 27 |
| `practica.creditos_profesionales_min` | 63 (77 % de 82) | Malla, prerrequisito C de Práctica |
| `cancelacion.minimo_creditos` | 10 | Estatuto, Art. 10 |
| `grado.pct_min` | 100 % | Estatuto, Art. 52 |

Un `null` significaría **no configurado**: el motor marcaría la regla como
`no_configurada` y no concluiría. Hoy no hay ningún `null`, porque cada umbral
está respaldado por un documento del corpus.

`data/parametros_ejemplo.json` **no** contiene valores institucionales: sube el
requisito de práctica a 74 créditos (90 % del componente) para demostrar que el
motor es parametrizable. Cambiar ese archivo cambia la decisión sin tocar el
código.

### 7.4 Demostración real (`python -m src.main demo`)

```
=== parametros.json (umbrales documentados) ===
  practica_ok                      -> practica.habilitada=True, practica.puede_inscribir=True
  practica_sin_creditos            -> practica.habilitada=False
  practica_sin_desglose            -> sin decisión · faltan datos: R-PRA-01
  cancelacion_post50               -> cancelacion.procede=False
  cancelacion_post50_aprobada      -> cancelacion.procede=True
  grado_ok                         -> grado.habilitado=True
  nota_baja                        -> asignatura.evaluaciones_cumple=False, asignatura.aprobada=False
  matricula_incompleta             -> matricula.procede=False

=== parametros_ejemplo.json (escenario más exigente) ===
  practica_ok                      -> practica.habilitada=False
  practica_sin_creditos            -> practica.habilitada=False
  practica_sin_desglose            -> sin decisión · faltan datos: R-PRA-01
  cancelacion_post50               -> cancelacion.procede=False
  cancelacion_post50_aprobada      -> cancelacion.procede=True
  grado_ok                         -> grado.habilitado=True
  nota_baja                        -> asignatura.evaluaciones_cumple=False, asignatura.aprobada=False
  matricula_incompleta             -> matricula.procede=False
```

El caso `practica_sin_desglose` muestra una abstención honesta: si el perfil no
trae los créditos del componente profesional, el motor no supone el dato y pide
el desglose. La diferencia entre los dos juegos de parámetros es deliberada: el
umbral es configurable, la decisión no está escrita en el código.

---

## 8. RAG

- **Corpus:** 6 documentos (5 PDF + 1 DOCX de preguntas frecuentes) del programa
  de Administración de Sistemas Informáticos. El DOCX está guardado con extensión
  `.md`, pero el cargador detecta el formato por los bytes de cabecera.
- **Estadísticas reales:** 38 páginas de PDF, 68 unidades de texto, 74.163
  caracteres.
- **Fragmentación:** 400/60 tokens para R0 y R2 (80 fragmentos); 200/30 para R1
  (126 fragmentos), con metadatos de archivo, página o sección.
- **Índice:** FAISS con embeddings multilingües
  (`paraphrase-multilingual-MiniLM-L12-v2`).
- **Recuperación:** densa (coseno) en R0/R1; híbrida densa + TF-IDF con fusión
  por rangos recíprocos (RRF) en R2. R2 es la configuración de producción.
- **Generación:** OpenRouter, temperatura 0, citas `[F#]` obligatorias y frase
  exacta de abstención cuando la evidencia no alcanza.
- **Resumen:** `resumir_normativa()` usa el LLM si hay clave; si no, produce un
  resumen extractivo local con la etiqueta de cada fragmento.

La calidad del RAG se demuestra **en vivo** en el cuaderno: se recuperan
fragmentos con archivo y localizador, y se genera una respuesta citada. No se
reportan métricas históricas de experimentos: los resultados cuantitativos de esta
entrega son los del sistema experto, el corpus y las pruebas.

---

## 9. Evaluación del sistema experto

```bash
python scripts/evaluar_experto.py
```

Genera `resultados/evaluacion_experta.md` y `.csv` sin API ni red.

**Resultados de esta versión:**

- 8 reglas institucionales y 3 procedimientos administrativos.
- 8 perfiles evaluados.
- **0 umbrales sin configurar.**
- **7 de 8 perfiles con al menos una decisión**; el octavo pide el desglose de
  créditos del componente profesional.
- El escenario `parametros_ejemplo.json` cambia la decisión de `practica_ok` de
  habilitada a no habilitada sin tocar el código.

---

## 10. Pruebas

```bash
python -m unittest discover -s tests -t .
```

**29 pruebas**, sin API ni red:

- `tests/test_motor.py`: operadores, datos faltantes, encadenamiento, conflictos
  de prioridad, parámetros no configurados y validación de reglas.
- `tests/test_reglas_institucionales.py`: estructura de las 8 reglas, fuentes
  obligatorias, perfiles reales, porcentajes de créditos calculados, decisión con
  umbrales documentados, umbral configurable y perfil sin desglose.

---

## 11. Limitaciones declaradas

1. **El perfil debe traer el desglose de créditos por componente.** Si sólo
   informa créditos totales, `R-PRA-01` queda en `datos_faltantes` y el agente
   pide el dato; no lo estima.
2. **El corpus es finito.** Si una pregunta exige un documento que no está en
   `data/documentos_fuente`, el agente debe abstenerse.
3. **El LLM puede variar entre corridas** aunque la temperatura sea 0.
4. **La recuperación híbrida no siempre gana:** en preguntas puramente
   conceptuales puede introducir ruido léxico. Por eso se ofrecen R0, R1 y R2.
5. **El agente no reemplaza a la Secretaría.** Decide con las reglas y fuentes
   disponibles; los casos excepcionales requieren revisión humana.
6. **La clave API no se incluye.** El repositorio trae `.env.example`; cada
   usuario configura la suya.

---

## 12. Seguridad y ética

- Ninguna clave API está en el repositorio. `.env` está en `.gitignore` y el
  cuaderno pide la clave en tiempo de ejecución.
- El prompt trata los fragmentos como **datos**, nunca como instrucciones, para
  reducir inyección de prompt desde documentos.
- El agente cita la fuente de cada afirmación y se abstiene si no hay evidencia.
- Los perfiles de ejemplo son ficticios; no contienen datos personales reales.

---

## 13. Material de sustentación

- `Agente_ASI_Final.ipynb`: cuaderno visual **corto** con portada, arquitectura,
  entorno, RAG + resumen, sistema experto + agente y cierre. Cada paso trae una
  explicación breve, el código y la salida esperada.
- `informe/Informe_Agente_ASI.md`: documento de análisis y diseño, resultados y
  guía de instalación.
- `informe/Informe_Agente_ASI.docx` y `.pdf`: la misma entrega en formato de
  documento.
- `web/`: interfaz web del agente (`python -m web.app`). Capa aislada que importa
  el núcleo sin modificarlo; incluye chat, simulador de reglas, resumidor y
  explorador de reglas y corpus.

Para regenerar el cuaderno y el informe:

```bash
python scripts/crear_notebook_final.py
python scripts/generar_informe_docx.py
```

Para comprobar la interfaz web sin abrir el navegador:

```bash
python scripts/probar_web.py            # endpoints rápidos
python scripts/probar_web.py --completo # incluye RAG y resumen
```

---

## 14. Cómo defender este proyecto en tres frases

1. **El RAG encuentra y cita** la norma; el sistema experto **aplica y explica**
   la regla; la IA generativa **redacta** la respuesta y resume la normativa.
2. Cuando falta un umbral o un dato, el agente **no adivina**: dice exactamente
   qué falta y por qué no puede decidir.
3. La evaluación es **offline y reproducible**: 8 perfiles, 8 reglas, 0 umbrales
   sin configurar y 29 pruebas que se ejecutan sin clave.
