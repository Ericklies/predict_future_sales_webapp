"""Toma las capturas de ``docs/screenshots/`` con Playwright.

Requisitos (herramienta de desarrollo, no está en requirements.txt)::

    pip install playwright && python -m playwright install chromium

Con el API en :8000 y la web app en :8501 corriendo::

    python scripts/capturas.py [--url http://localhost:8501]
"""

import argparse
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

DESTINO = Path(__file__).resolve().parent.parent / "docs" / "screenshots"
ESPERA_MS = 120_000


def _esperar_app(page: Page) -> None:
    """Espera a que Streamlit termine de ejecutar el script.

    Args:
        page: Página de Playwright.
    """
    page.wait_for_selector("[data-testid='stApp']", timeout=ESPERA_MS)
    page.wait_for_function(
        "() => !document.querySelector(\"[data-testid='stStatusWidget']\")",
        timeout=ESPERA_MS,
    )
    page.wait_for_timeout(1500)


def _elegir(page: Page, etiqueta: str, texto: str) -> None:
    """Escribe en un multiselect/selectbox y elige la primera opción.

    Args:
        page: Página de Playwright.
        etiqueta: Etiqueta visible del widget.
        texto: Texto a buscar.
    """
    widget = page.get_by_label(etiqueta, exact=False).first
    widget.click()
    widget.fill(texto)
    page.keyboard.press("Enter")
    page.keyboard.press("Escape")
    _esperar_app(page)


def capturar_dashboard(page: Page, url: str, sufijo: str) -> None:
    """Dashboard con filtros activos.

    Args:
        page: Página de Playwright.
        url: URL de la web app.
        sufijo: ``claro`` u ``oscuro``.
    """
    page.goto(url)
    _esperar_app(page)
    _elegir(page, "Tienda", "(31)")
    _elegir(page, "Tienda", "(25)")
    _elegir(page, "Categoría de producto", "Juegos - PS4")
    page.screenshot(path=DESTINO / f"01_dashboard_filtros_{sufijo}.png")
    page.mouse.wheel(0, 2600)
    page.wait_for_timeout(1000)
    page.screenshot(path=DESTINO / f"02_dashboard_graficas_{sufijo}.png")


def capturar_jerarquia(page: Page, url: str) -> None:
    """Gráfica 3 con la categoría principal "Cine" seleccionada.

    Args:
        page: Página de Playwright.
        url: URL de la web app.
    """
    page.goto(url)
    _esperar_app(page)
    selector = page.get_by_role("combobox", name="Categoría principal")
    selector.click()
    selector.fill("Cine")
    page.keyboard.press("Enter")
    _esperar_app(page)
    page.get_by_text("3.1 Categoría principal").scroll_into_view_if_needed()
    page.mouse.wheel(0, -120)
    page.wait_for_timeout(800)
    page.screenshot(path=DESTINO / "02b_dashboard_categorias_claro.png")
    page.get_by_text("3.3 Productos más vendidos").scroll_into_view_if_needed()
    page.mouse.wheel(0, 250)
    page.wait_for_timeout(800)
    page.screenshot(path=DESTINO / "02c_dashboard_productos_claro.png")


def capturar_prediccion(page: Page, url: str) -> None:
    """Predicción de 1 par y de n pares con sus modales.

    Args:
        page: Página de Playwright.
        url: URL de la web app.
    """
    page.goto(url)
    _esperar_app(page)
    page.get_by_role("button", name="Predicción").click()
    _esperar_app(page)
    page.get_by_text("Historial de ventas (calculado)").first.click()
    page.wait_for_timeout(800)
    page.screenshot(path=DESTINO / "03_prediccion_formulario.png")
    page.get_by_role("button", name="Predecir", exact=True).click()
    page.wait_for_selector("[role='dialog']", timeout=ESPERA_MS)
    page.wait_for_timeout(1000)
    page.screenshot(path=DESTINO / "04_prediccion_1_par_modal.png")
    page.keyboard.press("Escape")
    page.wait_for_timeout(800)
    capturar_total(page)

    page.get_by_role("tab", name="Varias combinaciones").click()
    _esperar_app(page)
    page.get_by_role("button", name="+", exact=True).click()
    _esperar_app(page)
    panel = page.locator("[role='tabpanel']:visible")
    for posicion, tienda in ((1, "(25)"), (2, "(28)")):
        selector = panel.get_by_label("Tienda").nth(posicion)
        selector.click()
        selector.fill(tienda)
        page.keyboard.press("Enter")
        _esperar_app(page)
    page.screenshot(path=DESTINO / "05_prediccion_n_pares_matriz.png")
    page.get_by_role("button", name="Predecir 3 pares").click()
    page.wait_for_selector("[role='dialog']", timeout=ESPERA_MS)
    page.wait_for_timeout(1500)
    page.screenshot(path=DESTINO / "06_prediccion_n_pares_modal.png")


def capturar_total(page: Page) -> None:
    """Predicción consolidada: todas las tiendas × categoría Cine.

    Args:
        page: Página de Playwright en la pestaña "Una combinación".
    """
    panel = page.locator("[role='tabpanel']:visible")
    for etiqueta, texto in (
        ("Tienda", "Todas las tiendas"),
        ("Categoría principal", "Cine"),
    ):
        selector = panel.get_by_label(etiqueta, exact=True).first
        selector.click()
        selector.fill(texto)
        page.keyboard.press("Enter")
        _esperar_app(page)
    page.get_by_text("Historial de ventas (calculado)").first.click()
    page.wait_for_timeout(800)
    page.screenshot(path=DESTINO / "07_prediccion_total_formulario.png")
    page.get_by_role("button", name="Predecir total").click()
    page.wait_for_selector("[role='dialog']", timeout=ESPERA_MS)
    page.wait_for_timeout(1500)
    page.screenshot(path=DESTINO / "08_prediccion_total_modal.png")
    page.keyboard.press("Escape")
    page.wait_for_timeout(800)


def main() -> None:
    """Punto de entrada."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8501")
    args = parser.parse_args()
    DESTINO.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        for esquema, sufijo in (("light", "claro"), ("dark", "oscuro")):
            contexto = navegador.new_context(
                viewport={"width": 1440, "height": 1000},
                color_scheme=esquema,
                locale="es-GT",
            )
            pagina = contexto.new_page()
            capturar_dashboard(pagina, args.url, sufijo)
            if esquema == "light":
                capturar_jerarquia(pagina, args.url)
                capturar_prediccion(pagina, args.url)
            contexto.close()
        navegador.close()
    print(f"Capturas en {DESTINO}")


if __name__ == "__main__":
    main()
