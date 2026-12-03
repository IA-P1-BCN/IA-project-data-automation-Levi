---
titulo: "ADR-001: CTEs Pre-agregadas y Estrategia Anti-Trampa del Grano"
id: ADR-001
tipo: adr
estado: aceptada
fecha: "2026-12-01"
entrega_limite: "2026-12-08T23:59"
tags:
  - adr
  - sql
  - cte
  - grano
---

# ADR-001: CTEs Pre-agregadas y Estrategia Anti-Trampa del Grano

> [!INFO] Estado: Aceptada (`2026-12-01`)
> **Ámbito:** `queries/entregas_retrasos.sql`, `queries/clientes_actividad.sql`, `queries/catalogo_productos.sql`, `queries/vendedores.sql`

## Contexto

En el modelo relacional de Olist ([[Modelo-Datos-Olist]]), un pedido (`orders`, `99.441` filas) tiene cardinalidad `1:N` hacia `order_items` (`112.650`), `order_payments` (`103.886`) y `order_reviews` (`99.224`).

Un `JOIN` directo sin pre-agregación multiplica cada pedido (`artículos × pagos × reseñas`), inflando la facturación en torno a un **26%** y distorsionando promedios de reseñas y conteos de retrasos. Adicionalmente, en pedidos multi-producto o multi-vendedor, cruzar `order_items` con `order_payments` imputaría el pago total del pedido a cada línea de artículo.

## Alternativas consideradas

1. **Subconsultas correlacionadas en `SELECT`:** difíciles de mantener, menos legibles y más costosas en MySQL sobre ~100k filas.
2. **Limpiar duplicados en Python (`drop_duplicates`) después de traer todo de MySQL:** transfiere filas multiplicadas por red, oculta errores de agregación y no evita la doble suma en columnas financieras previas.
3. **CTEs pre-agregadas por clave de grano en SQL (`WITH`) + prohibición de cruzar `order_payments` en productos/vendedores:** mantiene el cálculo declarativo, auditable y en una sola lectura por tabla dentro de MySQL.

## Decisión

Adoptar **CTEs pre-agregadas (`WITH ...`)** en las 4 consultas SQL del proyecto:
- En `entregas_retrasos.sql` y `clientes_actividad.sql`, pre-agregar `order_payments`, `order_items` y `order_reviews` por `order_id` antes de cruzar con `orders` y `customers`.
- En `catalogo_productos.sql` y `vendedores.sql`, **no cruzar con `order_payments`** y separar métricas a nivel ítem (`order_items`) de métricas a nivel pedido único (`DISTINCT product_id/seller_id, order_id`) para reseñas y `% de retraso`.
- Comparar retrasos por fecha de calendario (`DATE(order_delivered_customer_date) > DATE(order_estimated_delivery_date)`) en `entregas_retrasos.sql` y `vendedores.sql`.
- Excluir `('canceled', 'unavailable')` al calcular `es_cliente_recurrente` en `clientes_actividad.sql`, manteniendo el total bruto en `num_pedidos` y `gasto_total` para reconciliar contra `orders` y `order_payments`.

## Consecuencias

- **Positivas:** cuadre financiero exacto con `order_payments` y `order_items.price`, 0 duplicados en claves primarias y reglas verificables estáticamente por `scripts/ci_audit.py` y `TestSqlContracts` en `tests/test_pipeline.py`.
- **Negativas / Trade-offs:** requiere MySQL 8.0+ (soporte completo de `WITH` y funciones ventana `ROW_NUMBER() OVER (...)`) e índices sobre las claves de `JOIN`/`GROUP BY` (resuelto en `scripts/load_olist_mysql.py`).

## Referencias

- [[Grano-y-Trampa-del-Grano]] · [[Consultas-SQL-y-CTEs]] · [[KPIs-y-Formulas]]
- Siguiente decisión relacionada: [[ADR-002-Validacion-Automatica-y-Escritura-Atomica]]
- Tareas: [[T-01]], [[T-06]], [[T-07]], [[T-10]] · Índice: [[MOC-Decisiones]]
