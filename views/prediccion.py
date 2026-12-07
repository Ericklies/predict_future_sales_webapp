"""Vista Predicción: una o varias combinaciones tienda-producto vía API."""

import streamlit as st

from components.encabezado import encabezado
from components.forms import formulario_un_par, matriz_pares
from components.modales import modal_un_par, modal_varios_pares
from services import api


@st.cache_data(ttl=15, show_spinner=False)
def _salud_api() -> api.EstadoApi:
    """Consulta ``/health`` con caché corta.

    Returns:
        Estado del API.
    """
    return api.consultar_salud()


def mostrar_prediccion() -> None:
    """Arma la pantalla de Predicción con pestañas de 1 y n pares."""
    encabezado(
        "Predicción de ventas",
        "Estima las unidades que venderá un producto en una tienda en "
        "noviembre 2015. Solo se ofrecen los pares de test.csv.",
    )

    estado = _salud_api()
    if not estado.modelo_cargado:
        st.warning(estado.mensaje, icon=":material/warning:")
        if st.button("Reintentar conexión", icon=":material/refresh:"):
            _salud_api.clear()
            st.rerun()

    uno, varios = st.tabs(["Una combinación", "Varias combinaciones"])
    with uno:
        fila = formulario_un_par()
        if fila is not None:
            try:
                with st.spinner("Consultando el servicio de predicción…"):
                    respuesta = api.predecir_una(fila)
            except api.ApiError as error:
                st.error(error.mensaje, icon=":material/error:")
            else:
                modal_un_par(fila, respuesta)
    with varios:
        filas = matriz_pares()
        if filas is not None:
            try:
                with st.spinner("Consultando el servicio de predicción…"):
                    respuesta = api.predecir_varias(filas)
            except api.ApiError as error:
                st.error(error.mensaje, icon=":material/error:")
            else:
                modal_varios_pares(filas, respuesta)
