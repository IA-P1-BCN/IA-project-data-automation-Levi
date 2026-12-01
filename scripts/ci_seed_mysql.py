"""Poblado sintético de las 9 tablas Olist en MySQL 8 para pruebas E2E en CI/CD."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import get_config, get_engine, test_connection  # noqa: E402


def seed_mysql_for_ci() -> int:
    """Inserta datos sintéticos en MySQL 8 cubriendo multi-ítem, multi-pago, nulos y retrasos."""
    config = get_config()
    engine = get_engine(config)
    test_connection(engine)

    customers = pd.DataFrame(
        [
            {
                "customer_id": "c-1",
                "customer_unique_id": "cu-1",
                "customer_zip_code_prefix": 1310,
                "customer_city": "sao paulo",
                "customer_state": "SP",
            },
            {
                "customer_id": "c-2",
                "customer_unique_id": "cu-2",
                "customer_zip_code_prefix": 20040,
                "customer_city": "rio de janeiro",
                "customer_state": "RJ",
            },
            {
                "customer_id": "c-3",
                "customer_unique_id": "cu-1",
                "customer_zip_code_prefix": 13010,
                "customer_city": "campinas",
                "customer_state": "SP",
            },
        ]
    )

    orders = pd.DataFrame(
        [
            {
                "order_id": "ord-1",
                "customer_id": "c-1",
                "order_status": "delivered",
                "order_purchase_timestamp": pd.Timestamp("2018-03-10 10:00:00"),
                "order_approved_at": pd.Timestamp("2018-03-10 10:15:00"),
                "order_delivered_carrier_date": pd.Timestamp("2018-03-12 08:00:00"),
                "order_delivered_customer_date": pd.Timestamp("2018-03-18 12:00:00"),
                "order_estimated_delivery_date": pd.Timestamp("2018-03-20 00:00:00"),
            },
            {
                "order_id": "ord-2",
                "customer_id": "c-2",
                "order_status": "delivered",
                "order_purchase_timestamp": pd.Timestamp("2018-04-05 14:00:00"),
                "order_approved_at": pd.Timestamp("2018-04-05 14:10:00"),
                "order_delivered_carrier_date": pd.Timestamp("2018-04-07 09:00:00"),
                "order_delivered_customer_date": pd.Timestamp("2018-04-22 09:00:00"),
                "order_estimated_delivery_date": pd.Timestamp("2018-04-18 00:00:00"),
            },
            {
                "order_id": "ord-3",
                "customer_id": "c-3",
                "order_status": "canceled",
                "order_purchase_timestamp": pd.Timestamp("2018-05-01 09:00:00"),
                "order_approved_at": pd.Timestamp("2018-05-01 09:05:00"),
                "order_delivered_carrier_date": pd.NaT,
                "order_delivered_customer_date": pd.NaT,
                "order_estimated_delivery_date": pd.Timestamp("2018-05-15 00:00:00"),
            },
        ]
    )

    # ord-1 tiene 2 artículos (y 2 pagos + 2 reseñas) para ejercitar la trampa del grano en MySQL 8
    order_items = pd.DataFrame(
        [
            {
                "order_id": "ord-1",
                "order_item_id": 1,
                "product_id": "prod-1",
                "seller_id": "sell-1",
                "shipping_limit_date": pd.Timestamp("2018-03-14 00:00:00"),
                "price": 100.00,
                "freight_value": 10.00,
            },
            {
                "order_id": "ord-1",
                "order_item_id": 2,
                "product_id": "prod-2",
                "seller_id": "sell-1",
                "shipping_limit_date": pd.Timestamp("2018-03-14 00:00:00"),
                "price": 50.00,
                "freight_value": 10.00,
            },
            {
                "order_id": "ord-2",
                "order_item_id": 1,
                "product_id": "prod-3",
                "seller_id": "sell-2",
                "shipping_limit_date": pd.Timestamp("2018-04-09 00:00:00"),
                "price": 200.00,
                "freight_value": 20.00,
            },
            {
                "order_id": "ord-3",
                "order_item_id": 1,
                "product_id": "prod-1",
                "seller_id": "sell-1",
                "shipping_limit_date": pd.Timestamp("2018-05-04 00:00:00"),
                "price": 80.00,
                "freight_value": 10.00,
            },
        ]
    )

    order_payments = pd.DataFrame(
        [
            {
                "order_id": "ord-1",
                "payment_sequential": 1,
                "payment_type": "credit_card",
                "payment_installments": 3,
                "payment_value": 100.00,
            },
            {
                "order_id": "ord-1",
                "payment_sequential": 2,
                "payment_type": "voucher",
                "payment_installments": 1,
                "payment_value": 70.00,
            },
            {
                "order_id": "ord-2",
                "payment_sequential": 1,
                "payment_type": "boleto",
                "payment_installments": 1,
                "payment_value": 220.00,
            },
            {
                "order_id": "ord-3",
                "payment_sequential": 1,
                "payment_type": "credit_card",
                "payment_installments": 2,
                "payment_value": 90.00,
            },
        ]
    )

    order_reviews = pd.DataFrame(
        [
            {
                "review_id": "rev-1",
                "order_id": "ord-1",
                "review_score": 5,
                "review_comment_title": "Otimo",
                "review_comment_message": "Entrega rapida",
                "review_creation_date": pd.Timestamp("2018-03-19 00:00:00"),
                "review_answer_timestamp": pd.Timestamp("2018-03-19 12:00:00"),
            },
            {
                "review_id": "rev-2",
                "order_id": "ord-1",
                "review_score": 4,
                "review_comment_title": "Bom",
                "review_comment_message": "Segundo item ok",
                "review_creation_date": pd.Timestamp("2018-03-19 01:00:00"),
                "review_answer_timestamp": pd.Timestamp("2018-03-19 13:00:00"),
            },
            {
                "review_id": "rev-3",
                "order_id": "ord-2",
                "review_score": 3,
                "review_comment_title": "Atraso",
                "review_comment_message": "Demorou um pouco",
                "review_creation_date": pd.Timestamp("2018-04-23 00:00:00"),
                "review_answer_timestamp": pd.Timestamp("2018-04-23 10:00:00"),
            },
            {
                "review_id": "rev-4",
                "order_id": "ord-3",
                "review_score": 2,
                "review_comment_title": "Cancelado",
                "review_comment_message": "Pedido cancelado",
                "review_creation_date": pd.Timestamp("2018-05-02 00:00:00"),
                "review_answer_timestamp": pd.Timestamp("2018-05-02 10:00:00"),
            },
        ]
    )

    # Incluye prod-4 sin categoría y sin ventas para validar LEFT JOIN y cardinalidad exacta
    products = pd.DataFrame(
        [
            {
                "product_id": "prod-1",
                "product_category_name": "informatica_acessorios",
                "product_name_lenght": 40.0,
                "product_description_lenght": 200.0,
                "product_photos_qty": 2.0,
                "product_weight_g": 450.0,
                "product_length_cm": 20.0,
                "product_height_cm": 10.0,
                "product_width_cm": 15.0,
            },
            {
                "product_id": "prod-2",
                "product_category_name": "cama_mesa_banho",
                "product_name_lenght": 35.0,
                "product_description_lenght": 150.0,
                "product_photos_qty": 1.0,
                "product_weight_g": 800.0,
                "product_length_cm": 30.0,
                "product_height_cm": 12.0,
                "product_width_cm": 25.0,
            },
            {
                "product_id": "prod-3",
                "product_category_name": "esporte_lazer",
                "product_name_lenght": 30.0,
                "product_description_lenght": 180.0,
                "product_photos_qty": 3.0,
                "product_weight_g": 1200.0,
                "product_length_cm": 40.0,
                "product_height_cm": 15.0,
                "product_width_cm": 20.0,
            },
            {
                "product_id": "prod-4",
                "product_category_name": None,
                "product_name_lenght": None,
                "product_description_lenght": None,
                "product_photos_qty": None,
                "product_weight_g": 300.0,
                "product_length_cm": 10.0,
                "product_height_cm": 10.0,
                "product_width_cm": 10.0,
            },
        ]
    )

    # Incluye sell-3 sin ventas para validar LEFT JOIN y cardinalidad exacta
    sellers = pd.DataFrame(
        [
            {
                "seller_id": "sell-1",
                "seller_zip_code_prefix": 1310,
                "seller_city": "sao paulo",
                "seller_state": "SP",
            },
            {
                "seller_id": "sell-2",
                "seller_zip_code_prefix": 80010,
                "seller_city": "curitiba",
                "seller_state": "PR",
            },
            {
                "seller_id": "sell-3",
                "seller_zip_code_prefix": 30110,
                "seller_city": "belo horizonte",
                "seller_state": "MG",
            },
        ]
    )

    geolocation = pd.DataFrame(
        [
            {
                "geolocation_zip_code_prefix": 1310,
                "geolocation_lat": -23.56,
                "geolocation_lng": -46.65,
                "geolocation_city": "sao paulo",
                "geolocation_state": "SP",
            },
            {
                "geolocation_zip_code_prefix": 20040,
                "geolocation_lat": -22.90,
                "geolocation_lng": -43.17,
                "geolocation_city": "rio de janeiro",
                "geolocation_state": "RJ",
            },
        ]
    )

    categoria_traduccion = pd.DataFrame(
        [
            {
                "product_category_name": "informatica_acessorios",
                "product_category_name_english": "computers_accessories",
            },
            {
                "product_category_name": "cama_mesa_banho",
                "product_category_name_english": "bed_bath_table",
            },
            {
                "product_category_name": "esporte_lazer",
                "product_category_name_english": "sports_leisure",
            },
        ]
    )

    tables = {
        "customers": customers,
        "orders": orders,
        "order_items": order_items,
        "order_payments": order_payments,
        "order_reviews": order_reviews,
        "products": products,
        "sellers": sellers,
        "geolocation": geolocation,
        "categoria_traduccion": categoria_traduccion,
    }

    print(f"Sembrando {len(tables)} tablas Olist de prueba en MySQL ({config.host}:{config.port}/{config.database})...")
    for table_name, df in tables.items():
        df.to_sql(table_name, engine, if_exists="replace", index=False)
        print(f"  - {table_name:<22} -> {len(df)} filas")

    return 0


if __name__ == "__main__":
    raise SystemExit(seed_mysql_for_ci())
