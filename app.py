import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from auth import verificar_acceso
from database import SISTEMAS_BINARIOS, calcular_alpha_promedio
from motor_calculo import calcular_reflujo_minimo, simular_destilacion

st.set_page_config(
    page_title="ChemDistill Pro | Simulador de Destilación",
    page_icon="⚗️",
    layout="wide",
    initial_sidebar_state="expanded",
)

if not verificar_acceso():
    st.stop()

st.markdown(
    """
<style>
    .main {
        background-color: #f8fafc;
    }
    div[data-testid="metric-container"] {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        padding: 15px 20px;
        border-radius: 10px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    section[data-testid="stSidebar"] {
        background-color: #1e293b;
        color: #f8fafc;
    }
    section[data-testid="stSidebar"] label, 
    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] h1, 
    section[data-testid="stSidebar"] h2, 
    section[data-testid="stSidebar"] h3 {
        color: #f1f5f9 !important;
    }
</style>
""",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("## ⚗️ ChemDistill Pro")
    st.caption("v2.4 Enterprise | Simulador de Procesos")

    cliente = st.session_state["datos_cliente"]["cliente"]
    plan = st.session_state["datos_cliente"]["plan"]
    st.success(f"🏢 **{cliente}**\n\nPlan: {plan}")

    st.divider()

    st.subheader("1. Sistema Químico")
    sistema_seleccionado = st.selectbox(
        "Mezcla Binaria",
        options=list(SISTEMAS_BINARIOS.keys()),
        index=1,
    )

    presion_mmHg = st.number_input(
        "Presión de Operación (mmHg)",
        min_value=50.0,
        max_value=5000.0,
        value=760.0,
        step=10.0,
        help="760 mmHg = 1 atm",
    )

    if SISTEMAS_BINARIOS[sistema_seleccionado] is None:
        alpha = st.number_input(
            "Volatilidad Relativa (α)",
            min_value=1.05,
            max_value=15.0,
            value=2.45,
            step=0.05,
        )
    else:
        comp_lig, comp_pes = SISTEMAS_BINARIOS[sistema_seleccionado]
        alpha, temp_prom = calcular_alpha_promedio(
            comp_lig, comp_pes, presion_mmHg
        )
        st.info(
            f"**α promedio:** {alpha:.4f} (T ≈ {temp_prom} °C)\n\n"
            f"Componente volátil: **{comp_lig}**"
        )

    st.subheader("2. Especificaciones de Flujo")
    F = st.number_input(
        "Alimentación, F (kmol/h)",
        min_value=1.0,
        max_value=50000.0,
        value=100.0,
        step=10.0,
    )

    xF = st.slider("Composición Alimentación (xF)", 0.05, 0.90, 0.45, 0.01)
    xD = st.slider(
        "Composición Destilado (xD)",
        min_value=round(xF + 0.02, 2),
        max_value=0.999,
        value=max(0.92, round(xF + 0.05, 2)),
        step=0.01,
    )
    xB = st.slider(
        "Composición Fondos (xB)",
        min_value=0.001,
        max_value=round(xF - 0.02, 2),
        value=min(0.05, round(xF - 0.05, 2)),
        step=0.01,
    )

    st.subheader("3. Condiciones Operativas")
    q = st.slider(
        "Calidad Térmica Alimentación (q)",
        min_value=-0.5,
        max_value=1.5,
        value=1.0,
        step=0.05,
        help="q=1: Líquido saturado | q=0: Vapor saturado",
    )

    eficiencia_pct = st.slider(
        "Eficiencia de Plato de Murphree (%)",
        min_value=20,
        max_value=100,
        value=80,
        step=5,
    )
    eficiencia = eficiencia_pct / 100.0

    r_min = calcular_reflujo_minimo(alpha, xF, xD, q, eficiencia)
    st.markdown(f"**Reflujo Mínimo Efectivo ($R_{{min}}$):** `{r_min:.3f}`")

    R_sugerido = round(r_min * 1.35, 2)
    R = st.number_input(
        "Relación de Reflujo Operativa (R = L/D)",
        min_value=round(r_min + 0.05, 2),
        max_value=50.0,
        value=max(R_sugerido, round(r_min + 0.15, 2)),
        step=0.05,
    )

    st.divider()
    if st.button("🔒 Cerrar Sesión", use_container_width=True):
        st.session_state["autenticado"] = False
        st.rerun()

resultado = simular_destilacion(alpha, F, xF, xD, xB, R, q, eficiencia)

col_titulo, col_descarga = st.columns([3, 1])

with col_titulo:
    st.title("Simulador de Columna de Destilación Binaria")
    st.caption(
        f"Método Riguroso de McCabe-Thiele | Sistema: **{sistema_seleccionado}** | Presión: **{presion_mmHg} mmHg**"
    )

if resultado["error"] is not None:
    st.error(f"⚠️ **Error de Diseño:** {resultado['error']}")
    st.stop()

with col_descarga:
    st.write("")
    csv_reporte = resultado["tabla_df"].to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Exportar Reporte (CSV)",
        data=csv_reporte,
        file_name=f"Reporte_Destilacion_{sistema_seleccionado.replace(' / ', '_')}.csv",
        mime="text/csv",
        use_container_width=True,
    )

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
kpi1.metric(
    label="Etapas Teóricas (100%)",
    value=f"{resultado['etapas_teoricas']:.2f}",
    help="Número de platos ideales incluyendo el rehervidor parcial",
)
kpi2.metric(
    label=f"Etapas Reales (η = {eficiencia_pct}%)",
    value=f"{resultado['etapas_reales']:.2f}",
    help="Platos reales requeridos según eficiencia de Murphree",
)
kpi3.metric(
    label="Etapa Óptima Alimentación",
    value=f"Etapa {resultado['plato_alimentacion']}",
    help="Contando desde el tope de la columna hacia abajo",
)
kpi4.metric(
    label="Relación R / R_min",
    value=f"{(R / resultado['r_min']):.2f}x",
    delta=f"R_min = {resultado['r_min']:.3f}",
    delta_color="off",
)

