---
titulo: "KPIs y Fórmulas Exactas"
tipo: metrics
area: arquitectura
estado: activo
fecha_creacion: "2026-12-02"
fecha_actualizacion: "2026-12-05"
entrega_limite: "2026-12-08T23:59"
tags:
  - kpis
  - metricas
  - formulas
  - dashboard
---

# KPIs y Fórmulas Exactas

> [!INFO] Consistencia única entre SQL, ETL y Dashboard
> Los 5 KPIs principales del panel superior (`render_kpi_row` en `dashboard/app.py`) se calculan dinámicamente en `compute_order_kpis(df_orders)` sobre el dataset de grano pedido (`entregas_retrasos.csv`) tras aplicar los filtros activos de la barra lateral.

## Los 5 KPIs principales (`compute_order_kpis`)

En `dashboard/app.py`, se definen dos máscaras canónicas:
- **`NON_BILLABLE_STATUSES`:** `("canceled", "unavailable")`
- **`_billable_mask(df_orders)`:** `~df_orders["order_status"].isin(NON_BILLABLE_STATUSES)`
- **`_delivered_mask(df_orders)`:** `(order_status == "delivered") & order_delivered_customer_date.notna() & order_estimated_delivery_date.notna()`

| # | KPI (`st.metric`) | Dataset fuente | Fórmula exacta implementada en código/SQL | Formato visual |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Facturación total (`R$`)** | `entregas_retrasos.csv` | `SUM(total_pagado)` filtrando `_billable_mask` (`order_status NOT IN ('canceled', 'unavailable')`) | `R$ X.XXX.XXX,XX` (`format_brl`) |
| **2** | **Total de pedidos** | `entregas_retrasos.csv` | `len(df_orders)` (incluye todos los estados presentes tras el filtro activo; sin filtros = `99.441`) | Entero con `.` (`format_int`) |
| **3** | **Ticket medio / AOV (`R$`)** | `entregas_retrasos.csv` | `facturacion_total / pedidos_facturables` (`0.0` si `pedidos_facturables == 0`) | `R$ XXX,XX` (`format_brl`) |
| **4** | **% Entregas con retraso** | `entregas_retrasos.csv` | `(COUNT(es_retraso == 1 en _delivered_mask) / COUNT(_delivered_mask)) * 100` (`0.0` si denominador es `0`) | `XX,XX %` |
| **5** | **Reseña media** | `entregas_retrasos.csv` | `_weighted_mean(review_score_medio, num_reviews)` ponderada por `num_reviews` (ignora nulos/`num_reviews <= 0`; respaldo a media simple si falta `num_reviews` o peso total `<= 0`; `0.0` si vacío) | `X,XX / 5,0` |

> [!NOTE] Diferencia entre reconciliación ETL y Facturación KPI
> En el ETL (`src/olist_ETL.py`), `entregas_retrasos.csv` contiene **todos** los pedidos (incluidos `canceled` y `unavailable`) para que `SUM(total_pagado)` cuadre al céntimo con `SELECT SUM(payment_value) FROM order_payments`. En el Dashboard (`dashboard/app.py`), `with_billable_revenue()` y `compute_order_kpis()` excluyen `canceled` y `unavailable` de la facturación y del ticket medio para reflejar ingresos comerciales reales, comportamiento verificado en `test_revenue_kpis_exclude_canceled_orders`.

## Definición exacta del retraso (fecha de calendario)

En `queries/entregas_retrasos.sql` y `queries/vendedores.sql`:
- Las fechas estimadas de Olist vienen registradas a las `00:00:00` (medianoche de inicio de día).
- Comparar `DATETIME` completos marcaría erróneamente como tardío un pedido entregado el mismo día estimado a las `14:00:00`.
- Por ello, `es_retraso = 1` se calcula **únicamente** cuando:
  1. `o.order_status = 'delivered'`
  2. `o.order_delivered_customer_date IS NOT NULL`
  3. `o.order_estimated_delivery_date IS NOT NULL`
  4. `DATE(o.order_delivered_customer_date) > DATE(o.order_estimated_delivery_date)`
