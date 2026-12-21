import json
import matplotlib.pyplot as plt
import pandas as pd
import requests
import streamlit as st

# Configuracion basica de la pagina
st.set_page_config(page_title="sol2", layout="wide")

URL_API = "https://datos.gob.cl/api/3/action/package_search"


def traer_datos(palabra, limite):
    # Consulta GET a la API publica de datos.gob.cl
    parametros = {"q": palabra, "rows": limite}
    resp = requests.get(URL_API, params=parametros, timeout=15)
    resp.raise_for_status()

    data_json = json.loads(resp.text)
    lista = data_json.get("result", {}).get("results", [])

    filas = []
    for item in lista:
        org = item.get("organization") or {}
        recursos = item.get("resources") or []

        formatos = []
        for r in recursos:
            fmt = r.get("format")
            if fmt:
                f_limpio = fmt.strip().upper()
                if f_limpio not in formatos:
                    formatos.append(f_limpio)

        fecha = item.get("metadata_modified", "")
        anio = int(fecha[:4]) if len(fecha) >= 4 and fecha[:4].isdigit() else None

        filas.append({
            "Titulo": item.get("title", "Sin titulo"),
            "Institucion": org.get("title", "No indica"),
            "Cantidad Recursos": len(recursos),
            "Formatos": ", ".join(formatos) if formatos else "N/A",
            "Tiene CSV": "CSV" in formatos,
            "Ultima Modificacion": fecha[:10] if fecha else "N/A",
            "Anio": anio,
            "Link": "https://datos.gob.cl/dataset/" + item.get("name", ""),
        })

    total = data_json.get("result", {}).get("count", 0)
    return pd.DataFrame(filas), total


# Titulo principal
st.title("Consulta de Datos Abiertos de Chile")
st.write("Solemne II - FITO9017. Datos obtenidos en vivo desde la API de datos.gob.cl.")

# Barra lateral para filtros
st.sidebar.header("Filtros de busqueda")
tema = st.sidebar.selectbox(
    "Tema:",
    ["salud", "educacion", "clima", "economia", "transporte", "energia"],
)
buscar_otro = st.sidebar.text_input("O busca otra palabra:")
consulta = buscar_otro.strip() if buscar_otro.strip() != "" else tema

limite = st.sidebar.slider("Cuantos registros traer:", 10, 100, 30, 10)

# Llamada a la API
try:
    df, total_api = traer_datos(consulta, limite)
except Exception as e:
    st.error(f"No se pudo conectar con la API: {e}")
    st.stop()

if df.empty:
    st.warning("No hay resultados para esa busqueda.")
    st.stop()

# Filtros sobre la tabla ya descargada
st.sidebar.subheader("Filtrar resultados")
lista_inst = ["Todas"] + sorted(df["Institucion"].unique().tolist())
inst_elegida = st.sidebar.selectbox("Institucion:", lista_inst)
solo_csv = st.sidebar.checkbox("Solo con archivo CSV")

df_vista = df.copy()
if inst_elegida != "Todas":
    df_vista = df_vista[df_vista["Institucion"] == inst_elegida]
if solo_csv:
    df_vista = df_vista[df_vista["Tiene CSV"] == True]

# Resumen rapido en columnas
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total en portal", total_api)
c2.metric("Mostrados", len(df_vista))
c3.metric("Instituciones", df_vista["Institucion"].nunique())
c4.metric("Total archivos", int(df_vista["Cantidad Recursos"].sum()))

# Pestañas
tab_graf, tab_tabla, tab_info = st.tabs(["Graficos", "Tabla", "Datos de la API"])

with tab_graf:
    col_izq, col_der = st.columns(2)

    with col_izq:
        st.subheader("Top 10 instituciones")
        conteo_inst = df_vista["Institucion"].value_counts().head(10).sort_values()
        if not conteo_inst.empty:
            fig1, ax1 = plt.subplots(figsize=(6, 4))
            conteo_inst.plot(kind="barh", ax=ax1, color="steelblue")
            ax1.set_xlabel("Cantidad de datasets")
            ax1.set_ylabel("")
            plt.tight_layout()
            st.pyplot(fig1)

    with col_der:
        st.subheader("Actualizaciones por año")
        conteo_anio = df_vista["Anio"].dropna().astype(int).value_counts().sort_index()
        if not conteo_anio.empty:
            fig2, ax2 = plt.subplots(figsize=(6, 4))
            ax2.bar(conteo_anio.index.astype(str), conteo_anio.values, color="seagreen")
            ax2.set_xlabel("Año")
            ax2.set_ylabel("Cantidad")
            plt.xticks(rotation=45)
            plt.tight_layout()
            st.pyplot(fig2)

    st.subheader("Cantidad de recursos por dataset")
    fig3, ax3 = plt.subplots(figsize=(9, 3))
    ax3.hist(df_vista["Cantidad Recursos"], bins=12, color="darkorange", edgecolor="white")
    ax3.set_xlabel("Archivos por dataset")
    ax3.set_ylabel("Frecuencia")
    plt.tight_layout()
    st.pyplot(fig3)

with tab_tabla:
    st.dataframe(
        df_vista[["Titulo", "Institucion", "Cantidad Recursos", "Formatos", "Ultima Modificacion", "Link"]],
        use_container_width=True,
        hide_index=True,
    )