"""Modales (``st.dialog``) con los resultados de predicción."""

from datetime import datetime
from typing import Any

import pandas as pd
import streamlit as st

from components.charts import tabla_resultados_lote
from components.forms import nombres_par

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
