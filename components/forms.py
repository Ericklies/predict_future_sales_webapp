"""Formularios de Predicción: un par (formulario) y n pares (matriz).

Solo se envían al API las 3 columnas del pipeline (``date_block_num``,
``shop_id``, ``item_id``). El historial y el precio se muestran como
controles deshabilitados: el pipeline los calcula a partir del histórico
(ver ``docs/decisions.md``).
"""

from collections.abc import Callable
from dataclasses import dataclass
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


@dataclass
class Solicitud:
    """Lo que pidió el usuario en "Una combinación".

    Attributes:
        filas: Filas para el API (una, o todas las del consolidado).
        consolidado: ``True`` si algún nivel quedó en "Todas".
        pares: Pares de test del consolidado (``None`` si es un par).
        alcance: Descripción de la selección para el modal.
    """

    filas: list[dict[str, Any]]
    consolidado: bool = False
    pares: pd.DataFrame | None = None
    alcance: str = ""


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


def _asegurar_opcion(clave: str, opciones: list) -> None:
    """Evita que un selectbox conserve un valor fuera de sus opciones.

    Args:
        clave: Clave en ``st.session_state``.
        opciones: Opciones válidas actuales.
    """
    if st.session_state.get(clave) not in opciones:
        st.session_state[clave] = opciones[0]


def _etiquetas(
    tabla: pd.DataFrame, id_col: str, txt_col: str, todas: str
) -> Callable:
    """``format_func`` con ``Nombre (ID)`` y la opción "Todas".

    Args:
        tabla: Catálogo.
        id_col: Columna del ID.
        txt_col: Columna con la etiqueta.
        todas: Texto para ``data.TODOS_ID``.

    Returns:
        Función ID → etiqueta.
    """
    nombres = dict(zip(tabla[id_col], tabla[txt_col], strict=True))
    nombres[data.TODOS_ID] = todas
    return lambda valor: nombres.get(valor, str(valor))


def celda_tienda(
    sufijo: str, compacto: bool = False, con_todas: bool = False
) -> int:
    """Nivel 1: selector de tienda (solo tiendas de test.csv).

    Args:
        sufijo: Sufijo único de las claves del par.
        compacto: Oculta la etiqueta (para la matriz).
        con_todas: Agrega "Todas las tiendas" (predicción consolidada).

    Returns:
        ``shop_id`` elegido o ``data.TODOS_ID``.
    """
    tiendas = data.opciones_prediccion()["tiendas"]
    ids = ([data.TODOS_ID] if con_todas else []) + tiendas.shop_id.tolist()
    _asegurar_opcion(f"tienda_{sufijo}", ids)
    return int(
        st.selectbox(
            "Tienda",
            ids,
            format_func=_etiquetas(
                tiendas, "shop_id", "tienda", "Todas las tiendas"
            ),
            key=f"tienda_{sufijo}",
            label_visibility="collapsed" if compacto else "visible",
        )
    )


def celda_familia(
    sufijo: str, compacto: bool = False, con_todas: bool = False
) -> str:
    """Nivel 2: selector de categoría principal (Cine, Juegos PC...).

    Args:
        sufijo: Sufijo único de las claves del par.
        compacto: Oculta la etiqueta (para la matriz).
        con_todas: Agrega "Todas".

    Returns:
        Categoría principal o ``data.TODAS``.
    """
    opciones = ([data.TODAS] if con_todas else []) + (
        data.familias_prediccion()
    )
    _asegurar_opcion(f"fam_{sufijo}", opciones)
    return st.selectbox(
        "Categoría principal",
        opciones,
        key=f"fam_{sufijo}",
        label_visibility="collapsed" if compacto else "visible",
        help=None if compacto else "Ej.: Cine, Juegos PC, Música.",
    )


