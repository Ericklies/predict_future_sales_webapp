"""Formularios de Predicción: un par (formulario) y n pares (matriz).

Solo se envían al API las 3 columnas del pipeline (``date_block_num``,
``shop_id``, ``item_id``). El historial y el precio se muestran como
controles deshabilitados: el pipeline los calcula a partir del histórico
(ver ``docs/decisions.md``).
"""

from collections.abc import Callable
from typing import Any

import pandas as pd
import streamlit as st

from core import config
from services import data

# Variables informativas: (clave en pares_test, etiqueta, tipo).
VARIABLES_HISTORIAL: tuple[tuple[str, str, str], ...] = (
    ("lag_1", "Ventas hace 1 mes (oct-2015)", "continua"),
    ("lag_2", "Ventas hace 2 meses", "continua"),
    ("lag_3", "Ventas hace 3 meses", "continua"),
    ("lag_6", "Ventas hace 6 meses", "continua"),
    ("lag_12", "Ventas hace 12 meses (nov-2014)", "continua"),
    ("media_3", "Promedio últimos 3 meses", "continua"),
    ("media_6", "Promedio últimos 6 meses", "continua"),
    ("meses_desde_primera_venta", "Meses desde la primera venta", "conteo"),
)
AYUDA_CALCULADO: str = (
    "Calculado automáticamente desde el histórico (unidades recortadas a "
    "[0, 20]). No se envía: el API lo recalcula."
)


def _rangos_observados() -> dict[str, tuple[float, float]]:
    """Rango observado de cada variable en los pares de test.

    Returns:
        Diccionario variable → (mínimo, máximo).
    """
    pares = data.cargar_pares_test()
    columnas = [v[0] for v in VARIABLES_HISTORIAL] + ["precio_mes_anterior"]
    return {
        c: (float(pares[c].min()), float(pares[c].max())) for c in columnas
    }


def _formato(tabla: pd.DataFrame, id_col: str, txt_col: str) -> Callable:
    """Función ``format_func`` que muestra ``Nombre (ID)``.

    Args:
        tabla: Catálogo.
        id_col: Columna del ID.
        txt_col: Columna con la etiqueta.

    Returns:
        Función ID → etiqueta.
    """
    nombres = dict(zip(tabla[id_col], tabla[txt_col], strict=True))
    return lambda valor: nombres.get(valor, str(valor))


def _asegurar_opcion(clave: str, opciones: list[int]) -> None:
    """Evita que un selectbox conserve un valor fuera de sus opciones.

    Args:
        clave: Clave en ``st.session_state``.
        opciones: Opciones válidas actuales.
    """
    if st.session_state.get(clave) not in opciones:
        st.session_state[clave] = opciones[0]


def celda_categoria(sufijo: str, compacto: bool = False) -> int:
    """Selector de categoría (filtra los productos del mismo par).

    Args:
        sufijo: Sufijo único de las claves del par.
        compacto: Oculta la etiqueta (para la matriz).

    Returns:
        ``item_category_id`` elegido.
    """
    categorias = data.opciones_prediccion()["categorias"]
    ids = categorias.item_category_id.tolist()
    _asegurar_opcion(f"cat_{sufijo}", ids)
    return int(
        st.selectbox(
            "Categoría",
            ids,
            format_func=_formato(categorias, "item_category_id", "categoria"),
            key=f"cat_{sufijo}",
            label_visibility="collapsed" if compacto else "visible",
        )
    )


def celda_tienda(sufijo: str, compacto: bool = False) -> int:
    """Selector de tienda (solo tiendas de test.csv).

    Args:
        sufijo: Sufijo único de las claves del par.
        compacto: Oculta la etiqueta (para la matriz).

    Returns:
        ``shop_id`` elegido.
    """
    tiendas = data.opciones_prediccion()["tiendas"]
    ids = tiendas.shop_id.tolist()
    _asegurar_opcion(f"tienda_{sufijo}", ids)
    return int(
        st.selectbox(
            "Tienda",
            ids,
            format_func=_formato(tiendas, "shop_id", "tienda"),
            key=f"tienda_{sufijo}",
            label_visibility="collapsed" if compacto else "visible",
        )
    )


