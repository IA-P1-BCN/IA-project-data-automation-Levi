---
titulo: "Modelo de Datos Olist en MySQL"
tipo: data-model
area: arquitectura
estado: activo
fecha_creacion: "2026-12-02"
fecha_actualizacion: "2026-12-02"
entrega_limite: "2026-12-08T23:59"
tags:
  - modelo-datos
  - mysql
  - olist
  - er-diagram
---

# Modelo de Datos Olist en MySQL

> [!INFO] Base de datos fuente
> El esquema relacional en MySQL (`olist`, charset `utf8mb4`) consta de **9 tablas** cargadas de forma reproducible mediante `scripts/load_olist_mysql.py` a partir de los CSV públicos de Kaggle (Olist, **99.441 pedidos** entre 2016 y 2018, licencia CC BY-NC-SA 4.0).

## Diagrama Entidad-Relación

```mermaid
erDiagram
    customers {
        varchar64 customer_id PK
        varchar64 customer_unique_id
        int customer_zip_code_prefix
        string customer_city
        string customer_state
    }
    orders {
        varchar64 order_id PK
        varchar64 customer_id FK
        string order_status
        datetime order_purchase_timestamp
        datetime order_approved_at
        datetime order_delivered_carrier_date
        datetime order_delivered_customer_date
        datetime order_estimated_delivery_date
    }
    order_items {
        varchar64 order_id FK
        int order_item_id
        varchar64 product_id FK
        varchar64 seller_id FK
        datetime shipping_limit_date
        decimal price
        decimal freight_value
    }
    order_payments {
        varchar64 order_id FK
        int payment_sequential
        string payment_type
        int payment_installments
        decimal payment_value
    }
    order_reviews {
        varchar64 review_id
        varchar64 order_id FK
        int review_score
        string review_comment_title
        string review_comment_message
        datetime review_creation_date
        datetime review_answer_timestamp
    }
    products {
        varchar64 product_id PK
        varchar100 product_category_name FK
        float product_name_lenght
        float product_description_lenght
        float product_photos_qty
        float product_weight_g
        float product_length_cm
        float product_height_cm
        float product_width_cm
    }
    sellers {
        varchar64 seller_id PK
        int seller_zip_code_prefix
        string seller_city
        string seller_state
    }
    categoria_traduccion {
        varchar100 product_category_name PK
        varchar100 product_category_name_english
    }
    geolocation {
        int geolocation_zip_code_prefix
        float geolocation_lat
        float geolocation_lng
        string geolocation_city
        string geolocation_state
    }

    customers ||--|| orders : "customer_id (1:1 por pedido)"
    orders ||--o{ order_items : "order_id (1:N)"
    orders ||--o{ order_payments : "order_id (1:N)"
    orders ||--o{ order_reviews : "order_id (1:N)"
    products ||--o{ order_items : "product_id (1:N)"
    sellers ||--o{ order_items : "seller_id (1:N)"
    categoria_traduccion ||--o{ products : "product_category_name (0..1)"
```

## Volúmenes reales y significado de cada tabla

| Tabla MySQL | CSV origen en `kaggle/` | Filas reales | Qué representa 1 fila | Clave de relación principal |
| :--- | :--- | ---: | :--- | :--- |
| `orders` | `olist_orders_dataset.csv` | `99.441` | 1 pedido (`order_id`) | `order_id`, `customer_id` |
| `customers` | `olist_customers_dataset.csv` | `99.441` | 1 registro de cliente por pedido (`customer_id`); la persona real es `customer_unique_id` (~`96.096` únicos) | `customer_id`, `customer_unique_id` |
| `order_items` | `olist_order_items_dataset.csv` | `112.650` | 1 línea de artículo dentro de un pedido | `(order_id, order_item_id)`, `product_id`, `seller_id` |
| `order_payments` | `olist_order_payments_dataset.csv` | `103.886` | 1 pago asociado a un pedido | `(order_id, payment_sequential)` |
| `order_reviews` | `olist_order_reviews_dataset.csv` | `99.224` | 1 reseña asociada a un pedido (`review_id` puede repetirse en Olist) | `order_id`, `review_id` |
| `products` | `olist_products_dataset.csv` | `32.951` | 1 producto del catálogo | `product_id`, `product_category_name` |
| `sellers` | `olist_sellers_dataset.csv` | `3.095` | 1 vendedor registrado | `seller_id` |
| `geolocation` | `olist_geolocation_dataset.csv` | `1.000.163` | 1 punto lat/lng asociado a un prefijo postal | `geolocation_zip_code_prefix` |
| `categoria_traduccion` | `product_category_name_translation.csv` | `71` | 1 traducción portugués → inglés de categoría | `product_category_name` |

## Carga reproducible e indexación (`scripts/load_olist_mysql.py`)

El cargador oficial automatiza tres detalles críticos para rendimiento y fiabilidad:
1. **Tipado de fechas:** toda columna terminada en `_date`, `_timestamp` o `_at` se convierte con `pd.to_datetime(..., errors="coerce")`.
2. **Columnas indexables (`VARCHAR_COLUMNS`):** `pandas.to_sql` convierte texto genérico en `TEXT`, que MySQL no permite indexar sin longitud de prefijo. Por ello, los IDs (`customer_id`, `customer_unique_id`, `order_id`, `product_id`, `seller_id`, `review_id`) se tipan como `String(64)` y los nombres de categoría como `String(100)`.
3. **Índices no únicos (`TABLE_INDEXES`):** tras `to_sql(..., if_exists="replace")`, `create_indexes()` ejecuta `CREATE INDEX` sobre las claves de `JOIN` y `GROUP BY` (no únicos para tolerar duplicados nativos como `review_id` en Olist). `geolocation` no recibe índices al no intervenir en las 4 consultas analíticas.
4. **Verificación final:** valida `SELECT COUNT(*) FROM orders` == `EXPECTED_ORDERS_COUNT` (`99441`); si no coincide devuelve código de salida `3`.

> [!NOTE] Entorno sintético para CI/CD
> En GitHub Actions, `scripts/ci_seed_mysql.py` siembra estas mismas 9 tablas en `mysql:8.0` con casos representativos (multi-ítem, multi-pago, multi-reseña, pedidos cancelados, retrasos y productos/vendedores sin ventas) para validar el ETL de extremo a extremo.

## Notas relacionadas

- Prevención de multiplicación de filas: [[Grano-y-Trampa-del-Grano]]
- Consultas que leen este modelo: [[Consultas-SQL-y-CTEs]]
- Validación de estructura y carga: [[Arquitectura-Pipeline]] · [[CI-CD-y-Calidad]]
- Tareas vinculadas: [[T-03]], [[T-10]]
- Volver al índice: [[MOC-Arquitectura]]
