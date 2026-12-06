---
titulo: "Grano y Trampa del Grano"
tipo: concept
area: arquitectura
estado: activo
fecha_creacion: "2026-12-02"
fecha_actualizacion: "2026-12-06"
entrega_limite: "2026-12-08T23:59"
tags:
  - grano
  - calidad-datos
  - olist
  - reconciliacion
---

# Grano y Trampa del Grano

> [!WARNING] La trampa del grano (~26% de inflación)
> En Olist, un mismo pedido (`orders`, `99.441` filas) puede tener varios artículos (`order_items`, `112.650`), varios pagos (`order_payments`, `103.886`) y varias reseñas (`order_reviews`, `99.224`). Si se realiza un `JOIN` directo sin pre-agregar primero, cada pedido se multiplica por el producto cartesiano `artículos × pagos × reseñas` e infla la facturación alrededor de un **26%**.
>
> **Medición real (`2026-12-06`, `scripts/medir_trampa_grano.py`):** `SUM(order_payments)` = `R$ 16.008.872,12`; `orders × order_items × order_payments` = `R$ 20.308.134,71` (**+26,86 %**); añadiendo `order_reviews` = `R$ 20.416.842,54` (**+27,53 %**).

## ¿Qué es el grano y cómo se controla?

El **grano** define qué representa exactamente una fila de un dataset. Antes de ejecutar SQL o exportar CSV, cada tabla de salida responde a la regla: *"cada fila es exactamente un/una..."*.

```mermaid
flowchart TD
    O["orders (1 pedido)"] -->|"1:N"| I["order_items (3 artículos)"]
    O -->|"1:N"| P["order_payments (2 pagos)"]
    O -->|"1:N"| R["order_reviews (2 reseñas)"]

    I --> BAD["JOIN directo sin pre-agregar"]
    P --> BAD
    R --> BAD
    BAD -->|"3 × 2 × 2 = 12 filas"| INFL["Inflación ~26% en facturación"]

    I -->|"CTE GROUP BY order_id"| OK["1 fila por order_id"]
    P -->|"CTE GROUP BY order_id"| OK
    R -->|"CTE GROUP BY order_id"| OK
```

## Grano exacto y reglas de reconciliación de los 4 datasets

Definidos contractualmente en `DATASET_SPECS` y verificados en `validate_dataset_grain()` + `validate_financial_reconciliation()` dentro de `src/olist_ETL.py` con tolerancia máxima **`tolerance = 0.01` R$**:

| Dataset (`output/*.csv`) | Grano (1 fila = …) | Clave Primaria (`pk_col`) | Columnas | Filas esperadas (Olist completo) | Aserciones automáticas en `src/olist_ETL.py` |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `entregas_retrasos.csv` | 1 pedido | `order_id` | 23 | `99.441` | `0` nulos/duplicados PK; `len == orders`; `\|SUM(total_pagado) - SUM(order_payments.payment_value)\| <= 0.01` |
| `clientes_actividad.csv` | 1 persona cliente única | `customer_unique_id` | 13 | ~`96.096` | `0` nulos/duplicados PK; `len == COUNT(DISTINCT customer_unique_id)`; `SUM(num_pedidos) == orders`; `\|SUM(gasto_total) - SUM(order_payments.payment_value)\| <= 0.01` |
| `catalogo_productos.csv` | 1 producto | `product_id` | 12 | `32.951` | `0` nulos/duplicados PK; `len == products`; `SUM(unidades_vendidas) == order_items` (`112.650`); `\|SUM(ingresos_productos) - SUM(order_items.price)\| <= 0.01` |
| `vendedores.csv` | 1 vendedor | `seller_id` | 14 | `3.095` | `0` nulos/duplicados PK; `len == sellers`; `SUM(unidades_vendidas) == order_items` (`112.650`); `\|SUM(ingresos_productos) - SUM(order_items.price)\| <= 0.01` |

## Aserciones implementadas en código (`src/olist_ETL.py`)

### 1. Totales de control en MySQL (`fetch_control_totals`)
Dentro de la misma transacción `REPEATABLE READ`, el ETL extrae los totales reales directamente desde las tablas fuente:
- `total_orders`: `COUNT(*) FROM orders`
- `total_payments`: `COALESCE(SUM(CAST(payment_value AS DECIMAL(14, 2))), 0.00) FROM order_payments`
- `total_items`: `COUNT(*) FROM order_items`
- `total_items_price`: `COALESCE(SUM(CAST(price AS DECIMAL(14, 2))), 0.00) FROM order_items`
- `total_customers_unique`: `COUNT(DISTINCT customer_unique_id) FROM customers`
- `total_products`: `COUNT(*) FROM products`
- `total_sellers`: `COUNT(*) FROM sellers`

### 2. Validación de grano por dataset (`validate_dataset_grain`)
Lanza `GrainValidationError` si ocurre cualquiera de estas condiciones:
1. El DataFrame está vacío (`df.empty`).
2. Falta alguna columna del contrato `expected_columns`.
3. Existen valores `NaN`/`NULL` en `pk_col`.
4. Existen filas duplicadas en `pk_col` (`df[pk_col].duplicated().sum() > 0`).

### 3. Reconciliación financiera y de cardinalidad (`validate_financial_reconciliation`)
- Comprueba que estén presentes los 4 datasets de `DATASET_SPECS`.
- Acumula todos los errores detectados (cardinalidad, suma de pedidos/unidades y diferencia monetaria `> 0.01` R$) y, si hay al menos un fallo, lanza `GrainValidationError` **antes** de llamar a `export_datasets_atomically()`.
- De este modo, si ocurre una regresión en SQL, `output/*.csv` permanece intacto y no se contaminan los datos del dashboard.

> [!TIP] Cobertura en pruebas automatizadas
> `tests/test_pipeline.py` verifica explícitamente tanto el rechazo por PK duplicada (`test_grain_trap_duplicate_pk_raises_error`) como la simulación de inflación ~26% (`test_grain_trap_revenue_inflation_raises_error_and_protects_output`), confirmando que no se escribe ningún CSV en `output/`.

## Notas relacionadas

- Implementación de las consultas sin trampa: [[Consultas-SQL-y-CTEs]]
- Decisión arquitectónica: [[ADR-001-CTEs-Preagregadas-Anti-Trampa-Grano]] · [[ADR-002-Validacion-Automatica-y-Escritura-Atomica]]
- Filtros por grano en la interfaz: [[Dashboard-Streamlit]] · [[ADR-003-Streamlit-Cache-y-Filtros-por-Grano]]
- Tareas asociadas: [[T-01]], [[T-09]], [[T-10]], [[T-18]]
- Volver al índice: [[MOC-Arquitectura]]
