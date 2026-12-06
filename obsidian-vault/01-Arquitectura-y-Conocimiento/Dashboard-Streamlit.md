---
titulo: "Dashboard Interactivo en Streamlit + Plotly"
tipo: ui-architecture
area: arquitectura
estado: activo
fecha_creacion: "2026-12-02"
fecha_actualizacion: "2026-12-05"
entrega_limite: "2026-12-08T23:59"
tags:
  - streamlit
  - plotly
  - dashboard
  - cache
  - ux
---

# Dashboard Interactivo en Streamlit + Plotly

> [!INFO] Arranque y ubicación
> La interfaz analítica vive en `dashboard/app.py` (documentada en `dashboard/README.md`) y se inicia desde la raíz del repositorio con `streamlit run dashboard/app.py` tras haber generado los 4 CSV con `python main.py`.

## Carga de datos, caché e invalidación automática

- **`resolve_output_dir()`:** carga `.env` si existe y resuelve `OUTPUT_DIR` (por defecto `output/`). Si falta cualquiera de los 4 CSV, muestra `st.warning` y detiene la ejecución limpia con `st.stop()`.
- **`csv_fingerprint(output_dir)`:** obtiene la tupla de `st_mtime_ns` (nanosegundos de modificación) de los 4 CSV definidos en `DATASET_SPECS`.
- **`@st.cache_data` en `load_csv_datasets(output_dir_str, fingerprint)`:** cachea la lectura de los 4 CSV con `parse_dates` para sus columnas temporales. Si `python main.py` regenera los archivos en disco mientras el dashboard está abierto, `fingerprint` cambia y Streamlit recarga automáticamente sin reiniciar el servidor (verificado por `test_dashboard_reloads_csvs_rewritten_by_etl_without_manual_cache_clear`).

## Los 4 filtros globales y su aplicación por grano

En `render_sidebar_controls()` se renderizan 4 `st.multiselect` (vacío = todos los valores):

1. **`Año de compra` (`filter_years`):** valores únicos de `df_orders["anio_compra"]`.
2. **`Estado (UF)` (`filter_states`):** unión ordenada `set(df_orders["customer_state"]) | set(df_sellers["seller_state"])` para que también puedan seleccionarse estados que solo tienen vendedores.
3. **`Estado del pedido` (`filter_statuses`):** valores únicos de `df_orders["order_status"]`.
4. **`Categoría de producto` (`filter_categories`):** valores únicos de `df_products["categoria_en"]`.

| Función de filtrado | Dataset destino (grano) | Filtros aplicados | Motivo de diseño |
| :--- | :--- | :--- | :--- |
| `apply_order_filters` | `entregas_retrasos.csv` (`order_id`) | `anio_compra`, `customer_state`, `order_status` | Grano pedido directo |
| `apply_client_filters` | `clientes_actividad.csv` (`customer_unique_id`) | `anio_primera_compra`, `customer_state` | Evita cruzar con categorías o estados de pedido |
| `apply_product_filters` | `catalogo_productos.csv` (`product_id`) | `categoria_en` | Producto no tiene año único ni UF propia |
| `apply_seller_filters` | `vendedores.csv` (`seller_id`) | `seller_state` | Filtra por el estado del vendedor, no del cliente |

## Tema Dark Mode, jerarquía CSS y plantilla Plotly

- **Tema nativo (`.streamlit/config.toml`):** configura la paleta Dark Mode (`backgroundColor = "#0B0F19"`, `secondaryBackgroundColor = "#111827"`, `primaryColor = "#3B82F6"`, `textColor = "#F1F5F9"`, `borderColor = "#1F2937"`), fuente `Inter`, bordes redondeados (`10px`), padding compacto (`paddingTop = "0.5rem"`, `paddingBottom = "0.5rem"`) y colores dedicados para barra lateral (`[theme.sidebar]`) y tablas.
- **CSS personalizado y responsive (`inject_executive_styles` vía `st.html`):** encapsula tarjetas KPI (`.st-key-kpi_row_primary`, `.st-key-kpi_row_clients`), aplica `font-variant-numeric: tabular-nums`, media queries para portátil/tablet/móvil (`1280px` / `768px`), pestañas `st.tabs` compactas con `flex-wrap` y barra lateral ajustada (`max-width: 268px`).
- **Notas metodológicas en barra lateral (`render_methodology_expander`):** ubicadas al final de `render_sidebar_controls()` dentro de un `st.expander` discreto para despejar el viewport principal y evitar scroll vertical.
- **Plantilla común Plotly (`apply_executive_plotly_layout`):** aplica `template="plotly_dark"`, `autosize=True`, fondos transparentes (`rgba(0,0,0,0)`), cuadrícula sutil `#1F2937`, `automargin=True`, `hoverlabel` oscuro, `theme=None` y `PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}` en todos los `st.plotly_chart(..., alt=...)`.

## Panel KPI y los 4 ejes + pestañas Plotly (layout `st.grid` sin scroll)

Encabezado ejecutivo compacto con 5 tarjetas `st.metric(..., border=True, height="stretch")` dentro de `st.grid(5, min_column_width=165)` (`render_kpi_row`, ver fórmulas en [[KPIs-y-Formulas]]) y 5 pestañas (`st.tabs` con iconos Material Symbols), dimensionadas para caber en pantalla sin scroll vertical:

