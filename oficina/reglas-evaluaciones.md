# Reglas para subir evaluaciones a Moodle

Las siguen `operador-evaluaciones` y `operador-aulas`. Si algo no calza con estas reglas, se reporta en FALTA y no se improvisa.

## 1. Encontrar los archivos en SharePoint

Ruta: `Proyecto asignaturas 2026/Proyectos 2026/Asignaturas 2026/2026-<bloque>/<CÓDIGO>/05 Recursos aula final/<NN Semana N>/04 Evaluaciones/`

- Los bloques son `2026-1` a `2026-5`, y dentro de cada uno están las carpetas por código de asignatura (ESP01, GEN10, TIN13...).
- Si conoces el bloque, ve directo con `read_resource` a `file:///b!M0tooKfZf06mqskMtvoZATESNBqsUGVEuug7laON99lRdPF0ew6jSq4SZk32uO2r/Proyecto asignaturas 2026/Proyectos 2026/Asignaturas 2026/2026-<bloque>/<CÓDIGO>/05 Recursos aula final/<NN Semana N>/04 Evaluaciones`. Evita `sharepoint_search`, que devuelve mucho texto.
- Si no conoces el bloque, busca la carpeta con el código de la asignatura. Si aparece en más de uno, confirma cuál corresponde.
- En proyectos 2025 los archivos pueden estar en `08 Banco de preguntas (Evaluaciones e instrucciones)`.

## 2. Leer el nombre de los archivos

El número después del código identifica la evaluación y es su marca de reportería:

| Código en el archivo | Evaluación | Etiqueta en Moodle (ejemplo TIN13) |
|---|---|---|
| `.201` | Parcial 1 | `TIN13.201` |
| `.302` | Integradora 1 | `TIN13.302` |
| `.401` | Parcial 2 | `TIN13.401` |
| `.501` | Integradora 2 | `TIN13.501` |

- `CÓDIGO.501.xlsx`: banco de preguntas.
- `CÓDIGO.501_INS.docx`: instrucciones de la evaluación.
- `CÓDIGO.501_Rubrica.docx`: rúbrica.
- Si el archivo principal es un `.docx` con rúbrica y no un Excel, la evaluación puede ser una Tarea y no un Cuestionario. Si la actividad que ya existe en el aula es de otro tipo, repórtalo antes de cargar.

## 3. Banco de preguntas

Crea en el banco de preguntas del curso una categoría por evaluación, siempre con dos dígitos. Ejemplo para TIN13:

| Evaluación | Categoría |
|---|---|
| Explorando de la semana 1, 2... | `TIN13.Expl01`, `TIN13.Expl02`... |
| Formativa 1, 2... | `TIN13.Format01`, `TIN13.Format02`... |
| Integradora 1 y 2 | `TIN13.Integradora01`, `TIN13.Integradora02` |
| Parcial 1 y 2 | `TIN13.Parcial01`, `TIN13.Parcial02` |

Si la evaluación tiene partes con preguntas aleatorias, cada parte es una subcategoría de la evaluación: `TIN13.Integradora02.Parte01`, `TIN13.Integradora02.Parte02`...

Si encuentras una categoría mal escrita en el aula, no la renombres sin pedirlo: repórtala.

## 4. Configuración de la evaluación

- **Marca de reportería:** va en el campo **Etiquetas** de la actividad, con el código completo, por ejemplo `TIN13.501`. Si la plantilla trae solo `.501`, complétala.
- **Competencias** (sección Competencias del curso):
  - Integradora 1: las 2 primeras competencias.
  - Integradora 2: las 2 últimas competencias.
  - Recuperativa: todas las competencias.
- **Integradora 2:** además lleva, en Restricciones de acceso, la restricción de finalización de la actividad **Encuesta de asignatura** del mismo curso.

## 5. Pasar del maestro a dictación

Primero se sube en el aula maestra y después se importa a la dictación. Al importar, la restricción de la encuesta se pierde y aparece "actividad perdida": en la dictación hay que volver a configurarla con la **Encuesta de asignatura de ese mismo curso**, y confirmar que ya no diga "actividad perdida".

## 6. Antes de reportar

Vuelve a leer lo guardado y confirma: categorías y cantidad de preguntas, etiqueta, competencias y restricción. Inclúyelo en tu reporte.
