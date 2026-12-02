"""Pipeline ETL de Oferta Académica."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
COURSES_FILE = ROOT / "config" / "cursos.json"
RULES_FILE = ROOT / "config" / "reglas.json"

COLUMN_ACTIVITY = "Actividad"
COLUMN_GRADE = "Promedio Final \n(0 a 20)"
COLUMN_PERIOD = "Periodo"
COLUMN_SITE = "Sede"
COLUMN_MODE = "Modalidad"


def find_source_file() -> Path:
    candidates = sorted(RAW_DIR.glob("*.xlsx"))
    if not candidates:
        raise FileNotFoundError(
            f"No se encontró ningún .xlsx en {RAW_DIR}. "
            "Copia allí el archivo Consolidado de Notas FabLab.xlsx."
        )
    if len(candidates) > 1:
        preferred = [p for p in candidates if "Consolidado" in p.name]
        if len(preferred) == 1:
            return preferred[0]
        raise RuntimeError("Hay varios Excel en data/raw. Deja solo el consolidado que deseas procesar.")
    return candidates[0]


def load_config():
    courses = json.loads(COURSES_FILE.read_text(encoding="utf-8"))
    rules = json.loads(RULES_FILE.read_text(encoding="utf-8"))
    return courses, rules


def transform_dataframe(source: pd.DataFrame, courses: list[dict], rules: dict) -> pd.DataFrame:
    required = [COLUMN_ACTIVITY, COLUMN_GRADE, COLUMN_PERIOD, COLUMN_SITE, COLUMN_MODE]
    missing = [c for c in required if c not in source.columns]
    if missing:
        raise ValueError(f"Faltan columnas obligatorias en el Excel: {missing}")

    activity_to_course = {c["actividad_excel"]: c for c in courses}
    unknown = sorted(set(source[COLUMN_ACTIVITY].dropna().astype(str)) - set(activity_to_course))
    if unknown:
        raise ValueError(
            "Hay actividades que no están en config/cursos.json. "
            f"Agrega su correspondencia antes de continuar: {unknown}"
        )

    grade = pd.to_numeric(source[COLUMN_GRADE], errors="coerce")
    if grade.isna().any():
        raise ValueError(f"Hay {int(grade.isna().sum())} notas vacías o no numéricas.")
    if ((grade < 0) | (grade > 20)).any():
        raise ValueError("Se encontraron notas fuera del rango 0–20.")

    minimum = int(rules["nota_minima_aprobatoria"])
    zero = float(rules["nota_abandono"])
    result = pd.Series(index=source.index, dtype="object")
    result.loc[grade == zero] = "Abandono / No asistió"
    result.loc[(grade > zero) & (grade < minimum)] = "Desaprobado"
    result.loc[grade >= minimum] = "Aprobado"

    course_map = source[COLUMN_ACTIVITY].map(activity_to_course)
    out = pd.DataFrame({
        "periodo": pd.to_numeric(source[COLUMN_PERIOD], errors="raise").astype(int),
        "curso_id": course_map.map(lambda x: x["id"]),
        "curso": course_map.map(lambda x: x["nombre_oficial"]),
        "actividad_fuente": source[COLUMN_ACTIVITY].astype(str),
        "sede": source[COLUMN_SITE].fillna("Sin dato").astype(str).str.strip(),
        "modalidad": source[COLUMN_MODE].fillna("Sin dato").astype(str).str.strip(),
        "nota_final": grade.astype(float),
        "resultado": result,
    })
    return out.reset_index(drop=True)


def persist_database(data: pd.DataFrame, database_url: str) -> None:
    engine = create_engine(database_url)
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS matriculas (
                id INTEGER PRIMARY KEY,
                periodo INTEGER NOT NULL,
                curso_id VARCHAR(80) NOT NULL,
                curso VARCHAR(200) NOT NULL,
                actividad_fuente VARCHAR(250) NOT NULL,
                sede VARCHAR(150),
                modalidad VARCHAR(100),
                nota_final FLOAT NOT NULL,
                resultado VARCHAR(50) NOT NULL
            )
        """))
        # Carga idempotente: cada ejecución reemplaza el conjunto de la tabla.
        conn.execute(text("DELETE FROM matriculas"))
    data.to_sql("matriculas", engine, if_exists="append", index=False)
    engine.dispose()


def run_pipeline() -> pd.DataFrame:
    source_path = find_source_file()
    courses, rules = load_config()
    source = pd.read_excel(source_path, sheet_name=0)
    transformed = transform_dataframe(source, courses, rules)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    transformed.to_csv(PROCESSED_DIR / "matriculas_anonimizadas.csv", index=False, encoding="utf-8-sig")

    summary_course = (
        transformed.groupby(["periodo", "curso_id", "curso"], as_index=False)
        .agg(
            matriculados=("resultado", "size"),
            aprobados=("resultado", lambda s: int((s == "Aprobado").sum())),
            desaprobados=("resultado", lambda s: int((s == "Desaprobado").sum())),
            abandonos=("resultado", lambda s: int((s == "Abandono / No asistió").sum())),
            promedio_participantes=("nota_final", lambda s: round(float(s[s > 0].mean()), 2) if (s > 0).any() else None),
        )
    )
    summary_course.to_csv(PROCESSED_DIR / "resumen_cursos.csv", index=False, encoding="utf-8-sig")

    total = len(transformed)
    approved = int((transformed.resultado == "Aprobado").sum())
    failed = int((transformed.resultado == "Desaprobado").sum())
    abandoned = int((transformed.resultado == "Abandono / No asistió").sum())
    evaluated = approved + failed
    summary = {
        "periodo": int(transformed.periodo.mode().iloc[0]),
        "matriculados": total,
        "aprobados": approved,
        "desaprobados": failed,
        "abandonos": abandoned,
        "tasa_aprobacion_sobre_matriculados_pct": round(approved / total * 100, 2) if total else 0,
        "tasa_aprobacion_sobre_evaluados_pct": round(approved / evaluated * 100, 2) if evaluated else 0,
        "promedio_sin_abandonos": round(float(transformed.loc[transformed.nota_final > 0, "nota_final"].mean()), 2) if evaluated else None,
    }
    (PROCESSED_DIR / "resumen_general.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    database_url = os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'oferta_academica.db'}")
    persist_database(transformed, database_url)
    print(f"ETL finalizado. {total} matrículas procesadas.")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return transformed


if __name__ == "__main__":
    run_pipeline()
