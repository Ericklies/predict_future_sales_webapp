"""Fila de KPIs del Dashboard."""

import streamlit as st


def _variacion(valor: float, total: float) -> str | None:
    """Variación porcentual del valor filtrado contra el total.

    Args:
        valor: KPI con filtros.
        total: KPI sin filtros.

    Returns:
        Texto para el ``delta`` de ``st.metric`` o ``None``.
    """
    if not total:
        return None
    return f"{(valor / total - 1) * 100:+.1f} % vs total"


def fila_kpis(
    filtrado: dict[str, float | str],
    total: dict[str, float | str],
    filtros_activos: bool,
) -> None:
    """Dibuja los cuatro KPIs; con filtros, muestra la variación.

    Args:
        filtrado: KPIs con los filtros aplicados.
        total: KPIs de todo el histórico.
        filtros_activos: Si hay algún filtro aplicado.
    """

    def delta(clave: str) -> str | None:
        if not filtros_activos:
            return None
        return _variacion(float(filtrado[clave]), float(total[clave]))

    columnas = st.columns(4)
    with columnas[0]:
        st.metric(
            "Unidades vendidas",
            f"{filtrado['unidades']:,.0f}",
            delta=delta("unidades"),
            border=True,
            help="Unidades netas (incluye devoluciones).",
        )
    with columnas[1]:
        st.metric(
            "Ingresos",
            f"{filtrado['ingresos'] / 1e6:,.1f} M RUB",
            delta=delta("ingresos"),
            border=True,
            help="Suma de unidades × precio, en rublos.",
        )
    with columnas[2]:
        st.metric(
            "Ventas mensuales promedio",
            f"{filtrado['promedio_mensual']:,.0f} u.",
            delta=delta("promedio_mensual"),
            border=True,
            help="Unidades del periodo / número de meses.",
        )
    with columnas[3]:
        participacion = (
            float(filtrado["unidades_lider"]) / float(total["unidades"])
            if total["unidades"]
            else 0.0
        )
        st.metric(
            "Tienda con más ventas",
            str(filtrado["tienda_lider"]),
            delta=f"{participacion * 100:.1f} % del total"
            if filtros_activos
            else f"{filtrado['unidades_lider']:,.0f} u.",
            delta_color="off",
            border=True,
            help="Tienda con más unidades dentro del filtro.",
        )
