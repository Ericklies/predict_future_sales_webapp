"""Entrada de la web app: configuración de página, menú y vista activa.

Ejecutar con::

    streamlit run app.py      # http://localhost:8501
"""

import streamlit as st

from components.encabezado import aplicar_estilo_marca
from components.menu import menu_lateral
from core import config
from views.dashboard import mostrar_dashboard
from views.prediccion import mostrar_prediccion

st.set_page_config(
    page_title="Predict Future Sales",
    page_icon=":material/insights:",
    layout="wide",
    initial_sidebar_state="expanded",
)

VISTAS = {
    config.VISTA_DASHBOARD: mostrar_dashboard,
    config.VISTA_PREDICCION: mostrar_prediccion,
}

aplicar_estilo_marca()
vista = menu_lateral()
VISTAS[vista]()
