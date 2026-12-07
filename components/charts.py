"""Gráficas Plotly del Dashboard, ajustadas al tema activo.

Reglas de estilo: un solo eje Y por gráfica, marcas delgadas, rejilla
discreta, tooltips en todas las marcas y colores tomados de la paleta del
tema (``core.config.PALETA``).
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from pandas.io.formats.style import Styler
from plotly.subplots import make_subplots

from components.tema import colores
from core import config

ETIQUETA_METRICA: dict[str, str] = {
    "unidades": "Unidades vendidas",
    "ingresos": "Ingresos (RUB)",
}
FORMATO_METRICA: dict[str, str] = {"unidades": ",.0f", "ingresos": ",.0f"}


def _estilizar(figura: go.Figure, alto: int = 380) -> go.Figure:
    """Aplica la plantilla del tema activo a una figura.

    Args:
        figura: Figura de Plotly.
        alto: Altura en píxeles.

    Returns:
        La misma figura con fondo, fuentes, rejilla y tooltip del tema.
    """
    paleta = colores()
    figura.update_layout(
        height=alto,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": paleta["texto"], "size": 13},
        margin={"l": 70, "r": 20, "t": 40, "b": 50},
        hoverlabel={
            "bgcolor": paleta["superficie"],
            "font_color": paleta["texto"],
            "bordercolor": paleta["grilla"],
        },
        showlegend=False,
    )
    figura.update_xaxes(
        gridcolor=paleta["grilla"],
        linecolor=paleta["grilla"],
        zerolinecolor=paleta["grilla"],
        tickfont={"color": paleta["texto_secundario"]},
        automargin=True,
    )
    figura.update_yaxes(
        gridcolor=paleta["grilla"],
        linecolor=paleta["grilla"],
        zerolinecolor=paleta["grilla"],
        tickfont={"color": paleta["texto_secundario"]},
        automargin=True,
        tickformat=",.0f",
    )
    return figura


def _mes_es(fecha: pd.Timestamp) -> str:
    """Etiqueta ``mmm-aaaa`` en español.

    Args:
        fecha: Primer día del mes.

    Returns:
        Texto como ``"nov-2015"``.
    """
    return f"{config.MESES_ES[fecha.month - 1]}-{fecha.year}"


def _eje_meses(figura: go.Figure, periodos: list[pd.Timestamp]) -> None:
    """Marca el eje X cada 3 meses con nombres en español.

    Plotly no carga su locale español dentro de Streamlit, así que las
    etiquetas se generan aquí.

    Args:
        figura: Figura con eje X de fechas.
        periodos: Fechas presentes en el eje.
    """
    marcas = [f for f in periodos if (f.month - 1) % 3 == 0]
    figura.update_xaxes(
        tickvals=marcas,
        ticktext=[
            f"{config.MESES_ES[f.month - 1]}<br>{f.year}" for f in marcas
        ],
    )


def mostrar(figura: go.Figure, clave: str) -> None:
    """Dibuja una figura a todo el ancho con el estilo propio.

    Args:
        figura: Figura ya estilizada.
        clave: Clave única del elemento.
    """
    st.plotly_chart(
        figura,
        theme=None,
        key=clave,
        config={"displaylogo": False, "locale": "es"},
    )


def serie_tiempo(serie: pd.DataFrame, metrica: str) -> go.Figure:
    """Evolución mensual de la métrica.

    Args:
        serie: Salida de ``services.data.serie_mensual``.
        metrica: ``unidades`` o ``ingresos``.

    Returns:
        Figura de línea.
    """
    paleta = colores()
    figura = go.Figure(
        go.Scatter(
            x=serie["periodo"],
            y=serie[metrica],
            customdata=[_mes_es(f) for f in serie["periodo"]],
            mode="lines+markers",
            line={"color": paleta["primario"], "width": 2},
            marker={
                "size": 8,
                "line": {"width": 2, "color": paleta["superficie"]},
            },
            hovertemplate=(
                f"%{{customdata}}<br>{ETIQUETA_METRICA[metrica]}: "
                f"%{{y:{FORMATO_METRICA[metrica]}}}<extra></extra>"
            ),
        )
    )
    _eje_meses(figura, list(serie["periodo"]))
    figura.update_yaxes(title=ETIQUETA_METRICA[metrica], rangemode="tozero")
    figura.update_layout(hovermode="x unified")
    return _estilizar(figura)


def barras_horizontales(
    datos: pd.DataFrame,
    dimension: str,
    metrica: str,
    resaltar: str | None = None,
) -> go.Figure:
    """Barras horizontales ordenadas de mayor (arriba) a menor.

    Args:
        datos: Totales por dimensión, ya ordenados de mayor a menor.
        dimension: Columna con las etiquetas.
        metrica: ``unidades`` o ``ingresos``.
        resaltar: Etiqueta a destacar; las demás barras se atenúan.

    Returns:
        Figura de barras.
    """
    paleta = colores()
    opacidad = (
        1.0
        if resaltar is None
        else [1.0 if v == resaltar else 0.3 for v in datos[dimension]]
    )
    figura = go.Figure(
        go.Bar(
            x=datos[metrica],
            y=datos[dimension],
            orientation="h",
            marker={
                "color": paleta["primario"],
                "cornerradius": 4,
                "opacity": opacidad,
            },
            texttemplate=f"%{{x:{FORMATO_METRICA[metrica]}}}",
            textposition="outside",
            textfont={"color": paleta["texto_secundario"], "size": 11},
            cliponaxis=False,
            hovertemplate=(
                f"%{{y}}<br>{ETIQUETA_METRICA[metrica]}: "
                f"%{{x:{FORMATO_METRICA[metrica]}}}<extra></extra>"
            ),
        )
    )
    figura.update_yaxes(autorange="reversed", automargin=True)
    figura.update_xaxes(title=ETIQUETA_METRICA[metrica], showgrid=True)
    figura.update_layout(bargap=0.25)
    alto = max(260, 26 * len(datos) + 80)
    return _estilizar(figura, alto)


def heatmap(matriz: pd.DataFrame, metrica: str, eje_y: str) -> go.Figure:
    """Heatmap dimensión × mes con escala secuencial de un solo tono.

    Args:
        matriz: Salida de ``services.data.matriz_heatmap``.
        metrica: ``unidades`` o ``ingresos``.
        eje_y: Nombre de la dimensión de las filas.

    Returns:
        Figura de heatmap.
    """
    paleta = colores()
    escala = paleta["secuencial"]
    pasos = [i / (len(escala) - 1) for i in range(len(escala))]
    figura = go.Figure(
        go.Heatmap(
            z=matriz.to_numpy(),
            x=list(matriz.columns),
            y=list(matriz.index),
            customdata=[
                [_mes_es(f) for f in matriz.columns] for _ in matriz.index
            ],
            colorscale=list(zip(pasos, escala, strict=True)),
            xgap=2,
            ygap=2,
            colorbar={
                "title": {"text": ETIQUETA_METRICA[metrica], "side": "right"},
                "tickfont": {"color": paleta["texto_secundario"]},
            },
            hovertemplate=(
                f"{eje_y}: %{{y}}<br>Mes: %{{customdata}}<br>"
                f"{ETIQUETA_METRICA[metrica]}: "
                f"%{{z:{FORMATO_METRICA[metrica]}}}<extra></extra>"
            ),
        )
    )
    figura.update_xaxes(showgrid=False)
    _eje_meses(figura, list(matriz.columns))
    figura.update_yaxes(autorange="reversed", automargin=True, showgrid=False)
    alto = max(320, 24 * len(matriz) + 100)
    return _estilizar(figura, alto)


def estacionalidad(resumen: pd.DataFrame) -> go.Figure:
    """Promedio por mes del año en dos paneles (unidades e ingresos).

    Dos paneles con eje propio en lugar de doble eje Y.

    Args:
        resumen: Salida de ``services.data.estacionalidad``.

    Returns:
        Figura con dos filas.
    """
    paleta = colores()
    figura = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.12,
        subplot_titles=(
            "Unidades promedio por mes",
            "Ingresos promedio por mes (RUB)",
        ),
    )
    for fila, metrica, color in (
        (1, "unidades", paleta["primario"]),
        (2, "ingresos", paleta["acento"]),
    ):
        figura.add_trace(
            go.Bar(
                x=resumen["mes_nombre"],
                y=resumen[metrica],
                customdata=resumen["anios"],
                marker={"color": color, "cornerradius": 4},
                hovertemplate=(
                    f"%{{x}}<br>{ETIQUETA_METRICA[metrica]} promedio: "
                    f"%{{y:{FORMATO_METRICA[metrica]}}}<br>"
                    "Años promediados: %{customdata}<extra></extra>"
                ),
            ),
            row=fila,
            col=1,
        )
    figura.update_layout(bargap=0.25)
    figura.update_annotations(font={"color": colores()["texto"], "size": 13})
    return _estilizar(figura, 520)


def tabla_resultados_lote(tabla: pd.DataFrame, columna_error: str) -> Styler:
    """Colorea las filas con error en la tabla del modal de n pares.

    Args:
        tabla: Resultados por par.
        columna_error: Nombre de la columna de error.

    Returns:
        ``Styler`` listo para ``st.dataframe``.
    """
    fondo = colores()["error_fila"]

    def _pintar(fila: pd.Series) -> list[str]:
        con_error = bool(fila[columna_error])
        estilo = f"background-color: {fondo}" if con_error else ""
        return [estilo] * len(fila)

    return tabla.style.apply(_pintar, axis=1).format(
        {config.COLUMNAS_ES.get("prediccion", "Predicción"): "{:.2f}"},
        na_rep="—",
    )
