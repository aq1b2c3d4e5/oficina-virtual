# Configuración de la oficina

No guardar aquí contraseñas, tokens ni API keys.

## Moodle
- URL: https://campus.escueladecomercio.cl
- Búsqueda de administración: https://campus.escueladecomercio.cl/admin/search.php
- API (web services): `herramientas/moodle.py`. El token está en la variable de entorno de usuario de Windows `MOODLE_TOKEN`, nunca en este archivo. Usuarios = RUT sin puntos ni guion; roles: 5 estudiante, 3 profesor editor, 4 profesor sin edición.
- Atajos (reemplaza ID o CMID): buscar curso `/course/search.php?q=TEXTO`; curso `/course/view.php?id=ID`; categorías del banco `/question/bank/managecategories/category.php?courseid=ID`; editar actividad `/course/modedit.php?update=CMID&return=1`.

## Excel de seguimiento
- Ruta o enlace del archivo: https://educcs.sharepoint.com/:x:/s/DireccindeDesarrolloAcadmico/IQBpBYXmaJ2iTZVVtieMVRwTAefDnyEh10c6yPBLfULVBpA?e=8GcOSr
- Archivo: Secciones 2025 - 2026.xlsx (Campus Virtual/Maestros 2025/Planificación 2025)
- URI Microsoft 365: file:///b!XD4GOnwVBUutIeTTvdtfjbogO5Suk61IsBl2LGPwsPe8ZpoP1fyhT7UKpDm_c_i2/01KWAGQPLJAWC6M2E5UJGZKVNWE6GFKHAT
- Copia sincronizada: C:\Users\Emartinez\OneDrive - Escuela de Comercio\Dirección de Desarrollo Académico - Campus Virtual\Maestros 2025\Planificación 2025\Secciones 2025 - 2026.xlsx (archivo compartido y en uso; no escribir sobre esta copia)
- Hoja del bloque actual: `Bimestre B4 30-09`
- Hojas: una por período (por ejemplo `Bimestre B5 05-11`). La tarea debe indicar el período; si no lo indica, queda bloqueada.
- Columnas de la hoja Presencial: ENLACE AULA, STATUS, Semana 1 a 9, Solemne I/Parcial I, Solemne II/Integradora 1, Examen I/Parcial 2, Examen II/Integradora II. Revisar la hoja del período antes de escribir.

## Permisos actuales de Microsoft 365
- El conector solo tiene permisos de lectura (Mail.Read, Files.Read.All, Sites.Read.All, entre otros).
- Método de escritura: Excel Online y Outlook Web desde Chrome, con la sesión del usuario.

## SharePoint
- Las evaluaciones están en `Asignaturas 2026/<período>/<código>/05 Recursos aula final/<semana>/04 Evaluaciones/` (patrón observado, por ejemplo 2026-4/ESP159).
- Carpeta Asignaturas 2026: https://educcs.sharepoint.com/sites/DireccindeDesarrolloAcadmico-DiseoIntruccional/Documentos%20compartidos/Forms/AllItems.aspx?id=%2Fsites%2FDireccindeDesarrolloAcadmico%2DDiseoIntruccional%2FDocumentos%20compartidos%2FProyecto%20asignaturas%202026%2FProyectos%202026%2FAsignaturas%202026&viewid=e15d9d2b%2D7877%2D4d84%2Dac30%2Db30911b82165

## Correo
- Firma: Outlook la agrega sola (está configurada como firma predeterminada). No escribas firma en el texto del correo.

## Teams
- Teams Web: https://teams.microsoft.com/v2/
- Planner Web: https://planner.cloud.microsoft/
- Plan(es) del Planner a revisar: PENDIENTE
- El conector de Microsoft 365 solo lee chats y canales. Responder en Teams y revisar el Planner se hace desde Chrome, con la sesión del usuario.

## HubSpot
- URL de la vista de tickets: https://app.hubspot.com/contacts/43992996/objects/0-5/views/70403760/list
## Plataformas externas
- Softland: https://www.softlandtraining.cl/home/institucion/ebd5df47-8366-41ed-9543-c1ec20f8ab39
- Límite de alumnos en Softland: el que muestre la página de la institución (700 al 2026-11-09).
- CSV de Softland: columnas `nombre,apellido,correo,telefono`, UTF-8 con BOM, teléfono `null`. Lo genera `herramientas/softland.py`.
- Formato del código de curso en Softland: usar `codigo_sin_espacios`, sin espacios (por ejemplo `CVILOPE29-452B4092-2026`). Confirmado por el usuario.
- La lista de cursos de Softland se ve en la URL de arriba.

## Valores del Excel de seguimiento
- Evaluación o recurso subido a Moodle: `1` en la columna de esa evaluación (por ejemplo INTEGRADORA 2), en la fila del aula. Confirmado por el usuario.
- `0`: todavía no está para subir. Se reemplaza por `1` al subirlo.
- Valores vistos en la planilla, sin significado confirmado: `Expl`, `Format`, `Expl y Format`, `NADA 365`, `NADA 01-12`, `Revisar`.

## Recursos
- Conversor Moodle XML (versión web): https://claude.ai/artifact/DZLnTzBmGXWnBBCCc2oYdV
- Conversor Moodle XML (copia local, versión del 2026-11-03): herramientas/conversor-moodle-xml.html