def celda_producto(sufijo: str, categoria: int, compacto: bool = False) -> int:
    """Selector de producto restringido a la categoría elegida.

    Args:
        sufijo: Sufijo único de las claves del par.
        categoria: ``item_category_id`` elegido en el mismo par.
        compacto: Oculta la etiqueta (para la matriz).

    Returns:
        ``item_id`` elegido.
    """
    productos = data.opciones_prediccion()["productos"]
    de_categoria = productos.loc[productos.item_category_id.eq(categoria)]
    ids = de_categoria.item_id.tolist()
    _asegurar_opcion(f"producto_{sufijo}", ids)
    return int(
        st.selectbox(
            "Producto",
            ids,
            format_func=_formato(de_categoria, "item_id", "producto"),
            key=f"producto_{sufijo}",
            label_visibility="collapsed" if compacto else "visible",
            help=None if compacto else "Escribe para buscar por nombre o ID.",
        )
    )


def selector_par(sufijo: str) -> dict[str, int]:
    """Selectores de categoría, tienda y producto (solo pares de test).

    La categoría filtra la lista de productos, así no se puede elegir
    una combinación producto-categoría imposible.

    Args:
        sufijo: Sufijo único para las claves de los widgets.

    Returns:
        ``item_category_id``, ``shop_id`` e ``item_id`` elegidos.
    """
    categoria = celda_categoria(sufijo)
    tienda = celda_tienda(sufijo)
    producto = celda_producto(sufijo, categoria)
    return {
        "item_category_id": categoria,
        "shop_id": tienda,
        "item_id": producto,
    }


def iniciar_par(sufijo: str) -> None:
    """Carga la combinación típica en los widgets de un par.

    Args:
        sufijo: Sufijo de las claves del par.
    """
    tipico = data.par_tipico()
    st.session_state[f"cat_{sufijo}"] = tipico["item_category_id"]
    st.session_state[f"tienda_{sufijo}"] = tipico["shop_id"]
    st.session_state[f"producto_{sufijo}"] = tipico["item_id"]


def _valor_slider(valor: float, rango: tuple[float, float]) -> float:
    """Ajusta un valor al rango del slider.

    Args:
        valor: Valor calculado.
        rango: (mínimo, máximo) observado.

    Returns:
        Valor dentro del rango.
    """
    return float(min(max(valor, rango[0]), rango[1]))


def formulario_un_par() -> dict[str, Any] | None:
    """Formulario de una combinación con secciones plegables.

    Returns:
        Fila lista para el API si el usuario presionó "Predecir" y pasó
        las validaciones; si no, ``None``.
    """
    if "cat_uno" not in st.session_state:
        iniciar_par("uno")
    rangos = _rangos_observados()

    with st.expander(
        "Tienda y producto", expanded=True, icon=":material/store:"
    ):
        par = selector_par("uno")
    with st.expander("Mes a predecir", expanded=True, icon=":material/event:"):
        st.selectbox(
            "Mes",
            [config.ETIQUETA_MES_PREDICCION],
            disabled=True,
            help="La app solo predice noviembre 2015 (mes 34 de Kaggle).",
        )
    historial = data.historial_par(par["shop_id"], par["item_id"])
    with st.expander(
        "Historial de ventas (calculado)", icon=":material/history:"
    ):
        st.caption(AYUDA_CALCULADO)
        if historial is not None:
            columnas = st.columns(2)
            for posicion, (clave, nombre, tipo) in enumerate(
                VARIABLES_HISTORIAL
            ):
                with columnas[posicion % 2]:
                    if tipo == "continua":
                        st.slider(
                            nombre,
                            *rangos[clave],
                            value=_valor_slider(
                                historial[clave], rangos[clave]
                            ),
                            disabled=True,
                            key=f"uno_{clave}_{par['shop_id']}_{par['item_id']}",
                        )
                    else:
                        st.number_input(
                            nombre,
                            value=int(historial[clave]),
                            disabled=True,
                            key=f"uno_{clave}_{par['shop_id']}_{par['item_id']}",
                        )
    with st.expander("Precio", icon=":material/payments:"):
        _mostrar_precio(historial, rangos["precio_mes_anterior"], par)

    errores = validar_par(par, historial)
    for error in errores:
        st.error(error)
    pulsado = st.button(
        "Predecir",
        type="primary",
        icon=":material/play_arrow:",
        disabled=bool(errores),
    )
    if not pulsado:
        return None
    return {
        "date_block_num": config.MES_PREDICCION,
        "shop_id": par["shop_id"],
        "item_id": par["item_id"],
    }


