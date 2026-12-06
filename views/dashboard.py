"""Vista Dashboard: analítica de las ventas históricas (sin API)."""

import streamlit as st

from components import charts
from components.filtros import fila_filtros
from components.kpis import fila_kpis
from core import config
from services import data


def mostrar_dashboard() -> None:
    """Arma la pantalla del Dashboard: filtros, KPIs, gráficas y tabla."""
    st.title("Dashboard de ventas")
    st.caption(
        "Ventas mensuales netas de enero 2013 a octubre 2015. Funciona sin "
        "el servicio de predicción."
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

    st.subheader("3. Ventas por categoría y productos más vendidos")
    st.caption(f"Las {config.TOP_N_GRAFICAS} categorías con más {etiqueta}.")
    charts.mostrar(
        charts.barras_horizontales(
            data.por_dimension(
                filtrado, "categoria", metrica, config.TOP_N_GRAFICAS
            ),
            "categoria",
            metrica,
        ),
        "g_categorias",
    )
    st.caption(f"Los {config.TOP_N_GRAFICAS} productos con más {etiqueta}.")
    productos = data.top_productos(
        data.cargar_top_productos(), filtros, metrica
    )
    charts.mostrar(
        charts.barras_horizontales(productos, "producto", metrica),
        "g_productos",
    )

    st.subheader("4. Heatmap por mes")
    dimension = st.segmented_control(
        "Filas del heatmap",
        options=["tienda", "categoria"],
        format_func={"tienda": "Tienda", "categoria": "Categoría"}.get,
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
