# Decisiones de diseño (ADR) — Web app

## ADR-01. La web app no carga el modelo

Solo consume el API (`services/api.py`). No hay `joblib` ni `scikit-learn`
en `requirements.txt`.

## ADR-02. Lags calculados por el pipeline, no por la app

- **Contexto.** El PDF sugiere que la app calcule los lags desde el
  histórico. El pipeline de la Fase 2 ya lo hace internamente con su
  histórico embebido y solo recibe `date_block_num`, `shop_id`, `item_id`.
- **Decisión.** El formulario no pide lags. Se muestran como controles
  deshabilitados con los valores precalculados en `data/pares_test.parquet`
  para que el usuario entienda la predicción.
- **Verificación.** Los valores de `pares_test.parquet` coinciden con las
  variables internas del pipeline para las 214 200 filas (lags exactos;
  medias y precio con diferencias de redondeo ≤ 0,003).

## ADR-03. Solo pares de `test.csv` y mes 34

- **Decisión (usuario).** Selectores restringidos a las 42 tiendas y 5 100
  productos de `test.csv`; mes fijo noviembre 2015 (el API acepta 0–34).
- **Coherencia.** Como `test.csv` es un producto cartesiano, toda tienda ×
  producto ofrecido es válido. La categoría filtra los productos, así que
  no se puede elegir un producto de otra categoría. Antes de enviar se
  valida: par en test, categoría coherente, historial ≥ 0, precio > 0.

## ADR-04. Sin opción "No disponible" en los campos enviados

Las 3 columnas enviadas no admiten `null` en el API (ADR-02 del API). La
opción "No disponible" (código `"NA"`) solo aparece en el precio
informativo cuando el producto no se vendió en octubre 2015.
`a_nativo("NA")` → `None` queda implementado por si se agregan campos
opcionales.

## ADR-05. Combinación típica

`test.csv` tiene la misma frecuencia para todas las tiendas y productos,
así que la moda simple no distingue. Se usa la moda ponderada por ventas
históricas: tienda 31 y producto 20949 (bolsa de marca, categoría 71).

## ADR-06. Datos ligeros del Dashboard (2 MB)

Agregado por (mes, tienda, categoría) + top 30 productos por (mes,
tienda) + catálogos + pares de test. Ver README. Los ingresos se
calculan como `item_cnt_day × item_price` (las devoluciones restan).

## ADR-07. Tema y paleta

- `.streamlit/config.toml` con `[theme.light]` y `[theme.dark]`
  (Streamlit 1.68). Las gráficas usan `st.plotly_chart(theme=None)` y una
  plantilla propia que lee `st.context.theme.type`.
- **Paleta institucional de la Universidad Galileo** (proporcionada por
  el usuario): azul marino `#002B5C` (mar), terracota `#E2725B` (tierra)
  y celeste `#5DADE2` (firmamento).
  - Tema claro: marcas y botón primario en azul marino; acento
    terracota (segundo panel de estacionalidad, filas con error).
  - Tema oscuro (fondo `#0E1726`): marcas en celeste, porque el azul
    marino no contrasta sobre fondo oscuro; acento terracota.
  - Heatmap: escala secuencial de un solo tono, de celeste claro a azul
    marino (en oscuro, invertida).
  - Validación (contraste WCAG y OKLab con simulación de daltonismo
    Machado): marcas vs superficie 14,0 / 3,1 (claro) y 7,3 / 5,8
    (oscuro), ≥ 3:1; separación entre series ΔE 44,5 / 25,1 normal y
    33,5 / 19,1 con daltonismo (mínimo 15 y 8).
  - El celeste sobre blanco tiene 2,5:1, por eso en el tema claro solo
    aparece dentro de la escala del heatmap.
  - Dorado `#B89A59` tomado del fondo del logo: barra lateral azul
    marino (`[theme.light.sidebar]`/`[theme.dark.sidebar]`) con botón
    activo dorado, línea dorada bajo los títulos, barra dorada en los
    subtítulos y borde dorado en los KPIs.
  - Logo de la universidad (`assets/logo_galileo.png`) en la esquina
    superior derecha del cuerpo de cada vista
    (`components/encabezado.py`).
  - Lo que `config.toml` no cubre se ajusta con CSS mínimo en
    `aplicar_estilo_marca()`: texto oscuro sobre los botones y etiquetas
    de fondo claro (dorado en la barra lateral, celeste en tema oscuro)
    para mantener el contraste.
