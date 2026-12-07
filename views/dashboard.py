"""Vista Dashboard: analítica de las ventas históricas (sin API)."""

import pandas as pd
import streamlit as st

from components import charts
from components.encabezado import encabezado
from components.filtros import fila_filtros
from components.kpis import fila_kpis
from core import config
from services import data
from services.data import Filtros


def mostrar_dashboard() -> None:
    """Arma la pantalla del Dashboard: filtros, KPIs, gráficas y tabla."""
    encabezado(
        "Dashboard de ventas",
        "Ventas mensuales netas de enero 2013 a octubre 2015. Funciona sin "
        "el servicio de predicción.",
    )

    ventas = data.cargar_ventas()
    tiendas = data.cargar_tiendas()
    categorias = data.cargar_categorias()

    filtros, metrica = fila_filtros(ventas, tiendas, categorias)
    bloques = ventas["date_block_num"]
    activos = filtros.activos(int(bloques.min()), int(bloques.max()))
    filtrado = data.filtrar(ventas, filtros)

    if filtrado.empty:
        st.info("No hay ventas para la combinación de filtros elegida.")
        return

    fila_kpis(
        data.calcular_kpis(filtrado), data.calcular_kpis(ventas), activos
    )
    etiqueta = charts.ETIQUETA_METRICA[metrica].lower()

    st.subheader("1. Evolución mensual de las ventas")
    st.caption(
        "Picos en diciembre de cada año y tendencia anual a la baja, como "
        "se vio en el EDA."
    )
    charts.mostrar(
        charts.serie_tiempo(data.serie_mensual(filtrado), metrica),
        "g_serie",
    )

    st.subheader("2. Ventas por tienda")
    st.caption(f"Tiendas ordenadas por {etiqueta}.")
    charts.mostrar(
        charts.barras_horizontales(
            data.por_dimension(filtrado, "tienda", metrica),
            "tienda",
            metrica,
        ),
        "g_tiendas",
    )

    _seccion_categorias(filtrado, filtros, metrica, etiqueta)

    st.subheader("4. Heatmap por mes")
    dimension = st.segmented_control(
        "Filas del heatmap",
        options=["tienda", "familia", "categoria"],
        format_func={
            "tienda": "Tienda",
            "familia": "Categoría principal",
            "categoria": "Categoría",
        }.get,
        default="tienda",
        key="heatmap_dimension",
    )
    dimension = dimension or "tienda"
    nombre_dim = config.COLUMNAS_ES[dimension]
    st.caption(
        f"{nombre_dim} × mes (las {config.TOP_N_GRAFICAS + 5} con más "
        f"{etiqueta}). Las celdas en blanco o claras son meses sin ventas "
        "(tiendas que abrieron o cerraron)."
    )
    charts.mostrar(
        charts.heatmap(
            data.matriz_heatmap(
                filtrado, dimension, metrica, config.TOP_N_GRAFICAS + 5
            ),
            metrica,
            nombre_dim,
        ),
        "g_heatmap",
    )

    st.subheader("5. Estacionalidad")
    st.caption(
        "Promedio de los totales de cada mes del año. Noviembre y "
        "diciembre solo promedian 2013 y 2014."
    )
    charts.mostrar(
        charts.estacionalidad(data.estacionalidad(filtrado)), "g_estacional"
    )

    with st.expander(f"Ver datos filtrados ({len(filtrado):,} filas)"):
        st.dataframe(
            data.tabla_negocio(filtrado),
            hide_index=True,
            width="stretch",
            column_config={
                "Ingresos (RUB)": st.column_config.NumberColumn(
                    format="%,.0f"
                ),
                "Unidades vendidas": st.column_config.NumberColumn(
                    format="%,d"
                ),
            },
        )


def _seccion_categorias(
    filtrado: pd.DataFrame, filtros: Filtros, metrica: str, etiqueta: str
) -> None:
    """Gráfica 3: categoría principal → categoría 2 → productos.

    Dos selectores permiten bajar de nivel: al elegir una categoría
    principal, las gráficas de categoría 2 y de productos se restringen a
    ella; al elegir una categoría 2, la de productos se restringe más.

    Args:
        filtrado: Ventas con los filtros de la fila superior.
        filtros: Filtros activos (para la tabla de productos).
        metrica: ``unidades`` o ``ingresos``.
        etiqueta: Nombre de la métrica en minúsculas.
    """
    st.subheader("3. Ventas por categoría y productos más vendidos")
    col_principal, col_segunda = st.columns(2)
    with col_principal:
        familia = st.selectbox(
            "Categoría principal",
            data.opciones_jerarquia(filtrado, metrica),
            key="jerarquia_familia",
            help="Ej.: Cine, Juegos PC, Música.",
        )
    with col_segunda:
        opciones_2 = (
            [data.TODAS]
            if familia == data.TODAS
            else data.opciones_jerarquia(filtrado, metrica, familia)
        )
        segunda = st.selectbox(
            "Categoría 2",
            opciones_2,
            key=f"jerarquia_segunda_{familia}",
            disabled=familia == data.TODAS,
            help="Ej.: DVD, Ediciones estándar, CD de producción local.",
        )

    st.markdown("**3.1 Categoría principal**")
    st.caption(
        f"Total de {etiqueta} por categoría principal"
        + ("." if familia == data.TODAS else f"; resaltada: {familia}.")
    )
    charts.mostrar(
        charts.barras_horizontales(
            data.por_dimension(filtrado, "familia", metrica),
            "familia",
            metrica,
            resaltar=None if familia == data.TODAS else familia,
        ),
        "g_familias",
    )

    en_familia = data.filtrar_jerarquia(filtrado, familia, data.TODAS)
    st.markdown("**3.2 Categoría 2**")
    st.caption(
        f"Las {config.TOP_N_GRAFICAS} categorías 2 con más {etiqueta}"
        + ("" if familia == data.TODAS else f" dentro de {familia}")
        + "."
    )
    charts.mostrar(
        charts.barras_horizontales(
            data.por_categoria_2(en_familia, familia, metrica),
            "categoria_2",
            metrica,
            resaltar=(
                None
                if segunda == data.TODAS or familia == data.TODAS
                else segunda
            ),
        ),
        "g_categoria_2",
    )

    alcance = (
        "todas las categorías"
        if familia == data.TODAS
        else familia
        if segunda == data.TODAS
        else f"{familia} › {segunda}"
    )
    st.markdown("**3.3 Productos más vendidos**")
    st.caption(
        f"Los {config.TOP_N_GRAFICAS} productos con más {etiqueta} en "
        f"{alcance}."
    )
    productos = data.top_productos(
        data.cargar_top_productos(), filtros, metrica, familia, segunda
    )
    if productos.empty:
        st.info("Sin productos para esta selección.")
        return
    charts.mostrar(
        charts.barras_horizontales(productos, "producto", metrica),
        "g_productos",
    )