def _mostrar_precio(
    historial: dict[str, float] | None,
    rango: tuple[float, float],
    par: dict[str, int],
) -> None:
    """Muestra el precio del mes anterior o "No disponible".

    Args:
        historial: Historial del par.
        rango: Rango observado del precio.
        par: Par elegido (para la clave del widget).
    """
    precio = None if historial is None else historial["precio_mes_anterior"]
    if precio is None or precio != precio:
        st.selectbox(
            "Precio promedio del producto en oct-2015 (RUB)",
            ["NA"],
            format_func=lambda _: "No disponible",
            disabled=True,
            key=f"precio_na_{par['shop_id']}_{par['item_id']}",
            help=(
                "El producto no se vendió en octubre 2015; el pipeline "
                "imputa la mediana."
            ),
        )
        return
    st.slider(
        "Precio promedio del producto en oct-2015 (RUB)",
        *rango,
        value=_valor_slider(precio, rango),
        disabled=True,
        key=f"precio_{par['shop_id']}_{par['item_id']}",
        help=AYUDA_CALCULADO,
    )


def validar_par(
    par: dict[str, int], historial: dict[str, float] | None
) -> list[str]:
    """Validaciones de coherencia antes de llamar al API.

    Args:
        par: Selección del usuario.
        historial: Historial del par (``None`` si no es par de test).

    Returns:
        Lista de mensajes de error (vacía si todo es válido).
    """
    errores = []
    if not data.es_par_test(par["shop_id"], par["item_id"]):
        errores.append(
            "La combinación tienda-producto no pertenece a test.csv."
        )
    productos = data.cargar_productos().set_index("item_id")
    categoria_real = productos.loc[par["item_id"], "item_category_id"]
    if int(categoria_real) != par["item_category_id"]:
        errores.append("El producto no pertenece a la categoría elegida.")
    if historial is not None:
        if any(historial[c] < 0 for c, _, _ in VARIABLES_HISTORIAL):
            errores.append("El historial de ventas no puede ser negativo.")
        precio = historial["precio_mes_anterior"]
        if precio == precio and precio <= 0:
            errores.append("El precio debe ser mayor que 0.")
    return errores


# ---------------------------------------------------------------------------
# Matriz de n pares
# ---------------------------------------------------------------------------
def _sufijo(indice: int) -> str:
    """Sufijo de las claves del par ``indice``.

    Args:
        indice: Posición del par (0..7).

    Returns:
        Sufijo único.
    """
    return f"par{indice}"


def botones_pares() -> int:
    """Botones ``+`` y ``-`` y número de pares actual.

    Returns:
        Número de pares (1 a ``MAX_PARES``).
    """
    if "n_pares" not in st.session_state:
        st.session_state["n_pares"] = 2
        for indice in range(2):
            iniciar_par(_sufijo(indice))
    n_pares = st.session_state["n_pares"]

    col_mas, col_menos, col_info = st.columns([1, 1, 6])
    with col_mas:
        if st.button(
            "+",
            help="Agrega un par típico al final.",
            disabled=n_pares >= config.MAX_PARES,
            width="stretch",
        ):
            iniciar_par(_sufijo(n_pares))
            st.session_state["n_pares"] = n_pares + 1
            st.rerun()
    with col_menos:
        if st.button(
            "−",
            help="Quita el último par.",
            disabled=n_pares <= config.MIN_PARES,
            width="stretch",
        ):
            st.session_state["n_pares"] = n_pares - 1
            st.rerun()
    with col_info:
        st.caption(
            f"{n_pares} de {config.MAX_PARES} pares. Cada columna es un par "
            "tienda-producto."
        )
    return st.session_state["n_pares"]


def _fila_matriz(etiqueta: str, n_pares: int) -> list:
    """Crea una fila de la matriz: etiqueta + una celda por par.

    Args:
        etiqueta: Nombre de la variable.
        n_pares: Número de columnas de pares.

    Returns:
        Lista de contenedores de celda (uno por par).
    """
    columnas = st.columns([1.4] + [1] * n_pares, vertical_alignment="center")
    columnas[0].markdown(f"**{etiqueta}**")
    return columnas[1:]


