"""Genera los datos ligeros de ``data/`` a partir de los CSV de Kaggle.

``sales_train.csv`` (~100 MB) no se sube al repositorio; este script lo
resume en archivos pequeños que sí se versionan:

- ``ventas_mes_tienda_categoria.parquet``: unidades e ingresos por
  (mes, tienda, categoría). Alimenta KPIs, series, barras y heatmaps.
- ``top_productos_mes_tienda.parquet``: los 30 productos más vendidos por
  (mes, tienda). Alimenta la gráfica de productos más vendidos.
- ``catalogo_tiendas.csv``, ``catalogo_categorias.csv`` y
  ``catalogo_productos.parquet``: nombres originales (ruso), traducción
  de categorías y marca de pertenencia a ``test.csv``.
- ``pares_test.parquet``: los 214 200 pares de ``test.csv`` con el
  historial que el pipeline calcula para el mes 34 (solo informativo en el
  formulario; el API recalcula todo).

Uso::

    python scripts/build_dashboard_data.py --raw-dir <carpeta_raw>

(por defecto ``../Proyecto1_DEVELCD/data/raw``).

La limpieza replica la de la Fase 2: duplicados exactos fuera, precios
``<= 0`` fuera y tiendas consolidadas (0→57, 1→58, 11→10).
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

SHOP_ID_MAP: dict[int, int] = {0: 57, 1: 58, 11: 10}
TARGET_CLIP: tuple[int, int] = (0, 20)
TEST_BLOCK: int = 34
LAGS: tuple[int, ...] = (1, 2, 3, 6, 12)
TOP_N: int = 30
DESTINO: Path = Path(__file__).resolve().parent.parent / "data"

CATEGORIAS_ES: dict[int, str] = {
    0: "PC - Auriculares",
    1: "Accesorios - PS2",
    2: "Accesorios - PS3",
    3: "Accesorios - PS4",
    4: "Accesorios - PSP",
    5: "Accesorios - PSVita",
    6: "Accesorios - XBOX 360",
    7: "Accesorios - XBOX ONE",
    8: "Entradas (digital)",
    9: "Envío de productos",
    10: "Consolas - PS2",
    11: "Consolas - PS3",
    12: "Consolas - PS4",
    13: "Consolas - PSP",
    14: "Consolas - PSVita",
    15: "Consolas - XBOX 360",
    16: "Consolas - XBOX ONE",
    17: "Consolas - Otras",
    18: "Juegos - PS2",
    19: "Juegos - PS3",
    20: "Juegos - PS4",
    21: "Juegos - PSP",
    22: "Juegos - PSVita",
    23: "Juegos - XBOX 360",
    24: "Juegos - XBOX ONE",
    25: "Juegos - Accesorios para juegos",
    26: "Juegos Android - Digital",
    27: "Juegos MAC - Digital",
    28: "Juegos PC - Ediciones adicionales",
    29: "Juegos PC - Ediciones de colección",
    30: "Juegos PC - Ediciones estándar",
    31: "Juegos PC - Digital",
    32: "Tarjetas de pago (cine, música, juegos)",
    33: "Tarjetas de pago - Live!",
    34: "Tarjetas de pago - Live! (digital)",
    35: "Tarjetas de pago - PSN",
    36: "Tarjetas de pago - Windows (digital)",
    37: "Cine - Blu-Ray",
    38: "Cine - Blu-Ray 3D",
    39: "Cine - Blu-Ray 4K",
    40: "Cine - DVD",
    41: "Cine - De colección",
    42: "Libros - Artbooks, enciclopedias",
    43: "Libros - Audiolibros",
    44: "Libros - Audiolibros (digital)",
    45: "Libros - Audiolibros 1C",
    46: "Libros - Negocios",
    47: "Libros - Cómics, manga",
    48: "Libros - Informática",
    49: "Libros - Material didáctico 1C",
    50: "Libros - Postales",
    51: "Libros - Divulgación",
    52: "Libros - Guías de viaje",
    53: "Libros - Ficción",
    54: "Libros - Digital",
    55: "Música - CD de producción local",
    56: "Música - CD de sello",
    57: "Música - MP3",
    58: "Música - Vinilo",
    59: "Música - Video musical",
    60: "Música - Ediciones de regalo",
    61: "Regalos - Artículos promocionales",
    62: "Regalos - Gadgets, robots, deporte",
    63: "Regalos - Peluches",
    64: "Regalos - Juegos de mesa",
    65: "Regalos - Juegos de mesa (compactos)",
    66: "Regalos - Postales, calcomanías",
    67: "Regalos - Desarrollo infantil",
    68: "Regalos - Certificados, servicios",
    69: "Regalos - Recuerdos",
    70: "Regalos - Recuerdos (colgantes)",
    71: "Regalos - Bolsas, álbumes, mousepads",
    72: "Regalos - Figuras",
    73: "Programas - 1C:Enterprise 8",
    74: "Programas - MAC (digital)",
    75: "Programas - Hogar y oficina",
    76: "Programas - Hogar y oficina (digital)",
    77: "Programas - Educativos",
    78: "Programas - Educativos (digital)",
    79: "Servicios",
    80: "Servicios - Entradas",
    81: "Medios vírgenes (granel)",
    82: "Medios vírgenes (unidad)",
    83: "Baterías",
}

# Categorías cuyo nombre no sigue el patrón "Principal - Categoría 2".
JERARQUIA_ESPECIAL: dict[int, tuple[str, str]] = {
    8: ("Entradas", "Digital"),
    9: ("Envío de productos", "General"),
    32: ("Tarjetas de pago", "Cine, música, juegos"),
    79: ("Servicios", "General"),
    81: ("Medios vírgenes", "Granel"),
    82: ("Medios vírgenes", "Unidad"),
    83: ("Baterías", "General"),
}


def dividir_categoria(item_category_id: int, nombre: str) -> tuple[str, str]:
    """Separa una categoría en (categoría principal, categoría 2).

    Ejemplo: ``"Juegos PC - Ediciones estándar"`` →
    ``("Juegos PC", "Ediciones estándar")``.

    Args:
        item_category_id: ID de la categoría.
        nombre: Nombre traducido al español.

    Returns:
        Tupla (principal, categoría 2).
    """
    if item_category_id in JERARQUIA_ESPECIAL:
        return JERARQUIA_ESPECIAL[item_category_id]
    principal, _, segunda = nombre.partition(" - ")
    return principal, segunda or "General"


CIUDAD_ALIAS: dict[str, str] = {
    "Сергиев": "Сергиев Посад",
    "Выездная": "Выездная торговля",
    "Интернет-магазин": "Онлайн",
    "Цифровой": "Онлайн",
}


def leer_crudos(raw_dir: Path) -> dict[str, pd.DataFrame]:
    """Lee los CSV de Kaggle.

    Args:
        raw_dir: Carpeta con los CSV originales.

    Returns:
        Diccionario nombre → DataFrame.
    """
    nombres = ["sales_train", "items", "item_categories", "shops", "test"]
    return {n: pd.read_csv(raw_dir / f"{n}.csv") for n in nombres}


def limpiar_ventas(ventas: pd.DataFrame) -> pd.DataFrame:
    """Aplica la limpieza de la Fase 2.

    Args:
        ventas: ``sales_train.csv`` original.

    Returns:
        Ventas sin duplicados, con precio > 0 y tiendas consolidadas.
    """
    limpio = ventas.drop_duplicates()
    limpio = limpio.loc[limpio["item_price"].gt(0)].copy()
    limpio["shop_id"] = limpio["shop_id"].replace(SHOP_ID_MAP)
    limpio["ingresos"] = limpio["item_cnt_day"] * limpio["item_price"]
    return limpio


def ciudad(nombre_tienda: str) -> str:
    """Ciudad (primera palabra) del nombre de la tienda, como en Fase 2.

    Args:
        nombre_tienda: Nombre original en ruso.

    Returns:
        Nombre de la ciudad.
    """
    texto = str(nombre_tienda).strip().lstrip("!").strip()
    token = texto.split()[0] if texto else "desconocida"
    return CIUDAD_ALIAS.get(token, token)


def ventas_por_categoria(ventas: pd.DataFrame, items: pd.DataFrame):
    """Agrega unidades e ingresos por (mes, tienda, categoría).

    Args:
        ventas: Ventas limpias.
        items: Catálogo de productos.

    Returns:
        DataFrame agregado con tipos compactos.
    """
    con_cat = ventas.merge(
        items[["item_id", "item_category_id"]], on="item_id"
    )
    agregado = con_cat.groupby(
        ["date_block_num", "shop_id", "item_category_id"], as_index=False
    ).agg(unidades=("item_cnt_day", "sum"), ingresos=("ingresos", "sum"))
    return agregado.astype(
        {
            "date_block_num": "int8",
            "shop_id": "int8",
            "item_category_id": "int8",
            "unidades": "int32",
            "ingresos": "float32",
        }
    )


def mensual_por_par(ventas: pd.DataFrame) -> pd.DataFrame:
    """Ventas netas y precio medio por (mes, tienda, producto).

    Args:
        ventas: Ventas limpias.

    Returns:
        Historial mensual con transacciones.
    """
    return ventas.groupby(
        ["date_block_num", "shop_id", "item_id"], as_index=False
    ).agg(
        unidades=("item_cnt_day", "sum"),
        ingresos=("ingresos", "sum"),
        precio=("item_price", "mean"),
    )


def top_productos(mensual: pd.DataFrame) -> pd.DataFrame:
    """Los ``TOP_N`` productos con más unidades por (mes, tienda).

    Args:
        mensual: Historial mensual por par.

    Returns:
        Subconjunto del historial con tipos compactos.
    """
    orden = mensual.sort_values("unidades", ascending=False)
    top = orden.groupby(["date_block_num", "shop_id"]).head(TOP_N)
    top = top.sort_values(["date_block_num", "shop_id", "unidades"])
    return top[
        ["date_block_num", "shop_id", "item_id", "unidades", "ingresos"]
    ].astype(
        {
            "date_block_num": "int8",
            "shop_id": "int8",
            "item_id": "int32",
            "unidades": "int32",
            "ingresos": "float32",
        }
    )


def historial_pares_test(
    mensual: pd.DataFrame, test: pd.DataFrame
) -> pd.DataFrame:
    """Historial del mes 34 para los pares de ``test.csv``.

    Replica lo que calcula el ``LagFeatureBuilder`` del pipeline: lags
    del par recortados a [0, 20], medias móviles, meses desde la primera
    venta y precio medio del producto en el mes 33.

    Args:
        mensual: Historial mensual por par.
        test: ``test.csv`` original.

    Returns:
        Un registro por par de ``test.csv``.
    """
    pares = test[["shop_id", "item_id"]].copy()
    pares["shop_id"] = pares["shop_id"].replace(SHOP_ID_MAP)
    conteo = mensual.assign(
        unidades=mensual["unidades"].clip(*TARGET_CLIP)
    ).set_index(["date_block_num", "shop_id", "item_id"])["unidades"]

    resultado = pares.copy()
    lags = {}
    for k in range(1, 13):
        llaves = pd.MultiIndex.from_arrays(
            [
                np.full(len(pares), TEST_BLOCK - k),
                pares["shop_id"],
                pares["item_id"],
            ]
        )
        lags[k] = conteo.reindex(llaves).fillna(0).to_numpy(np.float32)
    for k in LAGS:
        resultado[f"lag_{k}"] = lags[k]
    resultado["media_3"] = np.mean([lags[k] for k in (1, 2, 3)], axis=0)
    resultado["media_6"] = np.mean([lags[k] for k in range(1, 7)], axis=0)

    vendido = mensual.loc[mensual["unidades"].gt(0)]
    primera = vendido.groupby(["shop_id", "item_id"])["date_block_num"].min()
    primera = primera.reindex(
        pd.MultiIndex.from_frame(pares[["shop_id", "item_id"]])
    ).to_numpy()
    resultado["meses_desde_primera_venta"] = np.where(
        np.isnan(primera), 0, TEST_BLOCK - primera
    ).astype(np.int8)

    mes_previo = mensual.loc[mensual["date_block_num"].eq(TEST_BLOCK - 1)]
    precio = mes_previo.groupby("item_id")["precio"].mean()
    resultado["precio_mes_anterior"] = (
        resultado["item_id"].map(precio).astype("float32")
    )
    resultado["unidades_historicas"] = (
        mensual.groupby(["shop_id", "item_id"])["unidades"]
        .sum()
        .reindex(pd.MultiIndex.from_frame(pares[["shop_id", "item_id"]]))
        .fillna(0)
        .to_numpy(np.int32)
    )
    redondeo = {c: 3 for c in resultado.columns if c.startswith("media")}
    return resultado.round(redondeo).astype(
        {"shop_id": "int8", "item_id": "int32"}
    )


def catalogos(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Catálogos de tiendas, categorías y productos.

    Args:
        raw: CSV originales.

    Returns:
        Diccionario nombre de archivo → DataFrame.
    """
    test_shops = set(raw["test"]["shop_id"].replace(SHOP_ID_MAP))
    test_items = set(raw["test"]["item_id"])

    tiendas = raw["shops"].copy()
    tiendas = tiendas.loc[~tiendas["shop_id"].isin(SHOP_ID_MAP)]
    tiendas = tiendas.rename(columns={"shop_name": "nombre"})
    tiendas["nombre"] = tiendas["nombre"].str.strip()
    tiendas["ciudad"] = tiendas["nombre"].map(ciudad)
    tiendas["en_test"] = tiendas["shop_id"].isin(test_shops)

    categorias = raw["item_categories"].rename(
        columns={"item_category_name": "nombre_ru"}
    )
    categorias["nombre"] = categorias["item_category_id"].map(CATEGORIAS_ES)
    jerarquia = [
        dividir_categoria(i, n)
        for i, n in zip(
            categorias["item_category_id"], categorias["nombre"], strict=True
        )
    ]
    categorias["familia"] = [f for f, _ in jerarquia]
    categorias["subcategoria"] = [s for _, s in jerarquia]

    productos = raw["items"].rename(columns={"item_name": "nombre"})
    productos["nombre"] = productos["nombre"].str.strip()
    productos["en_test"] = productos["item_id"].isin(test_items)

    return {
        "catalogo_tiendas.csv": tiendas[
            ["shop_id", "nombre", "ciudad", "en_test"]
        ],
        "catalogo_categorias.csv": categorias[
            [
                "item_category_id",
                "nombre",
                "familia",
                "subcategoria",
                "nombre_ru",
            ]
        ],
        "catalogo_productos.parquet": productos[
            ["item_id", "nombre", "item_category_id", "en_test"]
        ],
    }


