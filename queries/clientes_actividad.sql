-- Grano: 1 fila = 1 persona cliente unica (customer_unique_id)
-- Estrategia anti-trampa del grano:
--   Primero se consolidan pagos, items y reseñas al nivel de pedido (order_id)
--   y posteriormente se agrega por customer_unique_id, tomando la ubicacion del pedido mas reciente.

WITH pagos_por_pedido AS (
    SELECT
        order_id,
        SUM(CAST(payment_value AS DECIMAL(12, 2))) AS total_pagado
    FROM order_payments
    GROUP BY order_id
),
items_por_pedido AS (
    SELECT
        order_id,
        COUNT(*) AS num_items
    FROM order_items
    GROUP BY order_id
),
reviews_por_pedido AS (
    SELECT
        order_id,
        AVG(review_score) AS review_score_medio
    FROM order_reviews
    GROUP BY order_id
),
pedidos_base AS (
    SELECT
        o.order_id,
        c.customer_unique_id,
        c.customer_city,
        c.customer_state,
        o.order_purchase_timestamp,
        CASE WHEN o.order_status IN ('canceled', 'unavailable') THEN 0 ELSE 1 END AS es_pedido_valido,
        COALESCE(i.num_items, 0) AS num_items,
        COALESCE(p.total_pagado, 0.00) AS total_pagado,
        r.review_score_medio
    FROM orders o
    INNER JOIN customers c
        ON o.customer_id = c.customer_id
    LEFT JOIN items_por_pedido i
        ON o.order_id = i.order_id
    LEFT JOIN pagos_por_pedido p
        ON o.order_id = p.order_id
    LEFT JOIN reviews_por_pedido r
        ON o.order_id = r.order_id
),
ubicacion_reciente AS (
    SELECT
        customer_unique_id,
        customer_city,
        customer_state,
        ROW_NUMBER() OVER (
            PARTITION BY customer_unique_id
            ORDER BY order_purchase_timestamp DESC, order_id DESC
        ) AS rn
    FROM pedidos_base
),
clientes_agregados AS (
    SELECT
        customer_unique_id,
        COUNT(*) AS num_pedidos,
        -- num_pedidos y gasto_total incluyen todos los pedidos (cuadran con orders y order_payments);
        -- la recurrencia solo cuenta pedidos validos: un pedido cancelado no es una recompra.
        CASE WHEN SUM(es_pedido_valido) > 1 THEN 1 ELSE 0 END AS es_cliente_recurrente,
        SUM(num_items) AS total_items,
        ROUND(SUM(total_pagado), 2) AS gasto_total,
        ROUND(SUM(total_pagado) / COUNT(*), 2) AS ticket_medio,
        MIN(order_purchase_timestamp) AS primera_compra,
        MAX(order_purchase_timestamp) AS ultima_compra,
        YEAR(MIN(order_purchase_timestamp)) AS anio_primera_compra,
        DATEDIFF(MAX(order_purchase_timestamp), MIN(order_purchase_timestamp)) AS dias_vida_cliente,
        ROUND(AVG(review_score_medio), 2) AS review_score_medio
    FROM pedidos_base
    GROUP BY customer_unique_id
)
SELECT
    ca.customer_unique_id,
    ur.customer_city,
    ur.customer_state,
    ca.num_pedidos,
    ca.es_cliente_recurrente,
    ca.total_items,
    ca.gasto_total,
    ca.ticket_medio,
    ca.primera_compra,
    ca.ultima_compra,
    ca.anio_primera_compra,
    ca.dias_vida_cliente,
    ca.review_score_medio
FROM clientes_agregados ca
INNER JOIN ubicacion_reciente ur
    ON ca.customer_unique_id = ur.customer_unique_id
   AND ur.rn = 1;
