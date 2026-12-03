---
titulo: "Consultas SQL y CTEs Pre-agregadas"
tipo: sql-design
area: arquitectura
estado: activo
fecha_creacion: "2026-12-02"
fecha_actualizacion: "2026-12-02"
entrega_limite: "2026-12-08T23:59"
tags:
  - sql
  - cte
  - mysql
  - grano
---

# Consultas SQL y CTEs Pre-agregadas

> [!IMPORTANT] Regla arquitectónica de `queries/*.sql`
> Las 4 consultas utilizan bloques `WITH` (CTEs) que reducen cada tabla de detalle al grano objetivo **antes** de ejecutar cualquier `JOIN`. Además, `catalogo_productos.sql` y `vendedores.sql` **tienen prohibido cruzar con `order_payments`**, regla vigilada tanto por `scripts/ci_audit.py` como por `tests/test_pipeline.py`.

## 1. `queries/entregas_retrasos.sql` (grano: `order_id`)

- **CTEs utilizadas:**
  1. `pagos_por_pedido`: `COUNT(*) AS num_pagos`, `SUM(CAST(payment_value AS DECIMAL(12, 2))) AS total_pagado`, `MAX(payment_installments) AS max_cuotas` agrupado por `order_id`.
  2. `pagos_rank` + `pagos_principal`: calcula el `metodo_pago_principal` con `ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY SUM(CAST(payment_value AS DECIMAL(12, 2))) DESC, payment_type ASC)` filtrando `WHERE rn = 1` (desempate determinista por nombre).
  3. `items_por_pedido`: `num_items`, `importe_productos` (`SUM(price)`), `importe_flete` (`SUM(freight_value)`) por `order_id`.
  4. `reviews_por_pedido`: `COUNT(*) AS num_reviews`, `ROUND(AVG(review_score), 2) AS review_score_medio` por `order_id`.
- **Cruce final:** `FROM orders o INNER JOIN customers c ON o.customer_id = c.customer_id` seguido de `LEFT JOIN` a las 4 CTEs (conserva pedidos sin pagos, sin ítems o sin reseñas).
- **Lógica temporal y de retraso:**
  - `dias_entrega_real` y `dias_entrega_estimada`: `ROUND(TIMESTAMPDIFF(SECOND, ...) / 86400.0, 2)`.
  - `dias_retraso`: `DATEDIFF(o.order_delivered_customer_date, o.order_estimated_delivery_date)` solo cuando `order_status = 'delivered'` y ambas fechas existen.
  - `es_retraso`: `1` solo cuando `order_status = 'delivered'`, ambas fechas existen y `DATE(o.order_delivered_customer_date) > DATE(o.order_estimated_delivery_date)` (compara fechas de calendario porque la fecha estimada en Olist viene a las `00:00:00`, evitando falsos retrasos por entregas el mismo día estimado).

## 2. `queries/clientes_actividad.sql` (grano: `customer_unique_id`)

- **CTEs utilizadas:**
  1. `pagos_por_pedido`, `items_por_pedido`, `reviews_por_pedido`: consolidadas primero a nivel `order_id`.
  2. `pedidos_base`: une `orders` + `customers` + las 3 CTEs previas y añade `es_pedido_valido` (`0` si `order_status IN ('canceled', 'unavailable')`, `1` en caso contrario).
  3. `ubicacion_reciente`: selecciona la última ubicación conocida del cliente con `ROW_NUMBER() OVER (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp DESC, order_id DESC)`.
  4. `clientes_agregados`: agrupa por `customer_unique_id`.
- **Matiz financiero vs recurrencia:**
  - `num_pedidos` y `gasto_total` incluyen **todos** los pedidos para garantizar el cuadre 1:1 del ETL con `orders` y `order_payments`.
  - `es_cliente_recurrente` evalúa `CASE WHEN SUM(es_pedido_valido) > 1 THEN 1 ELSE 0 END` para que un pedido cancelado o no disponible no cuente como recompra real.

## 3. `queries/catalogo_productos.sql` (grano: `product_id`)

> [!WARNING] ¿Por qué NO cruza `order_payments`?
> Un pago en `order_payments` pertenece al **pedido completo**, nunca a un artículo individual. Si un pedido tiene 2 productos de distinto precio y 2 pagos, cruzar `order_items` con `order_payments` duplicaría los importes e imputaría el pago total del pedido (incluyendo flete o cupones) a cada producto. Por eso los ingresos de producto y vendedor provienen exclusivamente de `order_items.price` y `order_items.freight_value`.

- **CTEs utilizadas:**
  1. `items_por_producto`: agrupa `order_items` por `product_id` (`unidades_vendidas`, `COUNT(DISTINCT order_id) AS num_pedidos`, `ingresos_productos`, `ingresos_flete`, `precio_medio`).
  2. `reviews_por_pedido`: promedio de `review_score` por `order_id`.
  3. `producto_pedidos_unicos`: `SELECT DISTINCT product_id, order_id FROM order_items` para que un pedido con 3 unidades del mismo producto no pese triple en la media de reseñas.
  4. `reviews_por_producto`: promedia `reviews_por_pedido` sobre `producto_pedidos_unicos`.
- **Cruce final:** `FROM products p` con `LEFT JOIN categoria_traduccion ct`, `LEFT JOIN items_por_producto ip` y `LEFT JOIN reviews_por_producto rp`. Conserva los `32.951` productos (incluso sin ventas) y aplica fallback `'sin_categoria'` mediante `COALESCE(NULLIF(TRIM(...), ''), ...)`.

## 4. `queries/vendedores.sql` (grano: `seller_id`)

- **Por qué tampoco cruza `order_payments`:** misma razón de atribución en pedidos multi-vendedor; la facturación atribuible al vendedor se mide por `order_items.price` + `freight_value`.
- **CTEs utilizadas (separación estricta de niveles):**
  1. `items_por_vendedor` (nivel artículo): `unidades_vendidas`, `num_productos_distintos`, `ingresos_productos`, `ingresos_flete`, `ingresos_totales` (`price + freight_value`), `precio_medio_item`.
  2. `reviews_por_pedido` (nivel pedido).
  3. `vendedor_pedidos_unicos`: `SELECT DISTINCT seller_id, order_id FROM order_items`.
  4. `pedidos_por_vendedor` (nivel pedido único por vendedor): calcula `num_pedidos`, `pct_entregas_retraso` (comparando `DATE(order_delivered_customer_date) > DATE(order_estimated_delivery_date)` sobre entregados con fechas completas y `NULLIF(..., 0)` para evitar división por cero), `review_score_medio`, `primera_venta` y `ultima_venta`.
- **Cruce final:** `FROM sellers s LEFT JOIN items_por_vendedor iv LEFT JOIN pedidos_por_vendedor pv`, preservando todos los vendedores (`3.095`).

## Notas relacionadas

- Explicación de la trampa y validaciones: [[Grano-y-Trampa-del-Grano]]
- Decisión técnica: [[ADR-001-CTEs-Preagregadas-Anti-Trampa-Grano]]
- Definición de KPIs sobre estas columnas: [[KPIs-y-Formulas]]
- Esquema fuente: [[Modelo-Datos-Olist]]
- Tareas relacionadas: [[T-06]], [[T-07]], [[T-10]]
- Volver al índice: [[MOC-Arquitectura]]
