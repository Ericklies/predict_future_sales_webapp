"""Carga de datos con caché, filtros y agregaciones del Dashboard.

Regla de capas: este módulo obtiene y transforma datos y NO dibuja nada.
Todas las lecturas de archivo usan ``st.cache_data``.
"""

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from core import config


def etiqueta(nombre: str, identificador: int) -> str:
    """Formato de negocio ``Nombre (ID)``.

    Args:
        nombre: Nombre original (ruso) o traducido.
        identificador: ID numérico.

    Returns:
        Texto ``"Nombre (ID)"``.
    """
    return f"{nombre} ({int(identificador)})"


def etiqueta_periodo(bloque: int) -> str:
    """Convierte ``date_block_num`` a ``mmm-aaaa`` en español.

    Args:
        bloque: Mes consecutivo desde enero 2013.

    Returns:
        Texto como ``"nov-2015"``.
    """
    anio = config.PRIMER_ANIO + bloque // 12
    return f"{config.MESES_ES[bloque % 12]}-{anio}"


# ---------------------------------------------------------------------------
# Catálogos
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def cargar_tiendas() -> pd.DataFrame:
    """Catálogo de tiendas con etiqueta ``Nombre (ID)``.

    Returns:
        Columnas ``shop_id``, ``nombre``, ``ciudad``, ``en_test``,
        ``tienda``.
    """
    tiendas = pd.read_csv(config.ARCHIVO_TIENDAS)
    tiendas["tienda"] = [
        etiqueta(n, i)
        for n, i in zip(tiendas.nombre, tiendas.shop_id, strict=True)
    ]
    return tiendas


@st.cache_data(show_spinner=False)
def cargar_categorias() -> pd.DataFrame:
    """Catálogo de categorías traducidas al español.

    Returns:
        Columnas ``item_category_id``, ``nombre``, ``familia``,
        ``nombre_ru``, ``categoria``.
    """
    categorias = pd.read_csv(config.ARCHIVO_CATEGORIAS)
    categorias["categoria"] = [
        etiqueta(n, i)
        for n, i in zip(
            categorias.nombre, categorias.item_category_id, strict=True
        )
    ]
    return categorias


@st.cache_data(show_spinner=False)
def cargar_productos() -> pd.DataFrame:
    """Catálogo de productos con etiqueta ``Nombre (ID)``.

    Returns:
        Columnas ``item_id``, ``nombre``, ``item_category_id``,
        ``en_test``, ``producto``.
    """
    productos = pd.read_parquet(config.ARCHIVO_PRODUCTOS)
    productos["producto"] = [
        etiqueta(n, i)
        for n, i in zip(productos.nombre, productos.item_id, strict=True)
    ]
    return productos


# ---------------------------------------------------------------------------
# Ventas para el Dashboard
# ---------------------------------------------------------------------------
def _agregar_calendario(frame: pd.DataFrame) -> pd.DataFrame:
    """Agrega año, mes del año y fecha del periodo.

    Args:
        frame: Datos con ``date_block_num``.

    Returns:
        Copia con ``anio``, ``mes`` (1–12) y ``periodo`` (Timestamp).
    """
    bloque = frame["date_block_num"].astype(int)
    frame = frame.assign(
        anio=config.PRIMER_ANIO + bloque // 12, mes=bloque % 12 + 1
    )
    frame["periodo"] = pd.to_datetime(
        {"year": frame["anio"], "month": frame["mes"], "day": 1}
    )
    return frame


@st.cache_data(show_spinner="Cargando ventas…")
def cargar_ventas() -> pd.DataFrame:
    """Ventas por (mes, tienda, categoría) con etiquetas de negocio.

    Returns:
        DataFrame con unidades, ingresos, calendario y etiquetas.
    """
    ventas = pd.read_parquet(config.ARCHIVO_VENTAS)
    ventas = _agregar_calendario(ventas)
    tiendas = cargar_tiendas()[["shop_id", "tienda"]]
    categorias = cargar_categorias()[
        ["item_category_id", "categoria", "familia", "subcategoria"]
    ]
    ventas = ventas.merge(tiendas, on="shop_id", how="left")
    ventas = ventas.merge(categorias, on="item_category_id", how="left")
    return ventas.astype({"unidades": "int64", "ingresos": "float64"})


