from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DATA_FILE = ROOT / "data" / "processed" / "matriculas_anonimizadas.csv"

st.set_page_config(page_title="Oferta Académica", page_icon="🎓", layout="wide")
st.title("🎓 Oferta Académica")
st.caption("FabLab · Análisis de matrículas y resultados académicos")

if not DATA_FILE.exists():
    st.warning("Todavía no hay datos procesados. Coloca el Excel en data/raw/ y ejecuta: python -m src.pipeline")
    st.stop()

df = pd.read_csv(DATA_FILE)
df["periodo"] = df["periodo"].astype(str)

with st.sidebar:
    st.header("Filtros")
    periods = sorted(df["periodo"].unique())
    selected_period = st.selectbox("Periodo", periods)
    course_options = sorted(df["curso"].unique())
    selected_courses = st.multiselect("Cursos", course_options, default=course_options)
    sites = sorted(df["sede"].dropna().unique())
    selected_sites = st.multiselect("Sede", sites, default=sites)
    modes = sorted(df["modalidad"].dropna().unique())
    selected_modes = st.multiselect("Modalidad", modes, default=modes)

filtered = df[
    (df["periodo"] == selected_period)
    & df["curso"].isin(selected_courses)
    & df["sede"].isin(selected_sites)
    & df["modalidad"].isin(selected_modes)
].copy()

total = len(filtered)
approved = int((filtered.resultado == "Aprobado").sum())
failed = int((filtered.resultado == "Desaprobado").sum())
abandoned = int((filtered.resultado == "Abandono / No asistió").sum())
evaluated = approved + failed
approval_rate = approved / evaluated * 100 if evaluated else 0
mean_grade = filtered.loc[filtered.nota_final > 0, "nota_final"].mean()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Matriculados", f"{total:,}")
c2.metric("Aprobados", f"{approved:,}")
c3.metric("Desaprobados", f"{failed:,}")
c4.metric("Abandono / no asistió", f"{abandoned:,}")
c5.metric("Aprobación entre evaluados", f"{approval_rate:.1f}%")
st.metric("Promedio de notas (excluye abandonos)", f"{mean_grade:.2f}" if pd.notna(mean_grade) else "Sin datos")

st.divider()
left, right = st.columns(2)
with left:
    counts = filtered["resultado"].value_counts().rename_axis("Resultado").reset_index(name="Cantidad")
    st.subheader("Distribución de resultados")
    st.plotly_chart(px.pie(counts, names="Resultado", values="Cantidad", hole=0.45), use_container_width=True)
with right:
    by_course = (
        filtered.groupby("curso", as_index=False)
        .agg(matriculados=("resultado", "size"),
             promedio=("nota_final", lambda x: x[x > 0].mean()))
        .sort_values("matriculados", ascending=False)
    )
    st.subheader("Matrículas por curso")
    st.plotly_chart(px.bar(by_course, x="curso", y="matriculados", text_auto=True), use_container_width=True)

st.subheader("Rendimiento por curso")
performance = (
    filtered.groupby("curso", as_index=False)
    .agg(Aprobados=("resultado", lambda s: int((s == "Aprobado").sum())),
         Desaprobados=("resultado", lambda s: int((s == "Desaprobado").sum())),
         Abandonos=("resultado", lambda s: int((s == "Abandono / No asistió").sum())),
         Promedio=("nota_final", lambda s: round(float(s[s > 0].mean()), 2) if (s > 0).any() else None))
)
st.dataframe(performance, use_container_width=True, hide_index=True)

st.subheader("Matrículas por sede")
site_summary = filtered.groupby("sede", as_index=False).size().rename(columns={"size": "matriculados"})
st.plotly_chart(px.bar(site_summary, x="sede", y="matriculados", text_auto=True), use_container_width=True)

with st.expander("Ver datos anonimizados (sin datos personales)"):
    st.dataframe(filtered, use_container_width=True, hide_index=True)

st.caption("Reglas: 0 = abandono/no asistió; 1–11 = desaprobado; 12–20 = aprobado. Promedios excluyen notas cero.")
