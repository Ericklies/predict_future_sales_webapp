"""Pruebas de las vistas con ``streamlit.testing`` (API simulado)."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import requests
from streamlit.testing.v1 import AppTest

from core import config

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _salud_ok() -> MagicMock:
    respuesta = MagicMock(status_code=200)
    respuesta.json.return_value = {"status": "ok", "model_loaded": True}
    return respuesta


def _iniciar() -> AppTest:
    return AppTest.from_file(APP, default_timeout=120).run()


def test_dashboard_sin_api_y_filtros() -> None:
    """El Dashboard funciona sin API y los KPIs muestran la variación."""
    with patch("requests.get", side_effect=requests.ConnectionError):
        app = _iniciar()
        assert not app.exception
        assert len(app.metric) == 4
        assert all(not m.delta for m in app.metric[:3])

        app.multiselect(key="filtro_tiendas").set_value([31]).run()
        assert not app.exception
        assert "% vs total" in app.metric[0].delta


def test_prediccion_banner_si_api_caido() -> None:
    """Sin API, la vista Predicción muestra el banner de advertencia."""
    with patch("requests.get", side_effect=requests.ConnectionError):
        app = _iniciar()
        app.button(key="menu_prediccion").click().run()
        assert not app.exception
        assert app.warning[0].value == config.MSG_SIN_CONEXION


def test_prediccion_varios_pares_con_error_por_fila() -> None:
    """Agregar un par y predecir n pares muestra la tabla del modal."""
    respuesta = MagicMock(status_code=200)
    respuesta.json.return_value = [
        {
            "uuid": "a",
            "item_cnt_month": 1.25,
            "timestamp": "2026-12-06 10:00:00",
            "error": None,
        },
        {
            "uuid": "b",
            "item_cnt_month": None,
            "timestamp": "2026-12-06 10:00:00",
            "error": "El modelo generó un valor no numérico o infinito",
        },
        {
            "uuid": "c",
            "item_cnt_month": 0.5,
            "timestamp": "2026-12-06 10:00:00",
            "error": None,
        },
    ]
    with (
        patch("requests.get", return_value=_salud_ok()),
        patch("requests.post", return_value=respuesta) as post,
    ):
        app = _iniciar()
        app.button(key="menu_prediccion").click().run()
        mas = next(b for b in app.button if b.label == "+")
        mas.click().run()
        boton = next(b for b in app.button if b.label == "Predecir 3 pares")
        boton.click().run()
        assert not app.exception
        enviado = post.call_args.kwargs["json"]
        assert len(enviado) == 3
        assert all(f["date_block_num"] == 34 for f in enviado)
        assert any("con error" in w.value for w in app.warning)


def _responder_lote(*_: object, **kwargs: object) -> MagicMock:
    """Simula ``/predict_multiple_rows``: 1 unidad por fila."""
    respuesta = MagicMock(status_code=200)
    respuesta.json.return_value = [
        {
            "uuid": f"u{i}",
            "item_cnt_month": 1.0,
            "timestamp": "2026-12-06 10:00:00",
            "error": None,
        }
        for i, _ in enumerate(kwargs["json"])
    ]
    return respuesta


def test_prediccion_total_todas_las_tiendas() -> None:
    """Un producto en todas las tiendas suma la predicción de 42 pares."""
    with (
        patch("requests.get", return_value=_salud_ok()),
        patch("requests.post", side_effect=_responder_lote) as post,
    ):
        app = _iniciar()
        app.button(key="menu_prediccion").click().run()
        app.selectbox(key="tienda_uno").set_value(-1).run()
        assert not app.exception
        boton = next(
            b for b in app.button if b.label.startswith("Predecir total")
        )
        assert boton.label == "Predecir total (42 pares)"
        boton.click().run()
        assert not app.exception
        enviado = post.call_args.kwargs["json"]
        assert len(enviado) == 42
        assert len({f["shop_id"] for f in enviado}) == 42
        assert {f["item_id"] for f in enviado} == {20949}
        valores = [m.value for m in app.metric]
        assert "42.0 unidades" in valores
