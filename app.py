# =============================================================================
# DASHBOARD DE CONTROL DE GESTIÓN — MÓDULO V: TALLER INTEGRATIVO
# Diplomado en Data Analytics para el Control de Gestión
# Universidad Santo Tomás
#
# Descripción:
#   Aplicación web interactiva construida con Streamlit que permite visualizar
#   indicadores KPI organizados según las perspectivas del Balanced Scorecard
#   (BSC): Financiera, Clientes, Procesos internos y Aprendizaje y crecimiento.
#
#   La app carga datos desde un archivo CSV, aplica filtros interactivos,
#   muestra métricas con semáforo de cumplimiento y genera gráficos de
#   tendencia y comparación.
#
# Estructura del archivo de datos (datos_kpis.csv):
#   - mes           : número de mes (1-12), usado para ordenar la serie
#   - periodo       : etiqueta del mes para mostrar en gráficos (ej. "Ene 2024")
#   - perspectiva   : perspectiva BSC del indicador
#   - indicador     : nombre del KPI
#   - valor         : valor real medido en el período
#   - meta          : valor objetivo del indicador
#   - mayor_es_mejor: True si un valor más alto es mejor (ej. margen),
#                     False si un valor más bajo es mejor (ej. tasa de error)
#   - unidad        : unidad de medida del indicador (%, días, puntos, hrs)
#
# Cómo ejecutar localmente:
#   1. Instalar dependencias:  pip install -r requirements.txt
#   2. Ejecutar la app:        streamlit run app.py
#   3. Abrir en el browser:    http://localhost:8501
#
# Cómo desplegar en Streamlit Community Cloud:
#   1. Subir esta carpeta a un repositorio GitHub público
#   2. Ir a https://share.streamlit.io
#   3. Conectar el repositorio y apuntar a app.py como archivo principal
#   4. La app queda disponible en una URL pública sin costo
#
# Dependencias: streamlit, pandas, plotly, openpyxl
# Autor: Sebastián Egaña Santibáñez — sebaegana@gmail.com
# =============================================================================

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


# =============================================================================
# CONFIGURACIÓN GENERAL DE LA PÁGINA
# =============================================================================
# set_page_config debe ser la primera llamada a Streamlit en el script.
# - page_title : título que aparece en la pestaña del browser
# - page_icon  : ícono de la pestaña (emoji o ruta a imagen)
# - layout     : "wide" usa todo el ancho de la pantalla (recomendado para dashboards)

st.set_page_config(
    page_title="Dashboard KPI — Control de Gestión",
    page_icon="📊",
    layout="wide",
)


# =============================================================================
# PALETA DE COLORES INSTITUCIONAL (UST)
# =============================================================================
# Definimos los colores como constantes para reutilizarlos en toda la app.
# Esto facilita cambiar la paleta en un solo lugar si se adapta a otra institución.

VERDE    = "#1D5C35"   # Verde oscuro UST — color principal
LIMA     = "#8FA62A"   # Verde lima UST — acento secundario
AMARILLO = "#FFC000"   # Amarillo — indicador en riesgo (semáforo)
ROJO     = "#C00000"   # Rojo — indicador bajo la meta (semáforo)


# =============================================================================
# CARGA DE DATOS
# =============================================================================
# @st.cache_data indica a Streamlit que almacene el resultado de esta función
# en memoria después de la primera carga. Si el archivo no cambia, no se
# vuelve a leer en cada interacción del usuario, lo que mejora el rendimiento.
#
# Para adaptar la app a datos reales:
#   - Reemplaza "datos_kpis.csv" por la ruta a tu archivo de datos
#   - Si usas Excel, cambia pd.read_csv() por pd.read_excel()
#   - Si conectas a una base de datos, reemplaza por la consulta SQL correspondiente

@st.cache_data
def cargar_datos():
    """
    Lee el archivo CSV de KPIs y retorna un DataFrame.
    El CSV debe tener las columnas: mes, periodo, perspectiva, indicador,
    valor, meta, mayor_es_mejor, unidad.
    """
    return pd.read_csv("datos_kpis.csv")