st.write("")

col_grafico, col_datos = st.columns([2.2, 1.1])

with col_grafico:
    st.subheader("Diagrama de Operación McCabe-Thiele (x vs y)")

    x_grid = resultado["x_grid"]
    y_eq_grid = resultado["y_eq_grid"]
    y_eff_grid = resultado["y_eff_grid"]
    x_int, y_int = resultado["interseccion"]
    esc_x, esc_y = resultado["escalones"]

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=[0, 1],
            y=[0, 1],
            mode="lines",
            name="Línea y = x",
            line=dict(color="#94a3b8", width=1.5, dash="dash"),
        )
    )

    fig.add_trace(
        go.Scatter(
            x=x_grid,
            y=y_eq_grid,
            mode="lines",
            name="Curva Equilibrio (ELV)",
            line=dict(color="#1d4ed8", width=3),
        )
    )

    if eficiencia < 1.0:
        fig.add_trace(
            go.Scatter(
                x=x_grid,
                y=y_eff_grid,
                mode="lines",
                name=f"Pseudo-Equilibrio (η={eficiencia_pct}%)",
                line=dict(color="#60a5fa", width=2, dash="dot"),
            )
        )

    fig.add_trace(
        go.Scatter(
            x=[x_int, xD],
            y=[y_int, xD],
            mode="lines",
            name="Rectificación (LOR)",
            line=dict(color="#16a34a", width=2.5),
        )
    )

    fig.add_trace(
        go.Scatter(
            x=[xB, x_int],
            y=[xB, y_int],
            mode="lines",
            name="Agotamiento (LOA)",
            line=dict(color="#9333ea", width=2.5),
        )
    )

    fig.add_trace(
        go.Scatter(
            x=[xF, x_int],
            y=[xF, y_int],
            mode="lines",
            name="Línea q (Alimentación)",
            line=dict(color="#0891b2", width=2.5),
        )
    )

    fig.add_trace(
        go.Scatter(
            x=esc_x,
            y=esc_y,
            mode="lines",
            name="Etapas",
            line=dict(color="#dc2626", width=1.8),
        )
    )

    fig.add_trace(
        go.Scatter(
            x=[xB, xF, xD],
            y=[xB, xF, xD],
            mode="markers+text",
            name="Especificaciones",
            text=[f"xB={xB}", f"xF={xF}", f"xD={xD}"],
            textposition="bottom right",
            marker=dict(color="#0f172a", size=8),
        )
    )

    fig.update_layout(
        height=560,
        margin=dict(l=20, r=20, t=20, b=20),
        xaxis=dict(
            title="Fracción Molar en Líquido (x)",
            range=[0, 1],
            gridcolor="#e2e8f0",
        ),
        yaxis=dict(
            title="Fracción Molar en Vapor (y)",
            range=[0, 1],
            gridcolor="#e2e8f0",
        ),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1
        ),
        hovermode="closest",
    )

    st.plotly_chart(fig, use_container_width=True)

with col_datos:
    st.subheader("Balance de Materia")
    flujos = resultado["flujos"]

    df_balance = pd.DataFrame(
        {
            "Corriente / Zona": [
                "Alimentación (F)",
                "Destilado (D)",
                "Fondos (B)",
                "Reflujo Líquido (L)",
                "Vapor Rectificación (V)",
                "Líquido Agotamiento (L̄)",
                "Vapor Agotamiento (V̄)",
            ],
            "Flujo (kmol/h)": [
                flujos["F"],
                flujos["D"],
                flujos["B"],
                flujos["L"],
                flujos["V"],
                flujos["L_bar"],
                flujos["V_bar"],
            ],
        }
    )
    st.dataframe(df_balance, hide_index=True, use_container_width=True)

    st.subheader("Composición por Etapa")
    st.dataframe(
        resultado["tabla_df"],
        height=250,
        hide_index=True,
        use_container_width=True,
    )
