# Oferta Académica

Proyecto de ingeniería de datos para analizar las matrículas y resultados de los cursos del FabLab. Primera carga: periodo **202620**.

## Qué hace

1. Lee el consolidado Excel desde `data/raw/`.
2. Estandariza los nombres de las 10 actividades con un catálogo configurable.
3. Clasifica cada matrícula:
   - **Abandono / No asistió:** nota final = 0 (regla de negocio indicada por el equipo).
   - **Desaprobado:** nota entre 1 y 11.
   - **Aprobado:** nota entre 12 y 20.
4. Genera un archivo analítico sin DNI, nombres, correo, teléfono ni identificadores personales.
5. Carga los registros anonimizados a SQLite local o PostgreSQL.
6. Presenta indicadores y gráficos con Streamlit.

> El Excel original contiene datos personales. No lo subas a GitHub. Colócalo localmente en `data/raw/`; esa carpeta está excluida mediante `.gitignore`.

## Requisitos

- Python 3.10 o superior
- Git
- (Opcional) PostgreSQL 14+

## Arquitectura y flujo del dato

El proyecto Oferta Académica utiliza una arquitectura ETL Batch
para procesar la información de matrículas y notas académicas.

![Arquitectura y flujo del dato](docs/images/arquitectura-flujo-dato.svg)

### Descripción del flujo

1. **Fuente de datos:** Consolidado de Notas FabLab en Excel.
2. **Ingesta:** lectura mediante Python y Pandas.
3. **Procesamiento ETL:** limpieza, validación y anonimización.
4. **Almacenamiento:** SQLite / PostgreSQL.
5. **Visualización:** dashboard desarrollado con Streamlit.
6. **Consumo:** indicadores para la gestión académica.

## Instalación local

```bash
git clone https://github.com/TU-USUARIO/oferta-academica.git
cd oferta-academica

python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Copia el Excel a `data/raw/Consolidado de Notas FabLab.xlsx`.

## Ejecutar el pipeline

```bash
python -m src.pipeline
```

Se generan:
- `data/processed/matriculas_anonimizadas.csv`
- `data/processed/resumen_cursos.csv`
- `data/processed/resumen_general.json`
- Base de datos `oferta_academica.db` (por defecto)

## Abrir el dashboard

```bash
streamlit run dashboard/app.py
```

## Usar PostgreSQL (opcional)

Crea una base de datos llamada `oferta_academica` y define `DATABASE_URL`.

PowerShell:
```powershell
$env:DATABASE_URL="postgresql+psycopg2://usuario:clave@localhost:5432/oferta_academica"
python -m src.pipeline
```

macOS / Linux:
```bash
export DATABASE_URL="postgresql+psycopg2://usuario:clave@localhost:5432/oferta_academica"
python -m src.pipeline
```

El pipeline crea la tabla `matriculas` si no existe y reemplaza su contenido en cada ejecución. No uses credenciales reales en archivos versionados.

## Reglas y supuestos de negocio

- Periodo inicial: `202620`.
- Nota mínima aprobatoria: `12`.
- Nota `0`: abandono / no asistió, según la aclaración proporcionada.
- Notas `1–11`: desaprobado.
- Notas `12–20`: aprobado.
- El promedio académico se calcula solo con notas mayores que cero.
- El porcentaje de aprobación sobre participantes evaluados excluye abandonos.
- El porcentaje de aprobación sobre matriculados incluye abandonos en el denominador.
- Se conserva sede y modalidad para análisis, pero se eliminan datos personales.
- El campo `Status` del archivo fuente no se usa para clasificar el resultado académico: la clasificación se basa en la nota final y las reglas anteriores.

## Catálogo y correspondencia de actividades

El archivo `config/cursos.json` contiene los nombres oficiales indicados para el proyecto y sus nombres equivalentes en el Excel.

**Pendiente de validación:** el catálogo proporcionado dice “Diseño 2d y 4d con Freecad”, mientras que el Excel contiene “Diseño 2D y 3D con FreeCad Asíncrono”. El proyecto conserva el nombre oficial tal como fue proporcionado y registra la actividad del Excel como alias. Confirma si “4D” es intencional o si debe decir “3D”.

## Estructura

```text
oferta-academica/
├── config/                 # Catálogo y reglas
├── dashboard/              # Aplicación Streamlit
├── data/
│   ├── raw/                # Excel original (no versionar)
│   ├── processed/          # Salidas anonimizadas (no versionar)
│   └── gold/               # Reservado para agregados analíticos
├── database/               # Esquema SQL
├── docs/                   # Diccionario y decisiones
├── src/                    # Pipeline ETL
├── tests/                  # Pruebas automatizadas
├── .env.example
├── .gitignore
└── requirements.txt
```

## Pruebas

```bash
pytest
```

## Seguridad

- No publiques el Excel original ni exportaciones con datos personales.
- No guardes contraseñas, tokens ni cadenas de conexión reales en Git.
- Revisa los archivos antes de hacer `git add`.
- Los datos procesados incluyen únicamente periodo, curso, sede, modalidad, nota y clasificación; no incluyen identidad del participante.

## Próximas mejoras

- Incorporar periodos posteriores.
- Añadir control de calidad de datos y bitácora de ejecuciones.
- Agregar comparaciones históricas.
- Automatizar la ingesta desde una carpeta compartida o sistema institucional.
- Incorporar control de acceso si se requiere consultar datos individuales.
