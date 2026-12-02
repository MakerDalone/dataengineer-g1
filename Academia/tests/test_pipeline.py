import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.pipeline import transform_dataframe, load_config


def test_classification_and_personal_data_exclusion():
    courses, rules = load_config()
    course = courses[0]
    source = pd.DataFrame({
        "Actividad": [course["actividad_excel"]] * 3,
        "Promedio Final \n(0 a 20)": [0, 11, 12],
        "Periodo": [202620] * 3,
        "Sede": ["AREQUIPA"] * 3,
        "Modalidad": ["Virtual"] * 3,
        "Dni": ["123", "456", "789"],
        "Apellidos y nombres": ["Persona A", "Persona B", "Persona C"],
    })
    result = transform_dataframe(source, courses, rules)
    assert result["resultado"].tolist() == [
        "Abandono / No asistió", "Desaprobado", "Aprobado"
    ]
    assert "Dni" not in result.columns
    assert "Apellidos y nombres" not in result.columns
