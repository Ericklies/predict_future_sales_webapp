"""Cliente HTTP del API de predicción y manejo de errores.

Regla de capas: este módulo obtiene datos del API y NO dibuja nada. Los
errores se traducen a ``ApiError`` con un mensaje en español listo para
mostrar.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import requests

from core import config


class ApiError(Exception):
    """Error del API con mensaje en español para el usuario."""

    def __init__(self, mensaje: str, codigo: int | None = None) -> None:
        """Crea el error.

        Args:
            mensaje: Texto listo para mostrar.
            codigo: Código HTTP, si hubo respuesta.
        """
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.codigo = codigo


@dataclass
class EstadoApi:
    """Resultado de ``/health``.

    Attributes:
        disponible: El API respondió.
        modelo_cargado: El modelo está listo para predecir.
        mensaje: Detalle para mostrar si algo falla.
    """

    disponible: bool
    modelo_cargado: bool
    mensaje: str | None = None


def a_nativo(valor: Any) -> int | float | str | None:
    """Convierte numpy/pandas a tipos serializables de Python.

    Args:
        valor: Valor posiblemente ``numpy.int64``/``numpy.float64``.

    Returns:
        ``int``, ``float``, ``str`` o ``None``.
    """
    if valor is None or valor == "NA":
        return None
    if hasattr(valor, "item"):
        valor = valor.item()
    if isinstance(valor, float) and valor != valor:  # NaN no es JSON
        return None
    if isinstance(valor, bool | int | float | str):
        return valor
    return str(valor)


def _fila_json(fila: dict[str, Any]) -> dict[str, Any]:
    """Asegura tipos nativos en una fila antes de enviarla.

    Args:
        fila: Columnas de entrada.

    Returns:
        Copia con valores nativos.
    """
    return {clave: a_nativo(valor) for clave, valor in fila.items()}


def _detalle_422(respuesta: requests.Response) -> str:
    """Resume el ``detail`` estándar de FastAPI en una línea.

    Args:
        respuesta: Respuesta 422.

    Returns:
        Texto con campo y motivo.
    """
    try:
        detalle = respuesta.json().get("detail")
    except ValueError:
        return respuesta.text[:200]
    if isinstance(detalle, list):
        partes = []
        for error in detalle:
            campo = ".".join(
                str(p) for p in error.get("loc", []) if p != "body"
            )
            partes.append(f"{campo or 'cuerpo'}: {error.get('msg', '')}")
        return "; ".join(partes)
    return str(detalle)


def _post(ruta: str, cuerpo: Any) -> Any:
    """POST al API con timeouts y traducción de errores.

    Args:
        ruta: Ruta del endpoint (``/predict_one_row``...).
        cuerpo: JSON a enviar.

    Returns:
        JSON de la respuesta.

    Raises:
        ApiError: Conexión, timeout, 422, 5xx u otro código.
    """
    url = f"{config.SALES_API_URL}{ruta}"
    try:
        respuesta = requests.post(
            url,
            json=cuerpo,
            timeout=(config.TIMEOUT_CONEXION_S, config.TIMEOUT_LECTURA_S),
        )
    except requests.exceptions.Timeout as exc:
        raise ApiError(config.MSG_TIMEOUT) from exc
    except requests.exceptions.ConnectionError as exc:
        raise ApiError(config.MSG_SIN_CONEXION) from exc

    if respuesta.status_code == 422:
        raise ApiError(
            config.MSG_422.format(detalle=_detalle_422(respuesta)), 422
        )
    if respuesta.status_code == 503:
        raise ApiError(
            config.MSG_MODELO_NO_CARGADO.format(
                detalle=respuesta.json().get("detail", "sin detalle")
            ),
            503,
        )
    if respuesta.status_code >= 500:
        detalle = respuesta.json().get("detail", respuesta.text[:200])
        raise ApiError(
            f"El modelo no pudo generar la predicción: {detalle}.",
            respuesta.status_code,
        )
    if respuesta.status_code != 200:
        raise ApiError(
            f"Respuesta inesperada del servicio ({respuesta.status_code}).",
            respuesta.status_code,
        )
    return respuesta.json()


def consultar_salud() -> EstadoApi:
    """Consulta ``/health``.

    Returns:
        Estado del API y del modelo (nunca lanza excepción).
    """
    url = f"{config.SALES_API_URL}/health"
    try:
        respuesta = requests.get(url, timeout=config.TIMEOUT_HEALTH_S)
    except requests.exceptions.Timeout:
        return EstadoApi(False, False, config.MSG_TIMEOUT)
    except requests.exceptions.ConnectionError:
        return EstadoApi(False, False, config.MSG_SIN_CONEXION)
    try:
        cuerpo = respuesta.json()
    except ValueError:
        cuerpo = {}
    if respuesta.status_code == 200 and cuerpo.get("model_loaded"):
        return EstadoApi(True, True)
    detalle = cuerpo.get("detail", f"código {respuesta.status_code}")
    return EstadoApi(
        True, False, config.MSG_MODELO_NO_CARGADO.format(detalle=detalle)
    )


def predecir_una(fila: dict[str, Any]) -> dict[str, Any]:
    """Llama a ``/predict_one_row``.

    Args:
        fila: ``date_block_num``, ``shop_id`` e ``item_id``.

    Returns:
        ``{"uuid", "item_cnt_month", "timestamp"}``.

    Raises:
        ApiError: Si la llamada falla.
    """
    return _post("/predict_one_row", _fila_json(fila))


def predecir_varias(filas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Llama a ``/predict_multiple_rows`` con un arreglo JSON plano.

    Args:
        filas: Lista de filas (1 a 1000).

    Returns:
        Un resultado por fila, en el mismo orden.

    Raises:
        ApiError: Si la llamada completa falla.
    """
    return _post("/predict_multiple_rows", [_fila_json(f) for f in filas])


def predecir_en_lotes(
    filas: list[dict[str, Any]],
    progreso: Callable[[int, int], None] | None = None,
    tamano: int = config.TAMANO_LOTE,
) -> list[dict[str, Any]]:
    """Predice muchas filas en llamadas de hasta ``tamano`` filas.

    El API acepta como máximo 1000 filas por solicitud, así que la
    predicción consolidada divide el envío en lotes consecutivos.

    Args:
        filas: Filas a predecir (cualquier cantidad ≥ 1).
        progreso: Función opcional ``(lotes_listos, total_lotes)`` que se
            llama al terminar cada lote.
        tamano: Filas por solicitud.

    Returns:
        Un resultado por fila, en el mismo orden.

    Raises:
        ApiError: Si falla alguna solicitud completa (se detiene ahí).
    """
    total_lotes = -(-len(filas) // tamano)
    resultados: list[dict[str, Any]] = []
    for numero, inicio in enumerate(range(0, len(filas), tamano), start=1):
        resultados += predecir_varias(filas[inicio : inicio + tamano])
        if progreso is not None:
            progreso(numero, total_lotes)
    return resultados
