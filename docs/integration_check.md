# Verificación de integración API + web app

Pasos reproducibles para levantar ambos repos y comprobar la predicción
end-to-end.

## 1. Clonar lado a lado

```bash
mkdir fase3 && cd fase3
git clone https://github.com/Ericklies/predict_future_sales_api.git
git clone https://github.com/Ericklies/predict_future_sales_webapp.git
```

## 2. Levantar el API (terminal 1)

```bash
cd predict_future_sales_api
python -m venv .venv && source .venv/Scripts/activate
pip install -r requirements.txt
python scripts/download_model.py
uvicorn app.main:app --port 8000
```

Verificar:

```bash
curl http://127.0.0.1:8000/health
# {"status":"ok","model_loaded":true,"version":"1.0.0"}
```

## 3. Levantar la web app (terminal 2)

```bash
cd predict_future_sales_webapp
python -m venv .venv && source .venv/Scripts/activate
pip install -r requirements.txt
streamlit run app.py            # http://localhost:8501
```

Alternativa con Docker (desde `predict_future_sales_webapp`):
`docker compose up --build`.

## 4. Checklist manual

| # | Paso | Resultado esperado |
|---|---|---|
| 1 | Abrir Dashboard con el API apagado | Carga KPIs y 6 gráficas sin errores |
| 2 | Filtrar tienda 31 y rango ene-2014 – dic-2014 | KPIs con "% vs total"; gráficas se actualizan |
| 3 | Cambiar a tema oscuro (⋮ → Settings) | Fondo, texto y gráficas cambian de paleta |
| 4 | Ir a Predicción con el API apagado | Banner "No se pudo conectar…" |
| 5 | Encender el API y pulsar "Reintentar conexión" | Banner desaparece |
| 6 | Una combinación: tienda 31, producto 20949 → Predecir | Modal con ~16,50 unidades, fecha `dd/mm/aaaa - HH:mm:ss` y UUID |
| 6b | Una combinación: tienda "Todas las tiendas", categoría principal Cine → Predecir total | Barra de progreso (54 solicitudes) y modal "Predicción total" con ~11 413,9 unidades y desglose |
| 7 | Varias combinaciones: `+` hasta 3 pares → Predecir 3 pares | Modal con tabla de 3 filas, misma fecha, UUID distinto por fila |
| 8 | Revisar `predict_future_sales_api/logs/api.log` | Una línea por solicitud con uuid, IP y duración; advertencias |

## 5. Evidencia registrada (2026-12-06, local, Windows 11)

Ejecutado con `streamlit.testing` contra el API real (uvicorn en
`127.0.0.1:8000`), sin simulaciones:

- `/health` → `{"status":"ok","model_loaded":true,"version":"1.0.0"}`.
- Dashboard sin filtros: 3 648 199 unidades, 3 398,9 M RUB, 107 300
  u./mes, tienda líder Москва ТЦ "Семеновский" (31).
- Con tiendas 31 y 25: unidades −84,9 % vs total.
- Una combinación (31, 20949): **16,50 unidades**, modal con
  `06/12/2026 - 14:43:52` y UUID.
- Tres pares (31/25/31 × 20949): 16,5011 / 16,5355 / 16,5011, mismo
  timestamp, UUID por fila, sin errores; el log del API registró
  `lote de 3 filas: 3 válidas, 0 con error`.
- Pruebas automáticas: API 22/22, web app 10/10.

### Con Docker (2026-12-06, Docker 29.9, `docker compose up --build`)

- Imágenes: `predict_future_sales_api:1.0.0` (806 MB) y
  `predict_future_sales_webapp:1.0.0` (943 MB).
- El API pasa su healthcheck (`healthy`) y la web app arranca después.
- `curl` al contenedor: `/health` 200, `/predict_one_row` 200 (0,3998
  para 5/5037), lote mixto 200 con
  `"error": "shop_id: debe ser un número entero"` en la fila inválida.
- La web app en contenedor llama al API por la red interna
  (`SALES_API_URL=http://api:8000`); el log del API registra las
  solicitudes desde `172.18.0.3`.
- `TZ=America/Guatemala` en compose: el timestamp coincide con la hora
  local.

### Predicción total (2026-12-06, contenedores Docker)

- Todas las tiendas × Cine: 53 046 pares, 54 solicitudes, total
  **11 413,9 unidades** (oct-2015 real: 12 134; −5,9 %).
- Todo test (214 200 pares, 215 solicitudes) con el cliente
  `services.api.predecir_en_lotes`: 43,5 s, 0 errores, total
  58 506,71; la suma de `outputs/submission.csv` (fase 2) es 58 506,73.
- Pruebas automáticas: web app 12/12 (incluye lotes 1000/1000/500 y la
  predicción total de un producto en las 42 tiendas).

Capturas en [screenshots/](screenshots/), tomadas sobre los contenedores
con `scripts/capturas.py` (Playwright).