@st.cache_data(show_spinner=False)
def cargar_top_productos() -> pd.DataFrame:
    """Top 30 productos por (mes, tienda) con su categoría.

    Returns:
        DataFrame con unidades, ingresos y etiquetas.
    """
    top = pd.read_parquet(config.ARCHIVO_TOP_PRODUCTOS)
    productos = cargar_productos()[["item_id", "producto", "item_category_id"]]
    categorias = cargar_categorias()[
        ["item_category_id", "familia", "subcategoria"]
    ]
    top = top.merge(productos, on="item_id", how="left")
    return top.merge(categorias, on="item_category_id", how="left")


@dataclass
class Filtros:
    """Selección del usuario en la fila de filtros.

    Attributes:
        tiendas: IDs de tienda (vacío = todas).
        categorias: IDs de categoría (vacío = todas).
        bloque_inicio: Primer mes del rango (incluido).
        bloque_fin: Último mes del rango (incluido).
    """

    tiendas: list[int]
    categorias: list[int]
    bloque_inicio: int
    bloque_fin: int

    def activos(self, bloque_min: int, bloque_max: int) -> bool:
        """Indica si algún filtro restringe los datos.

        Args:
            bloque_min: Primer mes disponible.
            bloque_max: Último mes disponible.

        Returns:
            ``True`` si hay filtros activos.
        """
        return bool(
            self.tiendas
            or self.categorias
            or self.bloque_inicio > bloque_min
            or self.bloque_fin < bloque_max
        )


def filtrar(frame: pd.DataFrame, filtros: Filtros) -> pd.DataFrame:
    """Aplica tienda, categoría y rango de meses.

    Args:
        frame: Datos con ``shop_id``, ``item_category_id`` y
            ``date_block_num``.
        filtros: Selección del usuario.

    Returns:
        Subconjunto filtrado.
    """
    mascara = frame["date_block_num"].between(
        filtros.bloque_inicio, filtros.bloque_fin
    )
    if filtros.tiendas:
        mascara &= frame["shop_id"].isin(filtros.tiendas)
    if filtros.categorias:
        mascara &= frame["item_category_id"].isin(filtros.categorias)
    return frame.loc[mascara]


def calcular_kpis(frame: pd.DataFrame) -> dict[str, float | str]:
    """KPIs del Dashboard.

    Args:
        frame: Ventas (filtradas o totales).

    Returns:
        Unidades, ingresos, promedio mensual de unidades y tienda líder
        con su participación.
    """
    unidades = float(frame["unidades"].sum())
    meses = frame["date_block_num"].nunique()
    por_tienda = frame.groupby("tienda")["unidades"].sum()
    lider = por_tienda.idxmax() if len(por_tienda) else "—"
    unidades_lider = float(por_tienda.max()) if len(por_tienda) else 0.0
    return {
        "unidades": unidades,
        "ingresos": float(frame["ingresos"].sum()),
        "promedio_mensual": unidades / meses if meses else 0.0,
        "tienda_lider": lider,
        "unidades_lider": unidades_lider,
    }


def serie_mensual(frame: pd.DataFrame) -> pd.DataFrame:
    """Unidades e ingresos por mes.

    Args:
        frame: Ventas filtradas.

    Returns:
        Una fila por periodo.
    """
    return (
        frame.groupby("periodo", as_index=False)[["unidades", "ingresos"]]
        .sum()
        .sort_values("periodo")
    )


def por_dimension(
    frame: pd.DataFrame, dimension: str, metrica: str, top: int | None = None
) -> pd.DataFrame:
    """Total de la métrica por una dimensión, de mayor a menor.

    Args:
        frame: Ventas filtradas.
        dimension: Columna de agrupación (``tienda``, ``categoria``...).
        metrica: ``unidades`` o ``ingresos``.
        top: Si se indica, conserva solo los ``top`` mayores.

    Returns:
        DataFrame ordenado de mayor a menor.
    """
    total = (
        frame.groupby(dimension, as_index=False)[metrica]
        .sum()
        .sort_values(metrica, ascending=False)
    )
    return total.head(top) if top else total


TODAS: str = "Todas"


def filtrar_jerarquia(
    frame: pd.DataFrame, familia: str, subcategoria: str
) -> pd.DataFrame:
    """Restringe a una categoría principal y, opcionalmente, a su nivel 2.

    Args:
        frame: Datos con ``familia`` y ``subcategoria``.
        familia: Categoría principal o ``TODAS``.
        subcategoria: Categoría 2 o ``TODAS``.

    Returns:
        Subconjunto filtrado.
    """
    if familia != TODAS:
        frame = frame.loc[frame["familia"].eq(familia)]
    if subcategoria != TODAS:
        frame = frame.loc[frame["subcategoria"].eq(subcategoria)]
    return frame