def celda_segunda(
    sufijo: str, familia: str, compacto: bool = False, con_todas: bool = False
) -> str:
    """Nivel 3: categoría 2 dentro de la categoría principal elegida.

    Con "Todas" en la categoría principal solo se ofrece "Todas".

    Args:
        sufijo: Sufijo único de las claves del par.
        familia: Categoría principal elegida.
        compacto: Oculta la etiqueta (para la matriz).
        con_todas: Agrega "Todas".

    Returns:
        Categoría 2 o ``data.TODAS``.
    """
    if familia == data.TODAS:
        opciones = [data.TODAS]
    else:
        opciones = ([data.TODAS] if con_todas else []) + (
            data.segundas_prediccion(familia)
        )
    _asegurar_opcion(f"sub_{sufijo}", opciones)
    return st.selectbox(
        "Categoría 2",
        opciones,
        key=f"sub_{sufijo}",
        disabled=familia == data.TODAS,
        label_visibility="collapsed" if compacto else "visible",
        help=None if compacto else "Ej.: DVD, Ediciones estándar, PS4.",
    )


def celda_producto(
    sufijo: str,
    familia: str,
    segunda: str,
    compacto: bool = False,
    con_todas: bool = False,
) -> int:
    """Nivel 4: producto restringido a las categorías elegidas.

    Args:
        sufijo: Sufijo único de las claves del par.
        familia: Categoría principal elegida.
        segunda: Categoría 2 elegida.
        compacto: Oculta la etiqueta (para la matriz).
        con_todas: Agrega "Todos los productos".

    Returns:
        ``item_id`` elegido o ``data.TODOS_ID``.
    """
    productos = data.productos_jerarquia(familia, segunda)
    ids = ([data.TODOS_ID] if con_todas else []) + productos.item_id.tolist()
    _asegurar_opcion(f"producto_{sufijo}", ids)
    return int(
        st.selectbox(
            "Producto",
            ids,
            format_func=_etiquetas(
                productos, "item_id", "producto", "Todos los productos"
            ),
            key=f"producto_{sufijo}",
            label_visibility="collapsed" if compacto else "visible",
            help=None if compacto else "Escribe para buscar por nombre o ID.",
        )
    )


def selector_par(sufijo: str, con_todas: bool = False) -> dict[str, Any]:
    """Selectores tienda → categoría principal → categoría 2 → producto.

    Cada nivel filtra al siguiente, así no se puede elegir un producto
    fuera de sus categorías.

    Args:
        sufijo: Sufijo único para las claves de los widgets.
        con_todas: Ofrece "Todas" en cada nivel (predicción consolidada).

    Returns:
        ``shop_id``, ``familia``, ``subcategoria`` e ``item_id``.
    """
    tienda = celda_tienda(sufijo, con_todas=con_todas)
    familia = celda_familia(sufijo, con_todas=con_todas)
    segunda = celda_segunda(sufijo, familia, con_todas=con_todas)
    producto = celda_producto(sufijo, familia, segunda, con_todas=con_todas)
    return {
        "shop_id": tienda,
        "familia": familia,
        "subcategoria": segunda,
        "item_id": producto,
    }


def es_consolidado(par: dict[str, Any]) -> bool:
    """Indica si algún nivel quedó en "Todas".

    Args:
        par: Selección de ``selector_par``.

    Returns:
        ``True`` si la selección abarca varios pares.
    """
    return par["shop_id"] == data.TODOS_ID or par["item_id"] == data.TODOS_ID


def iniciar_par(sufijo: str) -> None:
    """Carga la combinación típica en los widgets de un par.

    Args:
        sufijo: Sufijo de las claves del par.
    """
    tipico = data.par_tipico()
    productos = data.productos_prediccion().set_index("item_id")
    producto = productos.loc[tipico["item_id"]]
    st.session_state[f"tienda_{sufijo}"] = tipico["shop_id"]
    st.session_state[f"fam_{sufijo}"] = producto["familia"]
    st.session_state[f"sub_{sufijo}"] = producto["subcategoria"]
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


def _alcance(par: dict[str, Any]) -> str:
    """Describe la selección consolidada en lenguaje de negocio.

    Args:
        par: Selección de ``selector_par``.

    Returns:
        Texto como ``"Todas las tiendas · Cine › DVD · Todos los
        productos"``.
    """
    tienda = (
        "Todas las tiendas"
        if par["shop_id"] == data.TODOS_ID
        else nombres_par(par)[0]
    )
    if par["familia"] == data.TODAS:
        categoria = "Todas las categorías"
    elif par["subcategoria"] == data.TODAS:
        categoria = par["familia"]
    else:
        categoria = f"{par['familia']} › {par['subcategoria']}"
    producto = (
        "Todos los productos"
        if par["item_id"] == data.TODOS_ID
        else nombres_par(par)[1]
    )
    return f"{tienda} · {categoria} · {producto}"


