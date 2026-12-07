"""Pruebas del cliente HTTP (sin API real: requests simulado)."""

from unittest.mock import MagicMock, patch

import numpy as np
import pytest
import requests

from components.modales import fecha_pantalla
from core import config
from services import api


def _respuesta(codigo: int, cuerpo: object) -> MagicMock:
    respuesta = MagicMock(status_code=codigo)
    respuesta.json.return_value = cuerpo
    respuesta.text = str(cuerpo)
    return respuesta


def test_a_nativo_convierte_numpy_y_na() -> None:
    assert type(api.a_nativo(np.int64(5))) is int
    assert type(api.a_nativo(np.float64(1.5))) is float
    assert api.a_nativo("NA") is None
    assert api.a_nativo(float("nan")) is None


def test_sin_conexion() -> None:
    with patch.object(
        api.requests, "post", side_effect=requests.ConnectionError
    ):
        with pytest.raises(api.ApiError) as error:
            api.predecir_una({"date_block_num": 34})
    assert error.value.mensaje == config.MSG_SIN_CONEXION


def test_timeout() -> None:
    with patch.object(api.requests, "post", side_effect=requests.Timeout):
        with pytest.raises(api.ApiError) as error:
            api.predecir_una({"date_block_num": 34})
    assert error.value.mensaje == config.MSG_TIMEOUT


def test_422_con_detalle() -> None:
    cuerpo = {
        "detail": [
            {"loc": ["body", "item_id"], "msg": "Field required"},
        ]
    }
    with patch.object(
        api.requests, "post", return_value=_respuesta(422, cuerpo)
    ):
        with pytest.raises(api.ApiError) as error:
            api.predecir_una({"date_block_num": 34})
    assert error.value.codigo == 422
    assert error.value.mensaje.startswith("El servicio rechazó los datos:")
    assert "item_id: Field required" in error.value.mensaje


def test_envia_tipos_nativos() -> None:
    respuesta = _respuesta(200, {"uuid": "u", "item_cnt_month": 1.0})
    with patch.object(api.requests, "post", return_value=respuesta) as post:
        api.predecir_varias(
            [{"date_block_num": np.int64(34), "shop_id": np.int16(5)}]
        )
    enviado = post.call_args.kwargs["json"]
    assert enviado == [{"date_block_num": 34, "shop_id": 5}]
    assert type(enviado[0]["shop_id"]) is int


def test_health_503() -> None:
    cuerpo = {"status": "degraded", "detail": "No existe el archivo"}
    with patch.object(
        api.requests, "get", return_value=_respuesta(503, cuerpo)
    ):
        estado = api.consultar_salud()
    assert estado.disponible and not estado.modelo_cargado
    assert "No existe el archivo" in estado.mensaje


def test_fecha_pantalla() -> None:
    assert fecha_pantalla("2026-12-04 20:10:36") == "04/12/2026 - 20:10:36"
    assert fecha_pantalla(None) == "—"


def test_predecir_en_lotes_divide_en_solicitudes_de_1000() -> None:
    """2500 filas → 3 llamadas (1000, 1000, 500) y progreso por lote."""

    def responder(*_: object, **kwargs: object) -> MagicMock:
        cuerpo = kwargs["json"]
        respuesta = MagicMock(status_code=200)
        respuesta.json.return_value = [
            {"uuid": "u", "item_cnt_month": 1.0, "timestamp": "t"}
            for _ in cuerpo
        ]
        return respuesta

    filas = [
        {"date_block_num": 34, "shop_id": 5, "item_id": i} for i in range(2500)
    ]
    avances: list[tuple[int, int]] = []
    with patch("requests.post", side_effect=responder) as post:
        resultado = api.predecir_en_lotes(
            filas, lambda listos, total: avances.append((listos, total))
        )
    tamanos = [len(c.kwargs["json"]) for c in post.call_args_list]
    assert tamanos == [1000, 1000, 500]
    assert len(resultado) == 2500
    assert avances == [(1, 3), (2, 3), (3, 3)]
