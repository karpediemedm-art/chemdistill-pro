import streamlit as st

LICENCIAS_ACTIVAS = {
    "DEMO-2026": {"cliente": "Usuario de Prueba", "plan": "Evaluación"},
    "UNACAR-ING-01": {
        "cliente": "Universidad Autónoma del Carmen",
        "plan": "Académico",
    },
    "PEMEX-PROC-99": {
        "cliente": "Ingeniería de Procesos",
        "plan": "Corporativo",
    },
}


def verificar_acceso() -> bool:
    if st.session_state.get("autenticado", False):
        return True

    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        st.write("")
        st.write("")
        st.markdown("## ⚗️ ChemDistill Pro")
        st.caption(
            "Software de Simulación de Procesos Químicos | Acceso Autorizado"
        )
        st.divider()

        with st.form("login_form"):
            clave = st.text_input(
                "Ingresa tu Clave de Licencia Institucional o Corporativa:",
                type="password",
                placeholder="Ej. DEMO-2026",
            )
            submit = st.form_submit_button(
                "Activar Licencia e Ingresar", use_container_width=True
            )

            if submit:
                clave_limpia = clave.strip().upper()
                if clave_limpia in LICENCIAS_ACTIVAS:
                    st.session_state["autenticado"] = True
                    st.session_state["datos_cliente"] = LICENCIAS_ACTIVAS[
                        clave_limpia
                    ]
                    st.rerun()
                else:
                    st.error(
                        "❌ Clave de licencia inválida o expirada. Contacta a soporte."
                    )

        st.info(
            "💡 **¿No tienes licencia?** Solicita una demostración académica o empresarial."
        )
    return False
