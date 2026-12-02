-- Grano: 1 fila = 1 vendedor (seller_id)
-- Estrategia anti-trampa del grano:
--   NO se cruza con order_payments. Se separan metricas a nivel item (order_items)
--   y metricas a nivel pedido unico (seller_id, order_id) para retrasos y reseñas.

WITH items_por_vendedor AS (
    SELECT
        seller_id,
        COUNT(*) AS unidades_vendidas,
        COUNT(DISTINCT product_id) AS num_productos_distintos,
        SUM(CAST(price AS DECIMAL(12, 2))) AS ingresos_productos,
        SUM(CAST(freight_value AS DECIMAL(12, 2))) AS ingresos_flete,
        SUM(CAST(price AS DECIMAL(12, 2)) + CAST(freight_value AS DECIMAL(12, 2))) AS ingresos_totales,
        ROUND(AVG(CAST(price AS DECIMAL(12, 2))), 2) AS precio_medio_item
    FROM order_items
    GROUP BY seller_id
),
reviews_por_pedido AS (
    SELECT
        order_id,
        AVG(review_score) AS review_score_pedido
    FROM order_reviews
    GROUP BY order_id
),
vendedor_pedidos_unicos AS (
    SELECT DISTINCT
        seller_id,
        order_id
    FROM order_items
),
pedidos_por_vendedor AS (
    SELECT
        vpu.seller_id,
        COUNT(*) AS num_pedidos,
        ROUND(
            100.0 * SUM(
                CASE
                    WHEN o.order_status = 'delivered'
                     AND o.order_delivered_customer_date IS NOT NULL
                     AND o.order_estimated_delivery_date IS NOT NULL
                     AND DATE(o.order_delivered_customer_date) > DATE(o.order_estimated_delivery_date)
                    THEN 1
                    ELSE 0
                END
            ) / NULLIF(
                SUM(
                    CASE
                        WHEN o.order_status = 'delivered'
                         AND o.order_delivered_customer_date IS NOT NULL
                         AND o.order_estimated_delivery_date IS NOT NULL
                        THEN 1
                        ELSE 0
                    END
                ),
                0
            ),
            2
        ) AS pct_entregas_retraso,
        ROUND(AVG(rpp.review_score_pedido), 2) AS review_score_medio,
        MIN(o.order_purchase_timestamp) AS primera_venta,
        MAX(o.order_purchase_timestamp) AS ultima_venta
    FROM vendedor_pedidos_unicos vpu
    INNER JOIN orders o
        ON vpu.order_id = o.order_id
    LEFT JOIN reviews_por_pedido rpp
        ON vpu.order_id = rpp.order_id
    GROUP BY vpu.seller_id
)
SELECT
    s.seller_id,
    s.seller_city,
    s.seller_state,
    COALESCE(pv.num_pedidos, 0) AS num_pedidos,
    COALESCE(iv.unidades_vendidas, 0) AS unidades_vendidas,
    COALESCE(iv.num_productos_distintos, 0) AS num_productos_distintos,
    COALESCE(iv.ingresos_productos, 0.00) AS ingresos_productos,
    COALESCE(iv.ingresos_flete, 0.00) AS ingresos_flete,
    COALESCE(iv.ingresos_totales, 0.00) AS ingresos_totales,
    COALESCE(iv.precio_medio_item, 0.00) AS precio_medio_item,
    pv.pct_entregas_retraso,
    pv.review_score_medio,
    pv.primera_venta,
    pv.ultima_venta
FROM sellers s
LEFT JOIN items_por_vendedor iv
    ON s.seller_id = iv.seller_id
LEFT JOIN pedidos_por_vendedor pv
    ON s.seller_id = pv.seller_id;