def por_categoria_2(
    frame: pd.DataFrame, familia: str, metrica: str
) -> pd.DataFrame:
    """Totales por categoría 2 (nivel 2 de la jerarquía).

    Con todas las categorías principales, la etiqueta incluye la principal
    (``"DVD (Cine)"``) porque hay nombres repetidos (``"PS4"``,
    ``"Digital"``...).

    Args:
        frame: Ventas ya filtradas por la jerarquía.
        familia: Categoría principal elegida o ``TODAS``.
        metrica: ``unidades`` o ``ingresos``.

    Returns:
        Columna ``categoria_2`` con los ``TOP_N_GRAFICAS`` mayores.
    """
    etiqueta = frame["subcategoria"]
    if familia == TODAS:
        etiqueta = etiqueta + " (" + frame["familia"] + ")"
    return por_dimension(
        frame.assign(categoria_2=etiqueta),
        "categoria_2",
        metrica,
        config.TOP_N_GRAFICAS,
    )


def opciones_jerarquia(
    frame: pd.DataFrame, metrica: str, familia: str | None = None
) -> list[str]:
    """Opciones de un selector de jerarquía, ordenadas por ventas.

    Args:
        frame: Ventas filtradas.
        metrica: ``unidades`` o ``ingresos``.
        familia: Si se indica, devuelve las categorías 2 de esa principal.

    Returns:
        ``[TODAS, ...]`` de mayor a menor métrica.
    """
    if familia is None:
        nivel = "familia"
    else:
        frame = frame.loc[frame["familia"].eq(familia)]
        nivel = "subcategoria"
    orden = por_dimension(frame, nivel, metrica)[nivel].tolist()
    return [TODAS, *orden]


def top_productos(
    top: pd.DataFrame,
    filtros: Filtros,
    metrica: str,
    familia: str = TODAS,
    subcategoria: str = TODAS,
) -> pd.DataFrame:
    """Productos más vendidos dentro de los filtros y la jerarquía.

    Se calcula sobre el top 30 por (mes, tienda); en subconjuntos muy
    pequeños puede omitir productos con pocas ventas (ver README).

    Args:
        top: Tabla de ``cargar_top_productos``.
        filtros: Selección del usuario.
        metrica: ``unidades`` o ``ingresos``.
        familia: Categoría principal o ``TODAS``.
        subcategoria: Categoría 2 o ``TODAS``.

    Returns:
        Los ``TOP_N_GRAFICAS`` productos con mayor métrica.
    """
    subset = filtrar_jerarquia(filtrar(top, filtros), familia, subcategoria)
    return por_dimension(subset, "producto", metrica, config.TOP_N_GRAFICAS)


def matriz_heatmap(
    frame: pd.DataFrame, dimension: str, metrica: str, top: int
) -> pd.DataFrame:
    """Matriz dimensión × mes para el heatmap.

    Args:
        frame: Ventas filtradas.
        dimension: ``tienda`` o ``categoria``.
        metrica: ``unidades`` o ``ingresos``.
        top: Número de filas (las de mayor total).

    Returns:
        Tabla pivote con filas = dimensión y columnas = periodo.
    """
    lideres = por_dimension(frame, dimension, metrica, top)[dimension]
    subset = frame.loc[frame[dimension].isin(lideres)]
    matriz = subset.pivot_table(
        index=dimension,
        columns="periodo",
        values=metrica,
        aggfunc="sum",
        fill_value=0,
    )
    return matriz.loc[lideres]


def estacionalidad(frame: pd.DataFrame) -> pd.DataFrame:
    """Promedio por mes del año de los totales mensuales.

    Args:
        frame: Ventas filtradas.

    Returns:
        Una fila por mes del año (1–12) con unidades e ingresos medios y
        el número de años promediados.
    """
    mensual = frame.groupby(["anio", "mes"], as_index=False)[
        ["unidades", "ingresos"]
    ].sum()
    resumen = mensual.groupby("mes", as_index=False).agg(
        unidades=("unidades", "mean"),
        ingresos=("ingresos", "mean"),
        anios=("anio", "nunique"),
    )
    resumen["mes_nombre"] = [config.MESES_ES[m - 1] for m in resumen.mes]
    return resumen


