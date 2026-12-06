"""Menú lateral con una tarjeta por sección."""

import streamlit as st

from core import config


def menu_lateral() -> str:
    """Dibuja las tarjetas del menú y devuelve la vista activa.

    Cada tarjeta muestra ícono, nombre y una frase descriptiva. La vista
    elegida se guarda en ``st.session_state["vista"]``.

    Returns:
        Clave de la vista activa (``config.VISTA_*``).
    """
    if "vista" not in st.session_state:
        st.session_state["vista"] = config.VISTA_DASHBOARD

    with st.sidebar:
        st.markdown("### Predict Future Sales")
        st.caption("Ventas mensuales de 1C Company · 2013–2015")
        for opcion in config.MENU:
            activa = st.session_state["vista"] == opcion["clave"]
            with st.container(border=True):
                if st.button(
                    f"**{opcion['nombre']}**",
                    icon=opcion["icono"],
                    key=f"menu_{opcion['clave']}",
                    type="primary" if activa else "secondary",
                    width="stretch",
                ):
                    st.session_state["vista"] = opcion["clave"]
                    st.rerun()
                st.caption(opcion["frase"])
        st.divider()
        st.caption(f"API: `{config.SALES_API_URL}`")
    return st.session_state["vista"]
