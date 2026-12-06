"""Configuración de la web app: URL del API, rutas, menú, textos y paleta.

Regla de capas: ``core/`` solo guarda configuración; no lee datos ni
dibuja nada.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = BASE_DIR / "data"

# --- API -----------------------------------------------------------------
SALES_API_URL: str = os.getenv(
    "SALES_API_URL", "http://127.0.0.1:8000"
).rstrip("/")
TIMEOUT_CONEXION_S: float = 3.0
TIMEOUT_LECTURA_S: float = 30.0
TIMEOUT_HEALTH_S: float = 3.0

# --- Archivos de datos (generados por scripts/build_dashboard_data.py) ----
ARCHIVO_VENTAS: Path = DATA_DIR / "ventas_mes_tienda_categoria.parquet"
ARCHIVO_TOP_PRODUCTOS: Path = DATA_DIR / "top_productos_mes_tienda.parquet"
ARCHIVO_PARES_TEST: Path = DATA_DIR / "pares_test.parquet"
ARCHIVO_TIENDAS: Path = DATA_DIR / "catalogo_tiendas.csv"
ARCHIVO_CATEGORIAS: Path = DATA_DIR / "catalogo_categorias.csv"
ARCHIVO_PRODUCTOS: Path = DATA_DIR / "catalogo_productos.parquet"

# --- Negocio ---------------------------------------------------------------
PRIMER_ANIO: int = 2013
MES_PREDICCION: int = 34  # noviembre 2015, único mes que predice la app
ETIQUETA_MES_PREDICCION: str = "Noviembre 2015 (mes 34)"
MIN_PARES: int = 1
MAX_PARES: int = 8
CLIP_PREDICCION: tuple[float, float] = (0.0, 20.0)
TOP_N_GRAFICAS: int = 15

MESES_ES: tuple[str, ...] = (
    "ene", "feb", "mar", "abr", "may", "jun",
    "jul", "ago", "sep", "oct", "nov", "dic",
)  # fmt: skip
MESES_LARGOS_ES: tuple[str, ...] = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
    "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)  # fmt: skip

# --- Menú (tarjetas de la barra lateral) ------------------------------------
VISTA_DASHBOARD: str = "dashboard"
VISTA_PREDICCION: str = "prediccion"
MENU: tuple[dict[str, str], ...] = (
    {
        "clave": VISTA_DASHBOARD,
        "icono": ":material/monitoring:",
        "nombre": "Dashboard",
        "frase": "Analítica de las ventas históricas (2013–2015).",
    },
    {
        "clave": VISTA_PREDICCION,
        "icono": ":material/online_prediction:",
        "nombre": "Predicción",
        "frase": (
            "Estimación con el API para una o varias combinaciones "
            "tienda-producto."
        ),
    },
)

# --- Nombres de columnas para negocio ---------------------------------------
COLUMNAS_ES: dict[str, str] = {
    "periodo": "Mes",
    "tienda": "Tienda",
    "categoria": "Categoría",
    "familia": "Familia",
    "producto": "Producto",
    "unidades": "Unidades vendidas",
    "ingresos": "Ingresos (RUB)",
    "anio": "Año",
    "mes": "Mes del año",
}

# --- Mensajes de error del cliente HTTP --------------------------------------
MSG_SIN_CONEXION: str = (
    "No se pudo conectar con el servicio de predicción. "
    "Verifica que esté en ejecución."
)
MSG_TIMEOUT: str = (
    "El servicio tardó demasiado en responder. Intenta de nuevo."
)
MSG_422: str = "El servicio rechazó los datos: {detalle}."
MSG_MODELO_NO_CARGADO: str = (
    "El servicio de predicción está activo pero el modelo no está cargado "
    "({detalle}). Las predicciones no estarán disponibles."
)

# --- Paleta (tema claro y oscuro) -------------------------------------------
# PROVISIONAL hasta recibir los colores de la Universidad Galileo: paleta de
# referencia validada (CVD y contraste). Cambiar aquí y en
# .streamlit/config.toml; ver docs/decisions.md.
PALETA: dict[str, dict[str, str | list[str]]] = {
    "light": {
        "primario": "#257de0",
        "acento": "#f47230",
        "superficie": "#ffffff",
        "texto": "#191919",
        "texto_secundario": "#666666",
        "grilla": "#e5e5e5",
        "error_fila": "rgba(220, 60, 61, 0.15)",
        "secuencial": [
            "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced",
            "#2370cd", "#1757ac", "#0e3d7e",
        ],
    },
    "dark": {
        "primario": "#338ced",
        "acento": "#e76624",
        "superficie": "#191919",
        "texto": "#efefef",
        "texto_secundario": "#9c9c9c",
        "grilla": "#333333",
        "error_fila": "rgba(220, 60, 61, 0.30)",
        "secuencial": [
            "#0e3d7e", "#1757ac", "#2370cd", "#338ced",
            "#6aabf1", "#9dc8f7", "#cce3fd",
        ],
    },
}  # fmt: skip