def guardar(nombre: str, frame: pd.DataFrame, destino: Path) -> None:
    """Escribe un archivo en ``destino`` según su extensión.

    Args:
        nombre: Nombre del archivo (``.csv`` o ``.parquet``).
        frame: Datos a guardar.
        destino: Carpeta de salida.
    """
    ruta = destino / nombre
    if nombre.endswith(".csv"):
        frame.to_csv(ruta, index=False, encoding="utf-8")
    else:
        frame.to_parquet(ruta, index=False, compression="zstd")
    print(f"{nombre:<40} {len(frame):>9,} filas {ruta.stat().st_size:>11,} B")


def main() -> None:
    """Punto de entrada del script."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=Path("../Proyecto1_DEVELCD/data/raw"),
        help="Carpeta con los CSV de Kaggle.",
    )
    parser.add_argument("--destino", type=Path, default=DESTINO)
    args = parser.parse_args()

    raw = leer_crudos(args.raw_dir)
    ventas = limpiar_ventas(raw["sales_train"])
    mensual = mensual_por_par(ventas)
    args.destino.mkdir(parents=True, exist_ok=True)

    salidas = {
        "ventas_mes_tienda_categoria.parquet": ventas_por_categoria(
            ventas, raw["items"]
        ),
        "top_productos_mes_tienda.parquet": top_productos(mensual),
        "pares_test.parquet": historial_pares_test(mensual, raw["test"]),
        **catalogos(raw),
    }
    for nombre, frame in salidas.items():
        guardar(nombre, frame, args.destino)


if __name__ == "__main__":
    main()
