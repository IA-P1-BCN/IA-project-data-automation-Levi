---
titulo: "ADR-003: Caché por Huella de CSV y Filtros por Grano en Streamlit"
id: ADR-003
tipo: adr
estado: aceptada
fecha: "2026-12-02"
entrega_limite: "2026-12-08T23:59"
tags:
  - adr
  - streamlit
  - cache
  - filtros
---

# ADR-003: Caché por Huella de CSV y Filtros por Grano en Streamlit

> [!INFO] Estado: Aceptada (`2026-12-02`)
> **Ámbito:** `dashboard/app.py`, `dashboard/README.md`

## Contexto

Streamlit re-ejecuta el script `dashboard/app.py` en cada interacción del usuario. Cargar 4 CSVs en cada clic penalizaría la latencia, pero usar `@st.cache_data` sin clave de invalidación dejaría datos obsoletos cuando `python main.py` actualiza `output/*.csv` en segundo plano. Además, los 4 CSVs tienen granos distintos (`order_id`, `customer_unique_id`, `product_id`, `seller_id`), por lo que forzar los 4 filtros laterales sobre los 4 datasets sin criterio produciría cruces erróneos o incompatibles.

## Alternativas consideradas

1. **Caché con TTL fijo (`ttl=60`):** introduce retardos de hasta 1 minuto tras correr el ETL o recargas innecesarias cuando nada cambió.
2. **Unificar todo en un único CSV gigante a nivel ítem:** reintroduce la trampa del grano al calcular KPIs de pedido y pagos en Pandas.
3. **Dependencia externa de GeoJSON para el mapa de Brasil:** añadiría llamadas de red o archivos pesados que pueden fallar en entornos offline o CI.

## Decisión

1. **Caché invalidada por huella temporal (`csv_fingerprint`):** `load_csv_datasets(output_dir_str, fingerprint)` recibe la tupla de `st_mtime_ns` de los 4 CSV. Si `python main.py` sobrescribe cualquier CSV, el `fingerprint` cambia y `@st.cache_data` recarga automáticamente. Al usar el botón `btn_rerun_etl`, además se invoca `st.cache_data.clear()` y `st.rerun()`.
2. **Aplicación explícita de filtros según grano:**
   - `apply_order_filters`: `anio_compra`, `customer_state`, `order_status` sobre `entregas_retrasos.csv`.
   - `apply_client_filters`: `anio_primera_compra`, `customer_state` sobre `clientes_actividad.csv`.
   - `apply_product_filters`: `categoria_en` sobre `catalogo_productos.csv`.
   - `apply_seller_filters`: `seller_state` sobre `vendedores.csv` (alimentando `filter_states` con la unión de `customer_state` y `seller_state`).
3. **KPIs consistentes:** `compute_order_kpis` excluye `NON_BILLABLE_STATUSES = ("canceled", "unavailable")` de facturación y ticket medio, y usa `_delivered_mask` como denominador único para `% de retraso`.
4. **Mapa offline (`BRAZIL_UF_COORDS`):** mapa `px.scatter_geo` con coordenadas embebidas de los 27 estados brasileños, sin GeoJSON externo.

## Consecuencias

- **Positivas:** recarga inmediata tras ETL, transparencia total en subtítulos de cada pestaña sobre qué filtros aplican a cada grano, 0 dependencias externas para mapas y verificación automatizada mediante `TestStreamlitDashboard` (`AppTest`).
- **Negativas / Trade-offs:** filtrar por categoría en la barra lateral afecta al catálogo de productos (`catalogo_productos.csv`) pero no recorta pedidos ni clientes, ya que un pedido puede contener múltiples categorías.

## Referencias

- [[Dashboard-Streamlit]] · [[KPIs-y-Formulas]] · [[Grano-y-Trampa-del-Grano]]
- Tareas: [[T-12]], [[T-13]], [[T-14]], [[T-15]], [[T-20]], [[T-21]], [[T-22]] · Índice: [[MOC-Decisiones]]
