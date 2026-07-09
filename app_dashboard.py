# -*- coding: utf-8 -*-
"""
Tablero: Programa de becas laborales — Población 18 a 24 años
MINTRAB / Dirección de Estadísticas Laborales
Ejecutar:  streamlit run app_dashboard.py
Requiere:  streamlit, pandas, plotly  |  bd_depurada.csv en la misma carpeta
"""
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Becas laborales 18-24", layout="wide", page_icon="📊")
AZUL = "#1F4E79"; PALETA = ["#1F4E79", "#5B9BD5", "#A6C9EC", "#ED7D31", "#70AD47"]

@st.cache_data
def cargar():
    df = pd.read_csv("bd_depurada.csv", parse_dates=["fecha_inicio_beca", "fecha_fin_beca"])
    return df[df["grupo_etario"] == "18-24"].copy()   # instrucción: solo 18-24

df = cargar()

# ----------------------------- Filtros ---------------------------------------
st.sidebar.header("Filtros")
sexo = st.sidebar.multiselect("Sexo", sorted(df["sexo"].unique()), default=None)
depto = st.sidebar.multiselect("Departamento", sorted(df["departamento"].unique()), default=None)
pueblo = st.sidebar.multiselect("Pueblo de pertenencia", sorted(df["pueblo_pertenencia"].unique()), default=None)
cohorte = st.sidebar.multiselect("Cohorte de inicio", sorted(df["cohorte_inicio"].unique()), default=None)

f = df.copy()
if sexo:    f = f[f["sexo"].isin(sexo)]
if depto:   f = f[f["departamento"].isin(depto)]
if pueblo:  f = f[f["pueblo_pertenencia"].isin(pueblo)]
if cohorte: f = f[f["cohorte_inicio"].isin(cohorte)]

st.title("Programa de becas laborales — Población de 18 a 24 años")
st.caption("Fuente: base depurada del programa (2025). Los filtros aplican a todo el tablero.")

# ----------------------------- KPIs ------------------------------------------
# Los rótulos de st.metric se truncan con '…' si no caben: se permite el salto
# de línea y se usan rótulos cortos para que se lean completos en 5 columnas.
st.markdown("""<style>
[data-testid="stMetricLabel"] p { white-space: normal; overflow: visible; line-height: 1.2; }
</style>""", unsafe_allow_html=True)

c1, c2, c3, c4, c5 = st.columns(5)
tasa = (f["se_quedo_laborando"] == "Sí").mean() if len(f) else 0
c1.metric("Becarios 18-24", f"{len(f):,}")
c2.metric("Tasa de inserción", f"{tasa:.1%}", help="Porcentaje que se quedó laborando al finalizar la beca")
# Si el filtro de sexo está activo, el %-mujeres es trivial (100%/0%):
# se muestra en su lugar el peso de la selección sobre el total 18-24.
if sexo:
    c3.metric("% del total 18-24", f"{len(f) / len(df):.1%}" if len(df) else "—",
              help="Peso de la selección actual sobre los 701 becarios de 18 a 24 años")
else:
    c3.metric("Mujeres", f"{(f['sexo'] == 'Mujer').mean():.1%}" if len(f) else "—")
c4.metric("Edad promedio", f"{f['edad'].mean():.1f}" if len(f) else "—")
c5.metric("Duración media (días)", f"{f['duracion_beca_dias'].mean():.0f}" if len(f) else "—",
          help="Días promedio entre inicio y fin de la beca")

st.divider()
col1, col2 = st.columns(2)

# Inserción por sexo
g = (f.groupby(["sexo", "se_quedo_laborando"]).size().reset_index(name="n"))
fig = px.bar(g, x="sexo", y="n", color="se_quedo_laborando", barmode="group",
             color_discrete_map={"Sí": AZUL, "No": "#C00000"},
             title="Inserción laboral por sexo", labels={"n": "Becarios", "sexo": "", "se_quedo_laborando": "Se quedó laborando"})
col1.plotly_chart(fig, use_container_width=True)

# Inserción por pueblo de pertenencia
g = (f.groupby("pueblo_pertenencia")["se_quedo_laborando"]
       .apply(lambda s: (s == "Sí").mean()).reset_index(name="tasa"))
fig = px.bar(g.sort_values("tasa"), x="tasa", y="pueblo_pertenencia", orientation="h",
             title="Tasa de inserción por pueblo de pertenencia",
             labels={"tasa": "Tasa de inserción", "pueblo_pertenencia": ""},
             color_discrete_sequence=[AZUL])
fig.update_xaxes(tickformat=".0%")
col2.plotly_chart(fig, use_container_width=True)

col3, col4 = st.columns(2)

# Nivel educativo
orden = ["Primaria incompleta", "Primaria completa", "Básico incompleto", "Básico completo",
         "Diversificado incompleto", "Diversificado completo", "Universitario en curso",
         "Licenciatura completa", "No especificado"]
g = f["nivel_educativo"].value_counts().reindex(orden).dropna().reset_index()
g.columns = ["nivel", "n"]
fig = px.bar(g, x="n", y="nivel", orientation="h", title="Becarios por nivel educativo",
             labels={"n": "Becarios", "nivel": ""}, color_discrete_sequence=[AZUL])
col3.plotly_chart(fig, use_container_width=True)

# Tasa de inserción por cohorte
g = (f.groupby("cohorte_inicio")["se_quedo_laborando"]
       .apply(lambda s: (s == "Sí").mean()).reset_index(name="tasa"))
fig = px.line(g, x="cohorte_inicio", y="tasa", markers=True,
              title="Tasa de inserción por cohorte de inicio",
              labels={"tasa": "Tasa de inserción", "cohorte_inicio": "Cohorte"},
              color_discrete_sequence=[AZUL])
fig.update_yaxes(tickformat=".0%")
col4.plotly_chart(fig, use_container_width=True)

# Departamentos
g = (f.groupby("departamento").agg(becarios=("no", "size"),
     tasa=("se_quedo_laborando", lambda s: (s == "Sí").mean())).reset_index()
     .sort_values("becarios", ascending=False))
fig = px.bar(g, x="departamento", y="becarios", color="tasa",
             color_continuous_scale="Blues", title="Becarios y tasa de inserción por departamento",
             labels={"becarios": "Becarios", "departamento": "", "tasa": "Inserción"})
st.plotly_chart(fig, use_container_width=True)

# Top puestos
g = f["puesto"].str.strip().value_counts().head(15).reset_index()
g.columns = ["puesto", "n"]
fig = px.bar(g.sort_values("n"), x="n", y="puesto", orientation="h",
             title="Quince puestos más frecuentes", labels={"n": "Becarios", "puesto": ""},
             color_discrete_sequence=[AZUL])
st.plotly_chart(fig, use_container_width=True)

with st.expander("Ver microdatos filtrados"):
    st.dataframe(f.drop(columns=["profesion", "discapacidad"]), use_container_width=True)
    st.download_button("Descargar CSV filtrado", f.to_csv(index=False).encode("utf-8-sig"),
                       "becarios_18_24_filtrado.csv", "text/csv")