df = cargar_datos()


# =============================================================================
# SIDEBAR — PANEL DE FILTROS Y NAVEGACIÓN
# =============================================================================
# El sidebar es la barra lateral izquierda de la app. Aquí colocamos los
# controles que el usuario usa para filtrar los datos.

with st.sidebar:

    # Logo institucional. Si tienes el logo local, usa st.image("ruta/logo.png").
    # Aquí lo cargamos desde una URL pública como ejemplo.
    st.image(
        "https://upload.wikimedia.org/wikipedia/commons/thumb/4/4e/UST_logo.svg/200px-UST_logo.svg.png",
        width=160,
    )

    st.markdown("## Filtros")

    # Filtro 1: perspectiva BSC
    # Construimos la lista de opciones a partir de los valores únicos del CSV,
    # añadiendo "Todas" como primera opción para no aplicar filtro.
    perspectivas = ["Todas"] + sorted(df["perspectiva"].unique().tolist())
    perspectiva_sel = st.selectbox("Perspectiva BSC", perspectivas)

    # Filtro 2: período de referencia
    # El usuario elige el mes que se muestra en las métricas y la tabla semáforo.
    # Por defecto se selecciona el último período disponible (index=-1 → último).
    periodos = sorted(df["periodo"].unique().tolist())
    periodo_sel = st.selectbox(
        "Período de referencia",
        periodos,
        index=len(periodos) - 1,
    )

    st.markdown("---")
    st.markdown(
        "**Taller Integrativo**  \n"
        "Data Analytics para el  \n"
        "Control de Gestión  \n"
        "UST · Módulo V"
    )


# =============================================================================
# FILTRADO DEL DATAFRAME SEGÚN SELECCIÓN DEL USUARIO
# =============================================================================
# df_periodo contiene solo las filas del período seleccionado.
# Si el usuario eligió una perspectiva específica, se aplica ese filtro adicional.
# Este DataFrame se usa en las métricas rápidas y la tabla semáforo.

df_periodo = df[df["periodo"] == periodo_sel].copy()

if perspectiva_sel != "Todas":
    df_periodo = df_periodo[df_periodo["perspectiva"] == perspectiva_sel]


# =============================================================================
# FUNCIÓN AUXILIAR: SEMÁFORO DE CUMPLIMIENTO
# =============================================================================
# Recibe el valor real, la meta y si un valor mayor es mejor, y retorna:
#   - Un ícono emoji de color (🟢, 🟡, 🔴)
#   - El código hex del color correspondiente
#
# Lógica para indicadores donde mayor es mejor (ej. margen, retención):
#   - Verde    : valor >= 100% de la meta
#   - Amarillo : valor entre 85% y 99% de la meta
#   - Rojo     : valor < 85% de la meta
#
# Lógica para indicadores donde menor es mejor (ej. tasa de error, rotación):
#   - Verde    : valor <= 100% de la meta
#   - Amarillo : valor entre 100% y 115% de la meta
#   - Rojo     : valor > 115% de la meta

def semaforo(valor, meta, mayor_es_mejor):
    """
    Calcula el estado de cumplimiento de un KPI.

    Parámetros:
        valor          (float): valor real del indicador
        meta           (float): valor objetivo del indicador
        mayor_es_mejor (bool) : True si un valor alto es positivo

    Retorna:
        tuple: (icono_emoji str, color_hex str)
    """
    ratio = valor / meta if meta != 0 else 0

    if mayor_es_mejor:
        if ratio >= 1.0:    return "🟢", VERDE
        elif ratio >= 0.85: return "🟡", AMARILLO
        else:               return "🔴", ROJO
    else:
        if ratio <= 1.0:    return "🟢", VERDE
        elif ratio <= 1.15: return "🟡", AMARILLO
        else:               return "🔴", ROJO