1. **`Clientes` (`render_clients_tab`):**
   - 3 métricas de segmento en `st.grid(3, min_column_width=170)`: `Clientes únicos`, `Tasa de recurrencia`, `Gasto medio acumulado`.
   - 2 gráficos lado a lado en `st.grid(2, min_column_width=360)` (`height=355`): donut (`px.pie(..., hole=0.64)`) con total y `%` de recurrencia en el centro e histograma (`nbins=35`, P99) con líneas verticales punteadas (`add_vline`) para **Media** y **Mediana**.
2. **`Geografía` (`render_geography_tab`):**
   - Los 3 gráficos dispuestos en una cuadrícula responsive `st.grid(3, min_column_width=305)` (`height=410`): Top 15 estados UF con etiquetas directas (`format_brl_compact`), mapa interactivo de Brasil (`px.scatter_geo`) 100% offline sobre fondo oscuro (`geo.bgcolor="rgba(0,0,0,0)"`, `landcolor="#1E293B"`, `lakecolor="#0B0F19"`, `subunitcolor="#334155"`) con tooltip BRL, y Top 15 ciudades (`ciudad_uf`) en Title Case (`format_city_title`).
3. **`Tiempo y Logística` (`render_time_tab`):**
   - 2 gráficos combinados lado a lado en `st.grid(2, min_column_width=400)` (`height=410`) con `make_subplots(secondary_y=True)`, líneas suavizadas (`shape="spline"`) y leyenda horizontal arriba a la izquierda: facturación vs volumen de pedidos y `% Entregas con retraso` vs `Días entrega media`.
4. **`Vendedores y Categorías` (`render_sellers_categories_tab`):**
   - Cuadrícula responsive `st.grid(3, min_column_width=305)` (o `2` si no hay scatter activo, `height=410`): Top 15 categorías con `ticktext` limpio sin `_` (`format_category_label`), Top 15 vendedores con tooltip completo (ID, ciudad, UF, facturación, pedidos, unidades y `%` retraso) y dispersión (`px.scatter`, `size_max=30`, opacidad `0.72`) con línea promedio de retraso (`add_hline`).
5. **`Tabla Resumen` (`render_summary_table_tab` — Extra P2):**
   - Selector `summary_view_selector` con 4 vistas: `Resumen por Estado (UF)`, `Resumen por Categoría`, `Top Vendedores` (top 500) y `Detalle de Pedidos (muestra hasta 5.000 filas)`.
   - Tabla interactiva `st.dataframe(..., height=360, column_config=_build_summary_column_config(...), hide_index=True)` con scroll interno, encabezados en español y números con convención española (`R$ 5.878.935,99`, `41.746`, `4,17 / 5`), más descarga directa en CSV UTF-8 (`st.download_button`). `st.column_config` solo admite printf anglosajón (`%,d` → `1,234`) o el locale del navegador, así que `localize_summary_table()` traduce cada `format` printf a un formateador de un `pandas.Styler` y retira el `format` de la columna (que tendría prioridad); los valores siguen siendo numéricos y la ordenación es correcta. Reseña y `% Retraso` pasan de `ProgressColumn` a `NumberColumn`: la barra de progreso siempre aplica su propio printf e ignora el `Styler`.

### Legibilidad en portátil (`1366×768`)

- Valores KPI con `font-size: clamp(0.92rem, 9.6cqi, 1.42rem)` y `container-type: inline-size` en la tarjeta: escalan con el ancho real de la tarjeta (no con el viewport) y `R$ 15.739.137,01` cabe sin `…`. Las etiquetas largas pasan a dos líneas.
- Títulos Plotly anclados arriba (`yref="container"`) y, con leyenda horizontal, margen superior de `68 px`: título y leyenda ya no se solapan. Títulos acortados para que quepan en columnas de `~285 px`.
- Barras de color de vendedores/categorías en horizontal bajo el eje (`horizontal_colorbar()`, longitud fija en píxeles): en vertical tapaban las etiquetas de valor de las barras.
- Tiempo y Logística oculta los meses con menos del `5 %` del volumen mensual mediano (`2016-09`, `2016-12`, `2018-09`, `2018-10` sin filtros): con un puñado de pedidos el `% de retraso` saltaba a `100 %`. Una nota bajo los gráficos lista los meses ocultos; los KPI y la tabla resumen los siguen incluyendo.

## Automatización desde la interfaz (Extra P2)

El botón `🔄 Re-ejecutar ETL` (`btn_rerun_etl`) en la barra lateral ejecuta `get_config()`, `get_engine()`, `test_connection()` y `run_etl()`. Si termina sin errores:
- Invoca `st.cache_data.clear()`.
- Guarda el mensaje de duración en `st.session_state["etl_success_message"]`.
- Ejecuta `st.rerun()` para recargar métricas y gráficos mostrando confirmación en el sidebar.

## Notas relacionadas

- Fórmulas exactas de KPIs: [[KPIs-y-Formulas]]
- Decisión de caché y filtrado por grano: [[ADR-003-Streamlit-Cache-y-Filtros-por-Grano]]
- Pruebas automatizadas con `AppTest`: [[CI-CD-y-Calidad]]
- Tareas vinculadas: [[T-12]], [[T-13]], [[T-14]], [[T-15]], [[T-20]], [[T-21]], [[T-22]]
- Volver al índice: [[MOC-Arquitectura]]
