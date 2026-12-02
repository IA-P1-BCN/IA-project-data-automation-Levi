-- Grano: 1 fila = 1 pedido (order_id)
-- Estrategia anti-trampa del grano:
--   Se pre-agregan order_payments, order_items y order_reviews por order_id en CTEs
--   independientes antes de cruzar con orders y customers.

WITH pagos_por_pedido AS (
    SELECT
        order_id,
        COUNT(*) AS num_pagos,
        SUM(CAST(payment_value AS DECIMAL(12, 2))) AS total_pagado,
        MAX(payment_installments) AS max_cuotas
    FROM order_payments
    GROUP BY order_id
),
pagos_rank AS (
    SELECT
        order_id,
        payment_type,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY SUM(CAST(payment_value AS DECIMAL(12, 2))) DESC, payment_type ASC
        ) AS rn
    FROM order_payments
    GROUP BY order_id, payment_type
),
pagos_principal AS (
    SELECT
        order_id,
        payment_type AS metodo_pago_principal
    FROM pagos_rank
    WHERE rn = 1
),
items_por_pedido AS (
    SELECT
        order_id,
        COUNT(*) AS num_items,
        SUM(CAST(price AS DECIMAL(12, 2))) AS importe_productos,
        SUM(CAST(freight_value AS DECIMAL(12, 2))) AS importe_flete
    FROM order_items
    GROUP BY order_id
),
reviews_por_pedido AS (
    SELECT
        order_id,
        COUNT(*) AS num_reviews,
        ROUND(AVG(review_score), 2) AS review_score_medio
    FROM order_reviews
    GROUP BY order_id
)
SELECT
    o.order_id,
    c.customer_unique_id,
    c.customer_city,
    c.customer_state,
    o.order_status,
    o.order_purchase_timestamp,
    YEAR(o.order_purchase_timestamp) AS anio_compra,
    DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS mes_compra,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    CASE
        WHEN o.order_delivered_customer_date IS NOT NULL
        THEN ROUND(TIMESTAMPDIFF(SECOND, o.order_purchase_timestamp, o.order_delivered_customer_date) / 86400.0, 2)
    END AS dias_entrega_real,
    CASE
        WHEN o.order_estimated_delivery_date IS NOT NULL
        THEN ROUND(TIMESTAMPDIFF(SECOND, o.order_purchase_timestamp, o.order_estimated_delivery_date) / 86400.0, 2)
    END AS dias_entrega_estimada,
    -- La fecha estimada de Olist es un dia (hora 00:00:00): se comparan fechas de calendario,
    -- asi una entrega el mismo dia estimado no cuenta como retraso. dias_retraso usa el mismo
    -- universo que es_retraso (entregados con ambas fechas): dias_retraso > 0 <=> es_retraso = 1.
    CASE
        WHEN o.order_status = 'delivered'
         AND o.order_delivered_customer_date IS NOT NULL
         AND o.order_estimated_delivery_date IS NOT NULL
        THEN DATEDIFF(o.order_delivered_customer_date, o.order_estimated_delivery_date)
    END AS dias_retraso,
    CASE
        WHEN o.order_status = 'delivered'
         AND o.order_delivered_customer_date IS NOT NULL
         AND o.order_estimated_delivery_date IS NOT NULL
         AND DATE(o.order_delivered_customer_date) > DATE(o.order_estimated_delivery_date)
        THEN 1
        ELSE 0
    END AS es_retraso,
    COALESCE(i.num_items, 0) AS num_items,
    COALESCE(i.importe_productos, 0.00) AS importe_productos,
    COALESCE(i.importe_flete, 0.00) AS importe_flete,
    COALESCE(p.num_pagos, 0) AS num_pagos,
    COALESCE(p.total_pagado, 0.00) AS total_pagado,
    COALESCE(pp.metodo_pago_principal, 'sin_pago') AS metodo_pago_principal,
    COALESCE(p.max_cuotas, 0) AS max_cuotas,
    COALESCE(r.num_reviews, 0) AS num_reviews,
    r.review_score_medio
FROM orders o
INNER JOIN customers c
    ON o.customer_id = c.customer_id
LEFT JOIN items_por_pedido i
    ON o.order_id = i.order_id
LEFT JOIN pagos_por_pedido p
    ON o.order_id = p.order_id
LEFT JOIN pagos_principal pp
    ON o.order_id = pp.order_id
LEFT JOIN reviews_por_pedido r
    ON o.order_id = r.order_id;