- En el cálculo por estado UF (`render_geography_tab`) y por mes (`render_time_tab`), el porcentaje de retraso mantiene exactamente el **mismo denominador** (`_delivered_mask`), evitando diluir la tasa con pedidos cancelados o en tránsito (`test_state_delay_pct_uses_delivered_orders_as_denominator`).

## Métrica de recurrencia en el eje Clientes

Calculada en `render_clients_tab(df_clients)` sobre `clientes_actividad.csv`:
- **`es_cliente_recurrente` (en `queries/clientes_actividad.sql`):** vale `1` si `SUM(es_pedido_valido) > 1`, donde `es_pedido_valido = 0` cuando `order_status IN ('canceled', 'unavailable')` y `1` en el resto.
- **Tasa de recurrencia (%):** `(COUNT(es_cliente_recurrente == 1) / COUNT(customer_unique_id)) * 100`.
- **Gasto medio acumulado:** `MEAN(gasto_total)` por `customer_unique_id`.

## Métricas de producto y vendedor (sin `order_payments`)

- **Catálogo de productos (`catalogo_productos.sql`):**
  - `ingresos_productos = SUM(price)`
  - `ingresos_flete = SUM(freight_value)`
  - `ingresos_brutos = ingresos_productos + ingresos_flete`
  - `precio_medio = ROUND(AVG(price), 2)`
- **Vendedores (`vendedores.sql`):**
  - `ingresos_totales = SUM(price + freight_value)`
  - `precio_medio_item = ROUND(AVG(price), 2)`
  - `pct_entregas_retraso`: `100.0 * retrasados_entregados / NULLIF(entregados_con_fechas, 0)` sobre pedidos únicos `(seller_id, order_id)`.

## Ponderación de `review_score_medio` y tooltip BRL en el mapa (`dashboard/app.py`)

- **Helpers puros de ponderación:** `_weighted_mean(values, weights)` filtra filas con `values.notna()`, `weights.notna()` y `weights > 0` (con respaldo a media simple sobre no nulos si el peso total es `<= 0`, o `0.0` si no hay reseñas válidas), y `_group_weighted_mean(df, group_col, value_col, weight_col)` aplica dicha ponderación por grupo:
  - **KPI global (`compute_order_kpis`):** pondera `review_score_medio` por `num_reviews` (`4.086420` → `4.09 / 5,0` sobre `SUM(num_reviews) = 99.224` y `98.673` pedidos con reseña válida en los CSV reales, frente a `4.086793` de media simple).
  - **Resumen por Estado UF (`render_summary_table_tab`):** calcula `resena_media` por `customer_state` ponderando `review_score_medio` por `num_reviews`.
  - **Categorías (`render_sellers_categories_tab` y `render_summary_table_tab`):** calculan `review_score_medio` / `resena_media` por `categoria_en` ponderando `review_score_medio` por `num_pedidos` (de `catalogo_productos.csv`).
- **Tooltip BRL en el mapa de Brasil (`render_geography_tab`, `px.scatter_geo`):**
  - Se preformatean en `map_df` las columnas `facturacion_brl` (`format_brl`), `pedidos_fmt` (`format_int`) y `pct_retraso_fmt` (`f"{v:.2f} %".replace(".", ",")`), manteniendo `size="facturacion"` y `color="facturacion"` numéricos y `hover_name="estado_nombre"`.
  - Se pasan en `custom_data=["customer_state", "pedidos_fmt", "facturacion_brl", "pct_retraso_fmt"]` con `hovertemplate="<b>%{hovertext}</b> (%{customdata[0]})<br>Pedidos: %{customdata[1]}<br>Facturación: %{customdata[2]}<br>% Retraso: %{customdata[3]}<extra></extra>"`.

## Notas relacionadas

- Implementación SQL: [[Consultas-SQL-y-CTEs]]
- Renderizado y filtros: [[Dashboard-Streamlit]]
- Validación de cuadres y grano: [[Grano-y-Trampa-del-Grano]]
- Tareas vinculadas: [[T-01]], [[T-13]], [[T-18]]
- Volver al índice: [[MOC-Arquitectura]]
