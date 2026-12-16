---
titulo: Usuarios vigentes y no vigentes de Softland (candidatos a eliminar)
agente: jefe
adjuntos: T-014-usuarios-no-vigentes-softland.csv
---
Lectura de solo lectura de la institución en Softland. No se eliminó nada.

Resultado:
Alumnos en la institución (Lista de Alumnos): 584
Matrículas en los 14 cursos vigentes: 371 (cada curso coincide con su conteo)
Usuarios distintos en los cursos vigentes: 367 (4 están en más de un curso vigente)
No vigentes: 217. De ellos, 201 no están en ningún curso y 16 están solo en un curso antiguo.
Cuadre: 367 + 217 = 584.

Archivos:
T-014-usuarios-vigentes-softland.csv (367 filas): los que deben quedar.
T-014-usuarios-no-vigentes-softland.csv (217 filas): candidatos a eliminar, con una columna de observaciones.

Casos a revisar antes de eliminar:
- 9 usuarios con numeración muy baja (escsalum01 a escsalum09), posibles cuentas de prueba o internas.
- 16 usuarios con nombre repetido y otro usuario distinto (pueden ser la misma persona).

Diferencias sin explicar: la cabecera de la institución dice 591 usuarios y el pedido decía 592, mientras que la lista de alumnos trae 584. Podrían ser otros roles (profesores o gestores), pero no se verificó.

Incidente: durante la lectura el agente hizo clic por error en un botón oculto "Eliminar Profesores" del curso TISR-361, que estaba vacío. Reporta que no cambió nada.
