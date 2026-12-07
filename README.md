# Web app — Predict Future Sales

Web app en **Streamlit** para el equipo de negocio de 1C Company:

- **Dashboard**: analítica de las ventas históricas (enero 2013 – octubre
  2015). Funciona **sin** el API.
- **Predicción**: estima las unidades de noviembre 2015 de una o varias
  combinaciones tienda-producto llamando al
  [API de predicción](https://github.com/Ericklies/predict_future_sales_api).

La web app **no carga el modelo**: solo consume el API por HTTP/JSON.

Decisiones de diseño: [docs/decisions.md](docs/decisions.md) ·
Integración: [docs/integration_check.md](docs/integration_check.md) ·
Guion del video: [docs/guion_video.md](docs/guion_video.md)

## Arranque rápido (local)

Requiere **Python 3.11** y, para Predicción, el API corriendo en
`http://127.0.0.1:8000`.

```bash
cd predict_future_sales_webapp
python -m venv .venv
source .venv/Scripts/activate        # Windows (Git Bash)
# source .venv/bin/activate          # Linux / macOS
pip install -r requirements.txt
streamlit run app.py                 # http://localhost:8501
```

Otra URL del API: variable `SALES_API_URL` (o archivo `.env`, ver
`.env.example`). Por defecto `http://127.0.0.1:8000`.

### API + web app con Docker

Con los dos repos clonados lado a lado:

```bash
cd predict_future_sales_webapp
docker compose up --build    # API :8000 y web app :8501
```

## Estructura y regla de capas

```
app.py                    # entrada: config de página, menú y vista activa
.streamlit/config.toml    # tema claro + oscuro
core/config.py            # SALES_API_URL, rutas, menú, nombres ES, paleta
services/data.py          # carga con caché, filtros, agregaciones
services/api.py           # cliente HTTP + manejo de errores
components/               # menu, filtros, kpis, charts, forms, modales,
                          # tema, encabezado (logo + estilo de marca)
assets/logo_galileo.png   # logo de la Universidad Galileo
views/dashboard.py        # vista Dashboard
views/prediccion.py       # vista Predicción
data/                     # agregados ligeros (2 MB) para Dashboard y formulario
scripts/build_dashboard_data.py   # genera data/ desde los CSV de Kaggle
tests/                    # pytest + streamlit.testing
```

| Capa | Responsabilidad | No hace |
|---|---|---|
| `views/` | Arma la pantalla combinando componentes | No lee archivos ni llama al API directo |
| `components/` | Dibuja piezas reutilizables | No obtiene datos |
| `services/` | Obtiene datos (archivo o API) y los transforma | **No dibuja nada** |
| `core/` | Guarda configuración | No tiene lógica |

## Datos (`data/`)

`sales_train.csv` (~100 MB) **no se sube**. `scripts/build_dashboard_data.py`
lo resume (limpieza idéntica a la Fase 2: sin duplicados, precio > 0,
tiendas 0/1/11 consolidadas en 57/58/10):

| Archivo | Filas | Tamaño | Uso |
|---|---|---|---|
| `ventas_mes_tienda_categoria.parquet` | 65 189 | 344 KB | KPIs, serie, barras, heatmap, estacionalidad |
| `top_productos_mes_tienda.parquet` | 47 436 | 239 KB | Top 30 productos por (mes, tienda) |
| `pares_test.parquet` | 214 200 | 979 KB | Pares de `test.csv` + historial informativo |
| `catalogo_*.csv/.parquet` | — | 474 KB | Nombres (ruso), categorías traducidas |

Regenerar:

```bash
python scripts/build_dashboard_data.py --raw-dir ../Proyecto1_DEVELCD/data/raw
```

> Productos más vendidos: se calcula sobre el top 30 por (mes, tienda), así
> que con filtros muy estrechos puede omitir productos de pocas ventas.

## Dashboard

- Filtros en una fila: tienda y categoría (multiselección, "Nombre (ID)"),
  rango de meses y métrica (unidades / ingresos).
- KPIs: unidades, ingresos, ventas mensuales promedio y tienda líder. Con
  filtros, cada KPI muestra su variación contra el total.
- Gráficas (una por fila): evolución mensual, ventas por tienda,
  ventas por categoría en tres niveles (3.1 categoría principal → 3.2
  categoría 2 → 3.3 productos, con selectores para bajar de nivel),
  heatmap (tienda, categoría principal o categoría × mes) y
  estacionalidad (dos paneles: unidades e ingresos, sin doble eje).
- Tabla desplegable con los datos filtrados.

## Predicción

El pipeline necesita solo `date_block_num`, `shop_id` e `item_id`; los
lags, medias móviles y precio previo se calculan **dentro del pipeline**.
Por eso el formulario pide tienda y producto, y muestra el historial y el
precio como controles deshabilitados (solo informativos).

| Sección | Variable | Control | Se envía |
|---|---|---|---|
| Tienda y producto | 1. Tienda | selectbox "Nombre (ID)" o "Todas las tiendas" | `shop_id` |
| Tienda y producto | 2. Categoría principal | selectbox o "Todas" (filtra el nivel 3) | No (coherencia) |
| Tienda y producto | 3. Categoría 2 | selectbox o "Todas" (filtra productos) | No (coherencia) |
| Tienda y producto | 4. Producto | selectbox "Nombre (ID)" o "Todos los productos" | `item_id` |
| Mes a predecir | Mes | fijo: noviembre 2015 | `date_block_num = 34` |
| Historial de ventas | Lags 1/2/3/6/12, medias 3/6 | slider deshabilitado (rango observado) | No |
| Historial de ventas | Meses desde la primera venta | campo numérico deshabilitado | No |
| Precio | Precio medio oct-2015 | slider deshabilitado o "No disponible" | No |

- Solo se ofrecen los 214 200 pares de `test.csv` (42 tiendas × 5 100
  productos).
- Valores iniciales: la tienda y el producto de test con más unidades
  históricas (moda ponderada; `test.csv` es un producto cartesiano y la
  moda simple no distingue).
- **Predicción total (consolidada)**: en "Una combinación", si la tienda
  o el producto quedan en "Todas", el botón cambia a "Predecir total
  (N pares)". La app envía todos los pares de test de la selección a
  `/predict_multiple_rows` en lotes de 1 000 filas (barra de progreso) y
  abre un modal con la suma, la comparación con las ventas reales de
  oct-2015, el desglose por tienda, categoría principal, categoría 2 y
  los 15 productos principales, y un CSV con el detalle por par (UUID
  incluido). Todo test (214 200 pares) son 215 solicitudes: ~44 s con
  el API local. Ver ADR-11.
- **Varias combinaciones**: matriz variables × pares en el mismo orden
  de niveles (sin "Todas"), botones `+`/`−` (1 a 8 pares), modal con
  tabla y filas con error resaltadas.

## Manejo de errores

| Caso | Mensaje |
|---|---|
| API caído | "No se pudo conectar con el servicio de predicción. Verifica que esté en ejecución." |
| Timeout (connect 3 s, read 30 s) | "El servicio tardó demasiado en responder. Intenta de nuevo." |
| 422 | "El servicio rechazó los datos: <detail>." |
| Error por fila (NaN/inf) | En la columna *Error* de esa fila del modal |
| `/health` 503 o sin conexión | Banner de advertencia en Predicción |

## Tema claro y oscuro

Colores de la Universidad Galileo: azul marino `#002B5C`, terracota
`#E2725B`, celeste `#5DADE2` y dorado `#B89A59` (del logo). Barra lateral
azul marino con acento dorado y logo en la esquina superior derecha.
`.streamlit/config.toml` define
`[theme.light]` y `[theme.dark]`; el
usuario cambia en el menú ⋮ → *Settings*. Las gráficas leen
`st.context.theme.type` y aplican la paleta de `core/config.py`.

## Gotchas

- Todo lo que se envía al API pasa por `services.api.a_nativo`
  (`numpy.int64` → `int`, `NaN`/`"NA"` → `null`).
- `pyarrow` es requerido por `st.dataframe`. Si falla con
  `Symbol not found ... protobuf`:
  `pip install --force-reinstall --no-deps pyarrow`.
- Todas las lecturas de archivo usan `@st.cache_data`.
- El API responde `YYYY-MM-DD HH:MM:SS`; el modal muestra
  `dd/mm/aaaa - HH:mm:ss` (`datetime.strptime` + `strftime`).

## Pruebas y estilo

```bash
pip install -r requirements-dev.txt
python -m pytest -q        # cliente HTTP + vistas (API simulado)
python -m ruff check .     # PEP 8, 79 caracteres, docstrings Google
```

## Deploy en Streamlit Community Cloud

1. <https://share.streamlit.io> → *Create app* → repo
   `Ericklies/predict_future_sales_webapp`, rama `main`, archivo `app.py`,
   Python 3.11.
2. *Advanced settings → Secrets*:

   ```toml
   SALES_API_URL = "https://<usuario_hf>-predict-future-sales-api.hf.space"
   ```

   (Streamlit Cloud expone los secretos de primer nivel como variables de
   entorno.)
3. El API debe estar desplegado antes (ver el README del API).