def _historial_consolidado(pares: pd.DataFrame) -> None:
    """Resumen del historial de todos los pares de la selección.

    Args:
        pares: Pares de test que cumplen la selección.
    """
    st.caption(
        "Sumas sobre todos los pares de la selección (unidades recortadas "
        "a [0, 20] por par). No se envían: el API las recalcula."
    )
    columnas = st.columns(4)
    columnas[0].metric("Pares tienda-producto", f"{len(pares):,}")
    columnas[1].metric("Ventas oct-2015", f"{pares['lag_1'].sum():,.0f}")
    columnas[2].metric("Ventas nov-2014", f"{pares['lag_12'].sum():,.0f}")
    columnas[3].metric(
        "Pares sin ventas previas",
        f"{int(pares['unidades_historicas'].eq(0).sum()):,}",
    )


def _precio_consolidado(pares: pd.DataFrame) -> None:
    """Resumen del precio de oct-2015 de la selección.

    Args:
        pares: Pares de test que cumplen la selección.
    """
    precios = pares["precio_mes_anterior"]
    columnas = st.columns(2)
    columnas[0].metric(
        "Precio mediano oct-2015 (RUB)",
        "No disponible"
        if precios.isna().all()
        else f"{precios.median():,.2f}",
    )
    columnas[1].metric(
        "Pares sin precio (imputa la mediana)",
        f"{int(precios.isna().sum()):,}",
    )


def _historial_un_par(
    par: dict[str, Any],
    historial: dict[str, float] | None,
    rangos: dict[str, tuple[float, float]],
) -> None:
    """Controles deshabilitados con el historial de un par.

    Args:
        par: Selección (tienda y producto concretos).
        historial: Historial del par.
        rangos: Rango observado de cada variable.
    """
    st.caption(AYUDA_CALCULADO)
    if historial is None:
        return
    columnas = st.columns(2)
    for posicion, (clave, nombre, tipo) in enumerate(VARIABLES_HISTORIAL):
        llave = f"uno_{clave}_{par['shop_id']}_{par['item_id']}"
        with columnas[posicion % 2]:
            if tipo == "continua":
                st.slider(
                    nombre,
                    *rangos[clave],
                    value=_valor_slider(historial[clave], rangos[clave]),
                    disabled=True,
                    key=llave,
                )
            else:
                st.number_input(
                    nombre,
                    value=int(historial[clave]),
                    disabled=True,
                    key=llave,
                )


def formulario_un_par() -> Solicitud | None:
    """Formulario de una combinación con secciones plegables.

    Cada nivel (tienda, categoría principal, categoría 2, producto)
    ofrece "Todas". Si la tienda o el producto quedan en "Todas", la
    predicción es consolidada: se predicen todos los pares de test de la
    selección y se suman.

    Returns:
        Solicitud lista para el API si el usuario presionó el botón y pasó
        las validaciones; si no, ``None``.
    """
    if "fam_uno" not in st.session_state:
        iniciar_par("uno")
    rangos = _rangos_observados()

    with st.expander(
        "Tienda y producto", expanded=True, icon=":material/store:"
    ):
        par = selector_par("uno", con_todas=True)
        consolidado = es_consolidado(par)
        if consolidado:
            st.info(
                "Predicción consolidada: se sumarán las predicciones de "
                "todos los pares de test de la selección.",
                icon=":material/functions:",
            )
    with st.expander("Mes a predecir", expanded=True, icon=":material/event:"):
        st.selectbox(
            "Mes",
            [config.ETIQUETA_MES_PREDICCION],
            disabled=True,
            help="La app solo predice noviembre 2015 (mes 34 de Kaggle).",
        )

    if consolidado:
        return _consolidado(par)

    historial = data.historial_par(par["shop_id"], par["item_id"])
    with st.expander(
        "Historial de ventas (calculado)", icon=":material/history:"
    ):
        _historial_un_par(par, historial, rangos)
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
    return Solicitud(filas=[_fila_api(par)])