# =============================================================================
# ENCABEZADO PRINCIPAL
# =============================================================================

st.title("📊 Dashboard de Control de Gestión")
st.caption(
    f"Período seleccionado: **{periodo_sel}** · "
    f"Perspectiva: **{perspectiva_sel}**"
)
st.divider()


# =============================================================================
# SECCIÓN 1: TARJETAS DE MÉTRICAS (KPI CARDS)
# =============================================================================
# st.metric() muestra una tarjeta con:
#   - label : nombre del indicador
#   - value : valor actual
#   - delta : diferencia respecto a un valor de referencia (aquí, la meta)
#
# delta_color:
#   - "normal"  : verde si delta > 0, rojo si delta < 0
#   - "inverse" : rojo si delta > 0, verde si delta < 0
#     (útil cuando un valor más alto es peor, como tasa de error)
#
# Creamos tantas columnas como indicadores tenga el DataFrame filtrado,
# para distribuirlas en una fila horizontal.

st.subheader("Resumen de indicadores")

# Máximo 4 tarjetas por fila para que los textos no se corten
COLS_POR_FILA = 4
filas_metricas = [
    df_periodo.iloc[i : i + COLS_POR_FILA]
    for i in range(0, len(df_periodo), COLS_POR_FILA)
]

for fila_df in filas_metricas:
    cols = st.columns(COLS_POR_FILA)
    for col, (_, row) in zip(cols, fila_df.iterrows()):
        icono, _ = semaforo(row["valor"], row["meta"], row["mayor_es_mejor"])
        delta     = row["valor"] - row["meta"]
        delta_str = f"{delta:+.1f} {row['unidad']} vs meta"

        col.metric(
            label=f"{icono} {row['indicador']}",
            value=f"{row['valor']} {row['unidad']}",
            delta=delta_str,
            delta_color="normal" if row["mayor_es_mejor"] else "inverse",
        )

st.divider()


# =============================================================================
# SECCIÓN 2: GRÁFICO DE TENDENCIA MENSUAL
# =============================================================================
# Permite al usuario seleccionar un indicador específico y ver su evolución
# en el tiempo, comparado contra la línea de meta.
#
# Usamos go.Figure() (Plotly Graph Objects) en lugar de plotly.express para
# tener más control sobre los trazos: podemos agregar la línea de meta con
# add_hline() y personalizar colores y estilos individualmente.

st.subheader("Tendencia por indicador")

# Aplicamos el filtro de perspectiva al DataFrame completo (todas las fechas)
# para que el selector de indicadores solo muestre los de la perspectiva elegida.
df_trend = df.copy()
if perspectiva_sel != "Todas":
    df_trend = df_trend[df_trend["perspectiva"] == perspectiva_sel]

indicadores_disp = sorted(df_trend["indicador"].unique().tolist())
indicador_sel    = st.selectbox("Indicador", indicadores_disp)

# Filtramos el DataFrame al indicador seleccionado y ordenamos por mes
df_ind  = df_trend[df_trend["indicador"] == indicador_sel].sort_values("mes")
unidad  = df_ind["unidad"].iloc[0]
meta    = df_ind["meta"].iloc[0]

fig_trend = go.Figure()

# Traza principal: valores reales del indicador a lo largo del tiempo
fig_trend.add_trace(go.Scatter(
    x=df_ind["periodo"],
    y=df_ind["valor"],
    name="Valor real",
    mode="lines+markers",         # línea con puntos en cada dato
    line=dict(color=VERDE, width=3),
    marker=dict(size=8),
))

# Línea horizontal punteada que representa la meta del indicador
fig_trend.add_hline(
    y=meta,
    line_dash="dash",
    line_color=ROJO,
    annotation_text=f"Meta: {meta} {unidad}",
    annotation_position="bottom right",
)

fig_trend.update_layout(
    title=f"{indicador_sel} — evolución mensual",
    xaxis_title="Período",
    yaxis_title=unidad,
    plot_bgcolor="white",
    paper_bgcolor="white",
    font=dict(family="sans-serif"),
)

