# Guion del video — Predict Future Sales (proyectos 1 a 3)

- **Presenta:** Erick Estuardo Lima Espinoza · carnet 9614709
  (proyecto individual: aparece y habla en todos los bloques).
- **Duración objetivo:** 10 min (rango permitido 5–12 min).
- **Formato sugerido:** cámara en una esquina + pantalla compartida.

## Bloque 0 — Apertura (0:00–0:40)

- Saludo, nombre y carnet.
- Problema: estimar las unidades que venderá cada producto en cada tienda
  de 1C Company en noviembre 2015 (Kaggle *Predict Future Sales*).
- Recorrido: EDA → pipeline y modelo → API + web app.

## Bloque 1 — Fase 1: EDA y hallazgos (0:40–3:00)

- Datos: ~2,9 M transacciones diarias, 60 tiendas, 22 170 productos,
  84 categorías, enero 2013 – octubre 2015.
- Hallazgos a mostrar:
  - Tendencia anual a la baja y picos en diciembre (estacionalidad).
  - Concentración: pocas tiendas (Moscú, tienda 31) y categorías
    (juegos, cine, regalos) acumulan la mayor parte de las ventas.
  - Calidad de datos: duplicados, precio negativo, outliers de precio y
    cantidad; tiendas duplicadas 0/57, 1/58 y 11/10 que se consolidaron.
  - `test.csv` es el producto cartesiano de 42 tiendas × 5 100 productos;
    ~32 % de las filas son productos nunca vistos (*cold start*).

## Bloque 2 — Fase 2: pipeline y modelo ganador (3:00–5:30)

- Grid mensual tienda × producto desde el lanzamiento, ceros en meses
  sin venta, objetivo recortado a [0, 20].
- Split temporal: train meses 0–26, validación 27–33, test 34. Métrica
  RMSE.
- Pipeline scikit-learn: `Mapper` (ciudad, categoría) →
  `LagFeatureBuilder` (lags 1/2/3/6/12, medias 3/6, totales del mes
  previo, precio previo, antigüedad) → `ColumnTransformer`.
- Cinco familias comparadas (Ridge, RandomForest, ExtraTrees,
  HistGradientBoosting, LightGBM). Ganador: **LightGBM, RMSE de
  validación 0,5644**.
- Serialización en `full_pipeline.pkl` con el histórico embebido.

## Bloque 3 — Fase 3: demo en vivo (5:30–9:30)

1. **Arquitectura** (20 s): diagrama notebooks → `.pkl` → API FastAPI
   (:8000) → web app Streamlit (:8501). La web app no carga el modelo.
2. **API** (60 s): `uvicorn` corriendo, abrir `/docs`, ejecutar
   `/predict_one_row` y `/health`; mostrar una línea de `logs/api.log`.
3. **Dashboard** (90 s): KPIs, filtro tienda 31 + 2014, variación vs
   total; recorrer serie mensual, barras, heatmap y estacionalidad;
   cambiar a tema oscuro.
4. **Predicción de 1 par** (40 s): tienda 31 + producto 20949, abrir
   "Historial de ventas (calculado)", Predecir, leer el modal (unidades,
   fecha, UUID).
   Luego elegir "Todas las tiendas" y la categoría principal Cine,
   "Predecir total" y recorrer el desglose del modal (30 s extra).
5. **Predicción de n pares** (40 s): `+` hasta 3 pares, cambiar tiendas,
   "Predecir 3 pares", mostrar la tabla.
6. **Manejo de errores** (20 s): detener el API → banner y mensaje en
   español.

## Bloque 4 — Cierre (9:30–10:00)

- Limitaciones: *cold start*, histórico hasta octubre 2015.
- Próximos pasos: reentrenar con más meses, deploy en HF Spaces +
  Streamlit Cloud.

## Capturas y clips a grabar

| # | Clip | Bloque |
|---|---|---|
| 1 | Notebook 01: serie mensual y ventas por tienda | 1 |
| 2 | Notebook 01: outliers y tiendas duplicadas | 1 |
| 3 | Notebook 04/05: tabla comparativa de RMSE | 2 |
| 4 | Diagrama del pipeline (`pipeline` en HTML del notebook) | 2 |
| 5 | Terminal con `uvicorn` + `/docs` | 3 |
| 6 | `logs/api.log` con advertencias | 3 |
| 7 | Dashboard con filtros activos (claro y oscuro) | 3 |
| 8 | Modal de 1 par | 3 |
| 9 | Modal-tabla de n pares | 3 |
| 9b | Modal "Predicción total" (todas las tiendas × Cine) | 3 |
| 10 | Banner de API caído | 3 |

## Checklist antes de grabar

- [ ] API y web app levantados (`docs/integration_check.md`).
- [ ] Navegador al 100 % de zoom, notificaciones silenciadas.
- [ ] Cámara y micrófono probados.
- [ ] El presentador aparece en cámara y habla en los bloques 0–4.
- [ ] Duración final entre 5 y 12 minutos.
- [ ] Se muestran predicción de 1 par y de n pares en vivo.