def matriz_pares() -> list[dict[str, Any]] | None:
    """Matriz variables × pares con secciones plegables.

    Returns:
        Filas listas para el API si se presionó "Predecir n pares" y todo
        es válido; si no, ``None``.
    """
    n_pares = botones_pares()
    encabezado = _fila_matriz("Variable", n_pares)
    for indice, celda in enumerate(encabezado):
        celda.markdown(f"**Par {indice + 1}**")

    sufijos = [_sufijo(i) for i in range(n_pares)]
    categorias: list[int] = []
    tiendas: list[int] = []
    productos: list[int] = []
    with st.expander(
        "Tienda y producto", expanded=True, icon=":material/store:"
    ):
        celdas = _fila_matriz("Categoría", n_pares)
        for sufijo, celda in zip(sufijos, celdas, strict=True):
            with celda:
                categorias.append(celda_categoria(sufijo, compacto=True))
        celdas = _fila_matriz("Tienda", n_pares)
        for sufijo, celda in zip(sufijos, celdas, strict=True):
            with celda:
                tiendas.append(celda_tienda(sufijo, compacto=True))
        celdas = _fila_matriz("Producto", n_pares)
        for sufijo, categoria, celda in zip(
            sufijos, categorias, celdas, strict=True
        ):
            with celda:
                productos.append(
                    celda_producto(sufijo, categoria, compacto=True)
                )
    pares = [
        {"item_category_id": c, "shop_id": t, "item_id": p}
        for c, t, p in zip(categorias, tiendas, productos, strict=True)
    ]

    with st.expander("Mes a predecir", expanded=True, icon=":material/event:"):
        for celda in _fila_matriz("Mes", n_pares):
            celda.markdown(config.ETIQUETA_MES_PREDICCION)

    historiales = [
        data.historial_par(p["shop_id"], p["item_id"]) for p in pares
    ]
    with st.expander(
        "Historial de ventas (calculado)", icon=":material/history:"
    ):
        st.caption(AYUDA_CALCULADO)
        for clave, nombre, tipo in VARIABLES_HISTORIAL:
            celdas = _fila_matriz(nombre, n_pares)
            for indice, celda in enumerate(celdas):
                historial = historiales[indice]
                valor = 0.0 if historial is None else historial[clave]
                with celda:
                    st.number_input(
                        nombre,
                        value=int(valor) if tipo == "conteo" else float(valor),
                        disabled=True,
                        label_visibility="collapsed",
                        key=(
                            f"m_{clave}_{indice}_{pares[indice]['shop_id']}_"
                            f"{pares[indice]['item_id']}"
                        ),
                    )
    with st.expander("Precio", icon=":material/payments:"):
        celdas = _fila_matriz("Precio oct-2015 (RUB)", n_pares)
        for indice, celda in enumerate(celdas):
            historial = historiales[indice]
            precio = (
                None if historial is None else historial["precio_mes_anterior"]
            )
            texto = (
                "No disponible"
                if precio is None or precio != precio
                else f"{precio:,.2f}"
            )
            celda.markdown(texto)

    errores = []
    for indice, (par, historial) in enumerate(
        zip(pares, historiales, strict=True)
    ):
        errores += [
            f"Par {indice + 1}: {e}" for e in validar_par(par, historial)
        ]
    for error in errores:
        st.error(error)

    pulsado = st.button(
        f"Predecir {n_pares} pares",
        type="primary",
        icon=":material/play_arrow:",
        disabled=bool(errores),
    )
    if not pulsado:
        return None
    return [
        {
            "date_block_num": config.MES_PREDICCION,
            "shop_id": par["shop_id"],
            "item_id": par["item_id"],
        }
        for par in pares
    ]


def nombres_par(fila: dict[str, Any]) -> tuple[str, str]:
    """Etiquetas de tienda y producto de una fila enviada.

    Args:
        fila: Fila enviada al API.

    Returns:
        (tienda, producto) en formato ``Nombre (ID)``.
    """
    tiendas = data.cargar_tiendas().set_index("shop_id")["tienda"]
    productos = data.cargar_productos().set_index("item_id")["producto"]
    return (
        str(tiendas.get(fila["shop_id"], fila["shop_id"])),
        str(productos.get(fila["item_id"], fila["item_id"])),
    )
