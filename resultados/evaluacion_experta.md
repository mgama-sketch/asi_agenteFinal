# Evaluación del sistema experto

- Reglas institucionales: **8**
- Procedimientos administrativos: **3**
- Perfiles evaluados: **8**
- Umbrales sin configurar: **0**
- Perfiles con al menos una decisión: **7 de 8**

## Umbrales vigentes (`data/parametros.json`)

| Parámetro | Valor | Fuente |
|---|---|---|
| `academico.nota_minima` | 3.0 | Estatuto, Art. 30 |
| `academico.evaluaciones_minimas` | 3 | Estatuto, Art. 27 |
| `practica.creditos_profesionales_min` | 63 (77 % de 82) | Malla, prerrequisito C |
| `cancelacion.minimo_creditos` | 10 | Estatuto, Art. 10 |
| `grado.pct_min` | 100 % | Estatuto, Art. 52 |

## Decisiones por perfil

| Perfil | Decisión | Reglas aplicadas | Datos faltantes |
|---|---|---|---|
| `practica_ok` | practica.habilitada=Sí; practica.puede_inscribir=Sí | 2/8 | — |
| `practica_sin_creditos` | practica.habilitada=No | 1/8 | — |
| `practica_sin_desglose` | sin decisión | 0/8 | R-PRA-01 |
| `cancelacion_post50` | cancelacion.procede=No | 1/8 | — |
| `cancelacion_post50_aprobada` | cancelacion.procede=Sí | 1/8 | — |
| `grado_ok` | grado.habilitado=Sí | 1/8 | — |
| `nota_baja` | asignatura.evaluaciones_cumple=No; asignatura.aprobada=No | 2/8 | — |
| `matricula_incompleta` | matricula.procede=No | 1/8 | — |

## Escenario de parametrización (`data/parametros_ejemplo.json`)

El mismo motor con un umbral de práctica más exigente (74 créditos, 90 %):

| Perfil | Decisión |
|---|---|
| `practica_ok` | practica.habilitada=No |
| `practica_sin_creditos` | practica.habilitada=No |
| `practica_sin_desglose` | sin decisión |
| `cancelacion_post50` | cancelacion.procede=No |
| `cancelacion_post50_aprobada` | cancelacion.procede=Sí |
| `grado_ok` | grado.habilitado=Sí |
| `nota_baja` | asignatura.evaluaciones_cumple=No; asignatura.aprobada=No |
| `matricula_incompleta` | matricula.procede=No |

## Lectura

El motor decide con hechos y umbrales documentados; cuando el perfil no
trae el desglose de créditos del componente profesional, la regla queda
en `datos_faltantes` y el agente pide el dato en lugar de suponerlo. El
escenario alterno demuestra que cambiar un parámetro cambia la decisión
sin tocar el código.
