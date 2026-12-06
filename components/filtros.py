"""Fila horizontal de filtros del Dashboard."""

import pandas as pd
import streamlit as st

from services.data import Filtros, etiqueta_periodo


def fila_filtros(
    ventas: pd.DataFrame,
    tiendas: pd.DataFrame,
    categorias: pd.DataFrame,
) -> tuple[Filtros, str]:
    """Dibuja los filtros en una sola fila y devuelve la selección.

    Args:
        ventas: Ventas completas (para el rango de meses).
        tiendas: Catálogo de tiendas.
        categorias: Catálogo de categorías.

    Returns:
        Filtros elegidos y la métrica (``unidades`` o ``ingresos``).
    """
    nombres_tienda = dict(zip(tiendas.shop_id, tiendas.tienda, strict=True))
    nombres_categoria = dict(
        zip(categorias.item_category_id, categorias.categoria, strict=True)
    )
    bloques = sorted(ventas["date_block_num"].unique().tolist())

    col_tienda, col_categoria, col_fecha, col_metrica = st.columns(
        [3, 3, 3, 2.2], vertical_alignment="bottom"
    )
    with col_tienda:
        elegidas = st.multiselect(
            "Tienda",
            options=list(nombres_tienda),
            format_func=nombres_tienda.get,
            placeholder="Todas las tiendas",
            key="filtro_tiendas",
        )
    with col_categoria:
        cats = st.multiselect(
            "Categoría de producto",
            options=list(nombres_categoria),
            format_func=nombres_categoria.get,
            placeholder="Todas las categorías",
            key="filtro_categorias",
        )
    with col_fecha:
        inicio, fin = st.select_slider(
            "Rango de meses",
            options=bloques,
            value=(bloques[0], bloques[-1]),
            format_func=etiqueta_periodo,
            key="filtro_meses",
        )
    with col_metrica:
        metrica = st.segmented_control(
            "Métrica",
            options=["unidades", "ingresos"],
            format_func={"unidades": "Unidades", "ingresos": "Ingresos"}.get,
            default="unidades",
            key="filtro_metrica",
        )
    filtros = Filtros(
        tiendas=[int(t) for t in elegidas],
        categorias=[int(c) for c in cats],
        bloque_inicio=int(inicio),
        bloque_fin=int(fin),
    )
    return filtros, metrica or "unidades"
