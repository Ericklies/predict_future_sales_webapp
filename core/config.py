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
ARCHIVO_LOGO: Path = BASE_DIR / "assets" / "logo_galileo.png"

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
    "familia": "Categoría principal",
    "subcategoria": "Categoría 2",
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
# Colores institucionales de la Universidad Galileo:
#   azul marino #002B5C (mar), terracota #E2725B (tierra),
#   celeste #5DADE2 (firmamento) y dorado #B89A59 (fondo del logo).
AZUL_GALILEO: str = "#002b5c"
DORADO_GALILEO: str = "#b89a59"
# Tema claro: marcas en azul marino; tema oscuro: marcas en celeste (el azul
# marino no contrasta sobre fondo oscuro). Validado: contraste >= 3:1 de las
# marcas contra la superficie y separación OKLab entre series >= 25 (normal)
# y >= 19 (daltonismo simulado). Debe coincidir con .streamlit/config.toml.
PALETA: dict[str, dict[str, str | list[str]]] = {
    "light": {
        "primario": "#002b5c",
        "acento": "#e2725b",
        "superficie": "#ffffff",
        "texto": "#1a1f29",
        "texto_secundario": "#5b6472",
        "grilla": "#e3e8ef",
        "error_fila": "rgba(226, 114, 91, 0.20)",
        "secuencial": [
            "#e3f1fb", "#b9dcf3", "#8ec5ea", "#5dade2",
            "#2f7fbf", "#0f5491", "#002b5c",
        ],
    },
    "dark": {
        "primario": "#5dade2",
        "acento": "#e2725b",
        "superficie": "#0e1726",
        "texto": "#e8eef6",
        "texto_secundario": "#9aa8bb",
        "grilla": "#22304a",
        "error_fila": "rgba(226, 114, 91, 0.30)",
        "secuencial": [
            "#0d2a4d", "#0f4677", "#1d659f", "#3a89c7",
            "#5dade2", "#94c9ee", "#cfe6f8",
        ],
    },
}  # fmt: skip