def tabla_negocio(frame: pd.DataFrame) -> pd.DataFrame:
    """Datos filtrados con columnas en español para la tabla desplegable.

    Args:
        frame: Ventas filtradas.

    Returns:
        DataFrame listo para ``st.dataframe``.
    """
    tabla = frame.assign(
        periodo=[etiqueta_periodo(b) for b in frame["date_block_num"]]
    )[
        [
            "periodo",
            "tienda",
            "familia",
            "subcategoria",
            "categoria",
            "unidades",
            "ingresos",
        ]
    ]
    tabla = tabla.sort_values(["periodo", "tienda"]).round({"ingresos": 0})
    return tabla.rename(columns=config.COLUMNAS_ES)


# ---------------------------------------------------------------------------
# Datos para el formulario de Predicción
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Cargando pares de test…")
def cargar_pares_test() -> pd.DataFrame:
    """Pares de ``test.csv`` con el historial calculado para el mes 34.

    Returns:
        DataFrame indexado por (``shop_id``, ``item_id``).
    """
    pares = pd.read_parquet(config.ARCHIVO_PARES_TEST)
    return pares.set_index(["shop_id", "item_id"]).sort_index()


@st.cache_data(show_spinner=False)
def opciones_prediccion() -> dict[str, pd.DataFrame]:
    """Tiendas, categorías y productos permitidos (solo pares de test).

    Returns:
        Diccionario con ``tiendas``, ``categorias`` y ``productos``.
    """
    pares = cargar_pares_test().reset_index()
    tiendas = cargar_tiendas()
    tiendas = tiendas.loc[tiendas.shop_id.isin(pares.shop_id.unique())]
    productos = cargar_productos()
    productos = productos.loc[productos.item_id.isin(pares.item_id.unique())]
    categorias = cargar_categorias()
    categorias = categorias.loc[
        categorias.item_category_id.isin(productos.item_category_id)
    ]
    return {
        "tiendas": tiendas.sort_values("shop_id"),
        "categorias": categorias.sort_values("item_category_id"),
        "productos": productos.sort_values("item_id"),
    }


@st.cache_data(show_spinner=False)
def par_tipico() -> dict[str, int]:
    """Combinación típica para los valores iniciales.

    ``test.csv`` es un producto cartesiano (todas las tiendas × todos los
    productos), así que la moda simple no distingue. Se usa la moda
    ponderada por ventas: la tienda y el producto de test con más unidades
    vendidas en el histórico.

    Returns:
        ``shop_id``, ``item_id`` e ``item_category_id``.
    """
    pares = cargar_pares_test().reset_index()
    tienda = pares.groupby("shop_id")["unidades_historicas"].sum().idxmax()
    producto = pares.groupby("item_id")["unidades_historicas"].sum().idxmax()
    productos = cargar_productos().set_index("item_id")
    return {
        "shop_id": int(tienda),
        "item_id": int(producto),
        "item_category_id": int(productos.loc[producto, "item_category_id"]),
    }


def historial_par(shop_id: int, item_id: int) -> dict[str, float] | None:
    """Historial informativo de un par (lo que el pipeline calculará).

    Args:
        shop_id: ID de la tienda.
        item_id: ID del producto.

    Returns:
        Diccionario de variables o ``None`` si no es un par de test.
    """
    pares = cargar_pares_test()
    clave = (int(shop_id), int(item_id))
    if clave not in pares.index:
        return None
    return {k: float(v) for k, v in pares.loc[clave].items()}


def es_par_test(shop_id: int, item_id: int) -> bool:
    """Valida que el par exista en ``test.csv``.

    Args:
        shop_id: ID de la tienda.
        item_id: ID del producto.

    Returns:
        ``True`` si el par está en ``test.csv``.
    """
    return (int(shop_id), int(item_id)) in cargar_pares_test().index


# ---------------------------------------------------------------------------
# Jerarquía y consolidación para la Predicción
# ---------------------------------------------------------------------------
TODOS_ID: int = -1  # Valor centinela de "Todas las tiendas/productos".


@st.cache_data(show_spinner=False)
def productos_prediccion() -> pd.DataFrame:
    """Productos de test con su categoría principal y categoría 2.

    Returns:
        Columnas ``item_id``, ``producto``, ``item_category_id``,
        ``familia`` y ``subcategoria``, ordenadas por ``item_id``.
    """
    productos = opciones_prediccion()["productos"][
        ["item_id", "producto", "item_category_id"]
    ]
    categorias = cargar_categorias()[
        ["item_category_id", "familia", "subcategoria"]
    ]
    return productos.merge(categorias, on="item_category_id", how="left")