st.plotly_chart(fig_trend, use_container_width=True)

st.divider()


# =============================================================================
# SECCIÓN 3: TABLA DE CUMPLIMIENTO CON SEMÁFORO
# =============================================================================
# Construimos una lista de diccionarios con la información de cada indicador
# del período seleccionado, incluyendo el ícono de semáforo.
# Luego la convertimos a DataFrame para mostrarla con st.dataframe().
#
# hide_index=True oculta el índice numérico de la tabla (más limpio visualmente).

st.subheader("Tabla de cumplimiento")

filas = []
for _, row in df_periodo.iterrows():
    icono, _ = semaforo(row["valor"], row["meta"], row["mayor_es_mejor"])
    desv      = row["valor"] - row["meta"]
    filas.append({
        "Estado":       icono,
        "Perspectiva":  row["perspectiva"],
        "Indicador":    row["indicador"],
        "Valor actual": f"{row['valor']} {row['unidad']}",
        "Meta":         f"{row['meta']} {row['unidad']}",
        "Desviación":   f"{desv:+.1f} {row['unidad']}",
    })

st.dataframe(
    pd.DataFrame(filas),
    use_container_width=True,
    hide_index=True,
)

st.divider()


# =============================================================================
# SECCIÓN 4: GRÁFICO DE BARRAS — CUMPLIMIENTO POR INDICADOR
# =============================================================================
# Para cada indicador del último período, calculamos el porcentaje de
# cumplimiento respecto a la meta y lo mostramos en un gráfico de barras
# horizontal. Esto permite comparar todos los indicadores de un vistazo.
#
# Lógica del cumplimiento:
#   - Mayor es mejor : cumplimiento = (valor / meta) * 100
#   - Menor es mejor : cumplimiento = (meta / valor) * 100
#     (cuando el valor es menor que la meta, el cumplimiento es > 100%)
#
# Limitamos el cumplimiento a 150% para que las barras no queden
# desproporcionadas cuando un indicador supera ampliamente su meta.
#
# Usamos plotly.express (px.bar) porque no necesitamos personalización
# traza por traza — el color por perspectiva lo maneja Express directamente.

st.subheader("Cumplimiento por perspectiva (período seleccionado)")

df_ult = df[df["periodo"] == periodo_sel].copy()

df_ult["cumplimiento"] = df_ult.apply(
    lambda r: min(r["valor"] / r["meta"] * 100, 150)
    if r["mayor_es_mejor"]
    else min(r["meta"] / r["valor"] * 100, 150),
    axis=1,
)

fig_bar = px.bar(
    df_ult.sort_values("cumplimiento"),
    x="cumplimiento",
    y="indicador",
    orientation="h",
    color="perspectiva",
    color_discrete_sequence=[VERDE, LIMA, "#5B9BD5", "#ED7D31"],
    title="% de cumplimiento de meta por indicador",
    labels={
        "cumplimiento": "Cumplimiento (%)",
        "indicador":    "",
    },
)

# Línea vertical en 100% para visualizar claramente qué indicadores
# alcanzaron la meta y cuáles no.
fig_bar.add_vline(
    x=100,
    line_dash="dash",
    line_color=ROJO,
    annotation_text="Meta 100%",
)

fig_bar.update_layout(
    plot_bgcolor="white",
    paper_bgcolor="white",
    legend_title="Perspectiva",
    font=dict(family="sans-serif"),
)

st.plotly_chart(fig_bar, use_container_width=True)


# =============================================================================
# PIE DE PÁGINA
# =============================================================================

st.markdown("---")
st.caption(
    "Taller Integrativo · Data Analytics para el Control de Gestión · "
    "Universidad Santo Tomás · Módulo V  |  "
    "Desarrollado con [Streamlit](https://streamlit.io) y "
    "[Plotly](https://plotly.com)"
)
