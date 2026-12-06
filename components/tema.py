"""Detección del tema activo y colores asociados."""

import streamlit as st

from core import config


def tema_activo() -> str:
    """Tipo de tema que ve el usuario.

    Usa ``st.context.theme.type`` (Streamlit ≥ 1.46) y, si no está
    disponible, ``theme.base`` de la configuración.

    Returns:
        ``"light"`` o ``"dark"``.
    """
    try:
        tipo = st.context.theme.type
    except AttributeError:
        tipo = None
    if tipo in ("light", "dark"):
        return tipo
    return "dark" if st.get_option("theme.base") == "dark" else "light"


def colores() -> dict[str, str | list[str]]:
    """Paleta del tema activo.

    Returns:
        Diccionario de ``config.PALETA`` para el tema actual.
    """
    return config.PALETA[tema_activo()]