def familias_prediccion() -> list[str]:
    """Categorías principales con productos en test (orden alfabético).

    Returns:
        Lista de categorías principales.
    """
    return sorted(productos_prediccion()["familia"].unique())


def segundas_prediccion(familia: str) -> list[str]:
    """Categorías 2 de una categoría principal (orden alfabético).

    Args:
        familia: Categoría principal.

    Returns:
        Lista de categorías 2 con productos en test.
    """
    productos = productos_prediccion()
    return sorted(
        productos.loc[productos.familia.eq(familia), "subcategoria"].unique()
    )


def productos_jerarquia(familia: str, subcategoria: str) -> pd.DataFrame:
    """Productos de test dentro de la jerarquía elegida.

    Args:
        familia: Categoría principal o ``TODAS``.
        subcategoria: Categoría 2 o ``TODAS``.

    Returns:
        Subconjunto de ``productos_prediccion``.
    """
    return filtrar_jerarquia(productos_prediccion(), familia, subcategoria)


@st.cache_data(show_spinner="Preparando pares de test…")
def pares_con_jerarquia() -> pd.DataFrame:
    """Pares de test con tienda, producto y jerarquía de categorías.

    Returns:
        Una fila por par de ``test.csv`` con el historial calculado.
    """
    pares = cargar_pares_test().reset_index()
    tiendas = cargar_tiendas()[["shop_id", "tienda"]]
    pares = pares.merge(tiendas, on="shop_id", how="left")
    return pares.merge(productos_prediccion(), on="item_id", how="left")


def pares_filtrados(
    shop_id: int, familia: str, subcategoria: str, item_id: int
) -> pd.DataFrame:
    """Pares de test que cumplen la selección (``TODAS``/``TODOS_ID``).

    Args:
        shop_id: Tienda o ``TODOS_ID``.
        familia: Categoría principal o ``TODAS``.
        subcategoria: Categoría 2 o ``TODAS``.
        item_id: Producto o ``TODOS_ID``.

    Returns:
        Pares de ``pares_con_jerarquia`` que cumplen todos los niveles.
    """
    pares = filtrar_jerarquia(pares_con_jerarquia(), familia, subcategoria)
    if shop_id != TODOS_ID:
        pares = pares.loc[pares.shop_id.eq(shop_id)]
    if item_id != TODOS_ID:
        pares = pares.loc[pares.item_id.eq(item_id)]
    return pares


def consolidar_resultados(
    pares: pd.DataFrame, respuestas: list[dict]
) -> pd.DataFrame:
    """Une los pares enviados con la respuesta del API, fila a fila.

    Args:
        pares: Pares enviados, en el mismo orden que las filas.
        respuestas: Resultados de ``/predict_multiple_rows`` concatenados.

    Returns:
        ``pares`` con ``prediccion``, ``error``, ``uuid`` y ``timestamp``.
    """
    resultado = pd.DataFrame(respuestas, index=pares.index)
    return pares.assign(
        prediccion=pd.to_numeric(resultado["item_cnt_month"]),
        error=resultado["error"].fillna(""),
        uuid=resultado["uuid"],
        timestamp=resultado["timestamp"],
    )


def desglose(
    resultados: pd.DataFrame, nivel: str, top: int | None = None
) -> pd.DataFrame:
    """Suma de la predicción y de las ventas de oct-2015 por nivel.

    Args:
        resultados: Salida de ``consolidar_resultados``.
        nivel: ``tienda``, ``familia``, ``subcategoria`` o ``producto``.
        top: Si se indica, solo los ``top`` de mayor predicción.

    Returns:
        Columnas ``nivel``, ``prediccion``, ``oct_2015``, ``pares`` y
        ``participacion`` (fracción del total), de mayor a menor.
    """
    tabla = (
        resultados.groupby(nivel, as_index=False)
        .agg(
            prediccion=("prediccion", "sum"),
            oct_2015=("lag_1", "sum"),
            pares=("item_id", "size"),
        )
        .sort_values("prediccion", ascending=False)
    )
    total = tabla["prediccion"].sum()
    tabla["participacion"] = tabla["prediccion"] / total if total else 0.0
    return tabla.head(top) if top else tabla