def _consolidado(par: dict[str, Any]) -> Solicitud | None:
    """Resumen y botón de la predicción consolidada.

    Args:
        par: Selección con al menos un nivel en "Todas".

    Returns:
        Solicitud con todos los pares si se presionó el botón.
    """
    pares = data.pares_filtrados(
        par["shop_id"], par["familia"], par["subcategoria"], par["item_id"]
    )
    with st.expander(
        "Historial de ventas (calculado)", icon=":material/history:"
    ):
        _historial_consolidado(pares)
    with st.expander("Precio", icon=":material/payments:"):
        _precio_consolidado(pares)

    if pares.empty:
        st.error("La selección no contiene pares de test.csv.")
        return None
    solicitudes = -(-len(pares) // config.TAMANO_LOTE)
    st.caption(
        f"Se enviarán {len(pares):,} pares en {solicitudes:,} "
        f"solicitud(es) de hasta {config.TAMANO_LOTE:,} filas a "
        "/predict_multiple_rows."
        + (
            " Con todas las tiendas y productos puede tardar cerca de un "
            "minuto."
            if solicitudes > 20
            else ""
        )
    )
    pulsado = st.button(
        f"Predecir total ({len(pares):,} pares)",
        type="primary",
        icon=":material/functions:",
    )
    if not pulsado:
        return None
    return Solicitud(
        filas=[
            _fila_api(p)
            for p in pares[["shop_id", "item_id"]].to_dict("records")
        ],
        consolidado=True,
        pares=pares,
        alcance=_alcance(par),
    )


def _fila_api(par: dict[str, Any]) -> dict[str, int]:
    """Fila con las 3 columnas que recibe el API.

    Args:
        par: Diccionario con ``shop_id`` e ``item_id``.

    Returns:
        ``date_block_num``, ``shop_id`` e ``item_id``.
    """
    return {
        "date_block_num": config.MES_PREDICCION,
        "shop_id": int(par["shop_id"]),
        "item_id": int(par["item_id"]),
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
    par: dict[str, Any], historial: dict[str, float] | None
) -> list[str]:
    """Validaciones de coherencia antes de llamar al API.

    Args:
        par: Selección del usuario (tienda y producto concretos).
        historial: Historial del par (``None`` si no es par de test).

    Returns:
        Lista de mensajes de error (vacía si todo es válido).
    """
    errores = []
    if not data.es_par_test(par["shop_id"], par["item_id"]):
        errores.append(
            "La combinación tienda-producto no pertenece a test.csv."
        )
    productos = data.productos_prediccion().set_index("item_id")
    real = productos.loc[par["item_id"]]
    if par["familia"] != data.TODAS and real["familia"] != par["familia"]:
        errores.append(
            "El producto no pertenece a la categoría principal elegida."
        )
    if (
        par["subcategoria"] != data.TODAS
        and real["subcategoria"] != par["subcategoria"]
    ):
        errores.append("El producto no pertenece a la categoría 2 elegida.")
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
    with st.expander(
        "Tienda y producto", expanded=True, icon=":material/store:"
    ):
        tiendas, familias, segundas, productos = [], [], [], []
        for sufijo, celda in zip(
            sufijos, _fila_matriz("Tienda", n_pares), strict=True
        ):
            with celda:
                tiendas.append(celda_tienda(sufijo, compacto=True))
        for sufijo, celda in zip(
            sufijos, _fila_matriz("Categoría principal", n_pares), strict=True
        ):
            with celda:
                familias.append(celda_familia(sufijo, compacto=True))
        for indice, celda in enumerate(_fila_matriz("Categoría 2", n_pares)):
            with celda:
                segundas.append(
                    celda_segunda(
                        sufijos[indice], familias[indice], compacto=True
                    )
                )
        for indice, celda in enumerate(_fila_matriz("Producto", n_pares)):
            with celda:
                productos.append(
                    celda_producto(
                        sufijos[indice],
                        familias[indice],
                        segundas[indice],
                        compacto=True,
                    )
                )
    pares = [
        {"shop_id": t, "familia": f, "subcategoria": g, "item_id": p}
        for t, f, g, p in zip(
            tiendas, familias, segundas, productos, strict=True
        )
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
    return [_fila_api(par) for par in pares]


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
