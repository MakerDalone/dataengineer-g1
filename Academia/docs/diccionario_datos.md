# Diccionario de datos

La tabla `matriculas` contiene una fila por registro de matrícula del archivo fuente, después de retirar los campos personales.

| Campo | Tipo | Descripción |
|---|---|---|
| periodo | entero | Periodo académico del registro |
| curso_id | texto | Identificador estable del catálogo |
| curso | texto | Nombre oficial del curso |
| actividad_fuente | texto | Nombre exacto de la actividad en el Excel |
| sede | texto | Sede de la matrícula |
| modalidad | texto | Modalidad informada en el Excel |
| nota_final | decimal | Nota de 0 a 20 |
| resultado | texto | Aprobado, Desaprobado o Abandono / No asistió |

## Campos fuente que no se exportan

No se conservan DNI, nombres, Pidm, correo, teléfono, código de matrícula ni otros identificadores personales o administrativos.

## Métricas

- Matriculados: total de filas.
- Aprobados: nota >= 12.
- Desaprobados: nota > 0 y < 12.
- Abandonos: nota = 0.
- Aprobación entre evaluados: aprobados / (aprobados + desaprobados).
- Aprobación sobre matriculados: aprobados / total de matrículas.
- Promedio: media de notas estrictamente mayores que cero.
