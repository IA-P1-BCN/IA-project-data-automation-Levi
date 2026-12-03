---
titulo: "Dashboard Interactivo en Streamlit + Plotly"
tipo: ui-architecture
area: arquitectura
estado: activo
fecha_creacion: "2026-12-02"
fecha_actualizacion: "2026-12-02"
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

## Panel KPI y los 4 ejes + pestañas Plotly

Encabezado con 5 tarjetas `st.metric` (`render_kpi_row`, ver fórmulas en [[KPIs-y-Formulas]]) y 5 pestañas (`st.tabs`):

1. **`👥 Clientes` (`render_clients_tab`):**
   - 3 métricas de segmento: `Clientes únicos`, `Tasa de recurrencia`, `Gasto medio acumulado`.
   - Donut (`px.pie(..., hole=0.45)`) de `Compra única (1 pedido)` vs `Recurrente (>1 pedido)`.
   - Histograma (`px.histogram`, `nbins=35`) de `gasto_total` recortado al percentil 99 (`quantile(0.99)`) para evitar distorsión por outliers extremos.
2. **`🗺️ Geografía` (`render_geography_tab`):**
   - Barra horizontal Top 15 estados UF por facturación coloreada por `% Retraso`.
   - **Extra P2:** Mapa interactivo de Brasil (`px.scatter_geo`) 100% offline utilizando el diccionario embebido `BRAZIL_UF_COORDS` con las coordenadas de los 27 estados (sin depender de archivos GeoJSON externos).
   - Barra horizontal Top 15 ciudades (`ciudad_uf`) por facturación.
3. **`⏱️ Tiempo y Logística` (`render_time_tab`):**
   - Gráfico combinado con doble eje Y (`make_subplots` con `secondary_y=True`): barras de `Facturación (R$)` + línea de `Total pedidos` por `mes_compra`.
   - Segundo gráfico combinado de doble eje Y sobre pedidos entregados con fechas completas: `% Entregas con retraso` vs `Días entrega media`.
4. **`🏪 Vendedores y Categorías` (`render_sellers_categories_tab`):**
   - Top 15 categorías por `ingresos_productos` coloreadas por `review_score_medio`.
   - Top 15 vendedores (`seller_id[:8] + (UF)`) por `ingresos_productos` coloreados por `pct_entregas_retraso`.
   - Dispersión (`px.scatter`) de vendedores activos (`num_pedidos >= 5`): `num_pedidos` vs `pct_entregas_retraso`, tamaño por `ingresos_productos` y color por `review_score_medio`.
5. **`📥 Tabla Resumen` (`render_summary_table_tab` — Extra P2):**
   - Selector `summary_view_selector` con 4 vistas: `Resumen por Estado (UF)`, `Resumen por Categoría`, `Top Vendedores` (top 500) y `Detalle de Pedidos (muestra hasta 5.000 filas)`.
   - Tabla interactiva `st.dataframe(..., hide_index=True)` y descarga directa en CSV UTF-8 mediante `st.download_button`.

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
