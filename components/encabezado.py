"""Encabezado con el logo de la universidad y estilos de marca."""

import streamlit as st

from components.tema import colores, tema_activo
from core import config


def aplicar_estilo_marca() -> None:
    """Inyecta los detalles de identidad que ``config.toml`` no cubre.

    - Títulos en azul marino (claro) con una línea dorada debajo.
    - Subtítulos con una barra dorada a la izquierda.
    - KPIs con borde superior dorado.
    - Texto oscuro en los botones primarios con fondo claro (dorado en la
      barra lateral, celeste en el tema oscuro), para que se lean bien.
    """
    paleta = colores()
    oscuro = tema_activo() == "dark"
    dorado = config.DORADO_GALILEO
    titulo = paleta["texto"] if oscuro else config.AZUL_GALILEO
    texto_primario_main = config.AZUL_GALILEO if oscuro else "#ffffff"
    st.markdown(
        f"""
        <style>
        h1 {{
            color: {titulo} !important;
            border-bottom: 3px solid {dorado};
            padding-bottom: 0.35rem !important;
        }}
        [data-testid="stMain"] h3 {{
            color: {titulo} !important;
            border-left: 4px solid {dorado};
            padding-left: 0.6rem !important;
        }}
        [data-testid="stMetric"] {{
            border-top: 3px solid {dorado} !important;
        }}
        [data-testid="stSidebar"] button[kind="primary"] p {{
            color: #1a1a1a !important;
            font-weight: 700;
        }}
        [data-testid="stMain"] button[kind="primary"] p {{
            color: {texto_primario_main} !important;
        }}
        [data-testid="stMain"] [data-baseweb="tag"] span {{
            color: {texto_primario_main} !important;
        }}
        [data-testid="stMain"] h1 + div [data-testid="stCaptionContainer"],
        [data-testid="stHeadingWithActionElements"] + div {{
            margin-top: 0.4rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def encabezado(titulo: str, descripcion: str) -> None:
    """Título de la vista a la izquierda y logo a la derecha.

    Args:
        titulo: Título principal de la vista.
        descripcion: Frase corta bajo el título.
    """
    col_texto, col_logo = st.columns([5, 1.4], vertical_alignment="center")
    with col_texto:
        st.title(titulo)
        st.caption(descripcion)
    with col_logo:
        st.image(str(config.ARCHIVO_LOGO), width="stretch")