- Reglas de visualización: un eje Y por gráfica (estacionalidad en dos
  paneles), escala secuencial de un solo tono en el heatmap, tooltips en
  todas las marcas.

## ADR-08. Jerarquía de categorías en la gráfica 3

- **Contexto (pedido del usuario).** Las 84 categorías son demasiadas
  para una sola gráfica; el nombre traducido ya sigue el patrón
  "Principal - Categoría 2" (`Juegos PC - Ediciones estándar`).
- **Decisión.** `scripts/build_dashboard_data.py` separa cada categoría
  en `familia` (categoría principal, 18 valores) y `subcategoria`
  (categoría 2). Las que no siguen el patrón se asignan a mano
  (`JERARQUIA_ESPECIAL`: Entradas, Envío, Tarjetas de pago, Servicios,
  Medios vírgenes, Baterías).
- La gráfica 3 se divide en 3.1 categoría principal, 3.2 categoría 2 y
  3.3 productos, con dos selectores para bajar de nivel. La opción
  elegida se resalta y las demás barras se atenúan. Con "Todas", la
  categoría 2 se etiqueta como `DVD (Cine)` porque hay nombres repetidos.
- El heatmap también puede agrupar por categoría principal.

## ADR-09. Manejo de errores y timeouts

connect = 3 s, read = 30 s (el API en HF Spaces puede tardar al
despertar). `/health` se consulta con caché de 15 s y un botón
"Reintentar conexión". Mensajes en español por tipo de error (README).

## ADR-10. Fecha y hora

Se muestra la hora del servidor del API convertida a
`dd/mm/aaaa - HH:mm:ss`. En HF Spaces esa hora es UTC.

## ADR-11. Orden de niveles y predicción total en "Una combinación"

- **Contexto (pedido del usuario).** Ordenar los campos según los
  niveles de negocio (1. tienda, 2. categoría principal, 3. categoría 2,
  4. producto) y poder predecir el total de una tienda, una categoría o
  todo el catálogo.
- **Orden.** Los formularios de una y de varias combinaciones usan ese
  orden. Cada nivel filtra al siguiente (la categoría 2 depende de la
  principal; los productos, de ambas), así no se puede elegir un
  producto fuera de sus categorías.
- **"Todas" solo en una combinación.** Cada nivel ofrece "Todas"; si la
  tienda o el producto quedan en "Todas", la predicción es consolidada.
  La matriz de n pares no lo ofrece: cada columna es un par concreto.
- **Cómo se calcula.** La web app no suma nada que el modelo no haya
  predicho: arma la lista de pares de `test.csv` que cumplen la
  selección y los envía a `/predict_multiple_rows` en lotes de 1 000
  (límite del API). El total es la suma de las predicciones válidas
  (ya recortadas a [0, 20] por el API); las filas con error se cuentan
  y quedan en el CSV, no se suman. Si una solicitud completa falla, el
  proceso se detiene y no se muestra un total parcial.
- **Alternativa descartada.** Un endpoint `/predict_total` en el API
  sería más rápido (una sola llamada), pero cambia el contrato del API
  ya publicado (v1.0.0). Se deja como mejora futura.
- **Verificación (2026-12-06).** Todo test: 214 200 pares, 215
  solicitudes, 43,5 s contra el API en Docker, 0 errores, total
  58 506,71 unidades; `outputs/submission.csv` de la fase 2 suma
  58 506,73 (diferencia por redondeo del JSON).
