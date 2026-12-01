-- Grano: 1 fila = 1 producto (product_id)
-- Estrategia anti-trampa del grano:
--   NO se cruza con order_payments para evitar inflar o atribuir erroneamente pagos
--   en pedidos multi-producto. Las reseñas se promedian sobre pedidos unicos por producto.

WITH items_por_producto AS (
    SELECT
        product_id,
        COUNT(*) AS unidades_vendidas,
        COUNT(DISTINCT order_id) AS num_pedidos,
        SUM(CAST(price AS DECIMAL(12, 2))) AS ingresos_productos,
        SUM(CAST(freight_value AS DECIMAL(12, 2))) AS ingresos_flete,
        ROUND(AVG(CAST(price AS DECIMAL(12, 2))), 2) AS precio_medio
    FROM order_items
    GROUP BY product_id
),
reviews_por_pedido AS (
    SELECT
        order_id,
        AVG(review_score) AS review_score_pedido
    FROM order_reviews
    GROUP BY order_id
),
producto_pedidos_unicos AS (
    SELECT DISTINCT
        product_id,
        order_id
    FROM order_items
),
reviews_por_producto AS (
    SELECT
        ppu.product_id,
        ROUND(AVG(rpp.review_score_pedido), 2) AS review_score_medio
    FROM producto_pedidos_unicos ppu
    INNER JOIN reviews_por_pedido rpp
        ON ppu.order_id = rpp.order_id
    GROUP BY ppu.product_id
)
SELECT
    p.product_id,
    COALESCE(NULLIF(TRIM(p.product_category_name), ''), 'sin_categoria') AS categoria_pt,
    COALESCE(
        NULLIF(TRIM(ct.product_category_name_english), ''),
        NULLIF(TRIM(p.product_category_name), ''),
        'sin_categoria'
    ) AS categoria_en,
    p.product_weight_g,
    p.product_photos_qty,
    COALESCE(ip.unidades_vendidas, 0) AS unidades_vendidas,
    COALESCE(ip.num_pedidos, 0) AS num_pedidos,
    COALESCE(ip.ingresos_productos, 0.00) AS ingresos_productos,
    COALESCE(ip.ingresos_flete, 0.00) AS ingresos_flete,
    COALESCE(ip.ingresos_productos, 0.00) + COALESCE(ip.ingresos_flete, 0.00) AS ingresos_brutos,
    COALESCE(ip.precio_medio, 0.00) AS precio_medio,
    rp.review_score_medio
FROM products p
LEFT JOIN categoria_traduccion ct
    ON p.product_category_name = ct.product_category_name
LEFT JOIN items_por_producto ip
    ON p.product_id = ip.product_id
LEFT JOIN reviews_por_producto rp
    ON p.product_id = rp.product_id;
