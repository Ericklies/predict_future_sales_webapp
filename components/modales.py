"""Modales (``st.dialog``) con los resultados de predicción."""

from datetime import datetime
from typing import Any

import pandas as pd
import streamlit as st

from components.charts import tabla_resultados_lote
from components.forms import nombres_par
from core import config
from services import data

FORMATO_API: str = "%Y-%m-%d %H:%M:%S"
FORMATO_PANTALLA: str = "%d/%m/%Y - %H:%M:%S"


def fecha_pantalla(timestamp: str | None) -> str:
    """Convierte ``YYYY-MM-DD HH:MM:SS`` a ``dd/mm/aaaa - HH:mm:ss``.

    Args:
        timestamp: Fecha del API.

    Returns:
        Fecha formateada o el texto original si no se puede convertir.
    """
    if not timestamp:
        return "—"
    try:
        return datetime.strptime(timestamp, FORMATO_API).strftime(
            FORMATO_PANTALLA
        )
    except ValueError:
        return timestamp


@st.dialog("Resultado de la predicción")
def modal_un_par(fila: dict[str, Any], respuesta: dict[str, Any]) -> None:
    """Modal con la predicción de un par.

    Args:
        fila: Fila enviada.
        respuesta: Respuesta de ``/predict_one_row``.
    """
    tienda, producto = nombres_par(fila)
    st.markdown(f"**Tienda:** {tienda}  \n**Producto:** {producto}")
    st.metric(
        "Ventas estimadas para noviembre 2015",
        f"{respuesta['item_cnt_month']:.2f} unidades",
    )
    st.markdown(
        f"**Fecha y hora:** {fecha_pantalla(respuesta.get('timestamp'))}  \n"
        f"**UUID de la solicitud:** `{respuesta['uuid']}`"
    )


@st.dialog("Resultados de la predicción", width="large")
def modal_varios_pares(
    filas: list[dict[str, Any]], respuesta: list[dict[str, Any]]
) -> None:
    """Modal con la tabla de resultados por par.

    Args:
        filas: Filas enviadas, en orden.
        respuesta: Respuesta de ``/predict_multiple_rows``.
    """
    registros = []
    for indice, (fila, item) in enumerate(zip(filas, respuesta, strict=True)):
        tienda, producto = nombres_par(fila)
        registros.append(
            {
                "Par": f"Par {indice + 1}",
                "Tienda": tienda,
                "Producto": producto,
                "Predicción": item.get("item_cnt_month"),
                "Error": item.get("error") or "",
                "Fecha": fecha_pantalla(item.get("timestamp")),
                "UUID": item.get("uuid"),
            }
        )
    tabla = pd.DataFrame(registros)
    con_error = int(tabla["Error"].astype(bool).sum())
    if con_error:
        st.warning(f"{con_error} par(es) con error (filas resaltadas).")
    else:
        st.success("Todos los pares se predijeron correctamente.")
    st.dataframe(
        tabla_resultados_lote(tabla, "Error"),
        hide_index=True,
        width="stretch",
        column_config={
            "Predicción": st.column_config.NumberColumn(
                "Predicción (unidades)", format="%.2f"
            ),
        },
    )


# Columnas de las tablas de desglose: nivel → encabezado.
NIVELES_DESGLOSE: dict[str, str] = {
    "tienda": "Por tienda",
    "familia": "Por categoría principal",
    "subcategoria": "Por categoría 2",
    "producto": "Productos principales",
}


def _tabla_desglose(tabla: pd.DataFrame, nivel: str) -> None:
    """Tabla de un nivel del desglose con barra de participación.

    Args:
        tabla: Salida de ``data.desglose``.
        nivel: Columna del nivel.
    """
    st.dataframe(
        tabla[[nivel, "prediccion", "participacion", "oct_2015", "pares"]],
        hide_index=True,
        width="stretch",
        column_config={
            nivel: st.column_config.TextColumn(config.COLUMNAS_ES[nivel]),
            "prediccion": st.column_config.NumberColumn(
                "Nov-2015 estimado (unid.)", format="%,.1f"
            ),
            "participacion": st.column_config.ProgressColumn(
                "% del total", format="percent", min_value=0, max_value=1
            ),
            "oct_2015": st.column_config.NumberColumn(
                "Oct-2015 real (unid.)", format="%,.0f"
            ),
            "pares": st.column_config.NumberColumn("Pares", format="%,d"),
        },
    )


@st.dialog("Predicción total", width="large")
def modal_total(
    resultados: pd.DataFrame, alcance: str, solicitudes: int
) -> None:
    """Modal con la suma de las predicciones de la selección.

    Args:
        resultados: Salida de ``data.consolidar_resultados``.
        alcance: Descripción de la selección.
        solicitudes: Número de llamadas hechas al API.
    """
    validos = resultados["prediccion"].notna()
    total = float(resultados.loc[validos, "prediccion"].sum())
    octubre = float(resultados["lag_1"].sum())
    errores = int((~validos).sum())

    st.markdown(f"**Selección:** {alcance}")
    col_total, col_pares, col_octubre = st.columns(3)
    col_total.metric("Ventas estimadas nov-2015", f"{total:,.1f} unidades")
    col_pares.metric("Pares predichos", f"{int(validos.sum()):,}")
    col_octubre.metric(
        "Ventas reales oct-2015",
        f"{octubre:,.0f} unidades",
        delta=(
            None
            if not octubre
            else f"{(total - octubre) / octubre:+.1%} nov vs oct"
        ),
        delta_color="off",
        help="Suma del historial recortado a [0, 20] por par.",
    )
    if errores:
        st.warning(f"{errores:,} par(es) con error no se sumaron (ver CSV).")
    ultimo = resultados["timestamp"].dropna()
    st.markdown(
        f"**Fecha y hora:** "
        f"{fecha_pantalla(ultimo.iloc[-1] if len(ultimo) else None)}  \n"
        f"**Solicitudes al API:** {solicitudes:,} "
        f"(una por cada {config.TAMANO_LOTE:,} pares como máximo)"
    )

    pestanas = st.tabs(list(NIVELES_DESGLOSE.values()))
    for pestana, nivel in zip(pestanas, NIVELES_DESGLOSE, strict=True):
        with pestana:
            top = config.TOP_N_CONSOLIDADO if nivel == "producto" else None
            if top:
                st.caption(f"Los {top} productos con mayor predicción.")
            _tabla_desglose(data.desglose(resultados, nivel, top), nivel)

    csv = resultados[
        ["shop_id", "item_id", "prediccion", "error", "uuid", "timestamp"]
    ].rename(columns={"prediccion": "item_cnt_month"})
    st.download_button(
        "Descargar detalle por par (CSV)",
        csv.to_csv(index=False).encode("utf-8"),
        file_name="prediccion_total_nov2015.csv",
        mime="text/csv",
        icon=":material/download:",
        on_click="ignore",
    )
