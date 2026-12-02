"""Carga reproducible de los 9 CSV de Kaggle (Olist) en MySQL."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import String, text
from sqlalchemy.engine import Engine
from sqlalchemy.types import TypeEngine

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import get_config, get_engine, test_connection  # noqa: E402

OLIST_TABLES: dict[str, str] = {
    "olist_customers_dataset.csv": "customers",
    "olist_orders_dataset.csv": "orders",
    "olist_order_items_dataset.csv": "order_items",
    "olist_order_payments_dataset.csv": "order_payments",
    "olist_order_reviews_dataset.csv": "order_reviews",
    "olist_products_dataset.csv": "products",
    "olist_sellers_dataset.csv": "sellers",
    "olist_geolocation_dataset.csv": "geolocation",
    "product_category_name_translation.csv": "categoria_traduccion",
}
EXPECTED_ORDERS_COUNT = 99441

# Columnas de texto usadas en JOIN/GROUP BY: como VARCHAR (no TEXT) para poder indexarlas.
# Los IDs de Olist son hashes hexadecimales de 32 caracteres.
VARCHAR_COLUMNS: dict[str, int] = {
    "customer_id": 64,
    "customer_unique_id": 64,
    "order_id": 64,
    "product_id": 64,
    "seller_id": 64,
    "review_id": 64,
    "product_category_name": 100,
    "product_category_name_english": 100,
}

# Índices (no únicos, para no fallar ante duplicados del dataset, p. ej. review_id) sobre las
# claves que usan las consultas de queries/*.sql y los totales de control del ETL.
TABLE_INDEXES: dict[str, tuple[tuple[str, ...], ...]] = {
    "customers": (("customer_id",), ("customer_unique_id",)),
    "orders": (("order_id",), ("customer_id",)),
    "order_items": (("order_id",), ("product_id",), ("seller_id",)),
    "order_payments": (("order_id",),),
    "order_reviews": (("order_id",),),
    "products": (("product_id",), ("product_category_name",)),
    "sellers": (("seller_id",),),
    "categoria_traduccion": (("product_category_name",),),
}


def parse_args() -> argparse.Namespace:
    """Interpreta los argumentos CLI del cargador."""
    parser = argparse.ArgumentParser(
        description="Carga los 9 archivos CSV de Olist (Kaggle) en la base MySQL configurada en .env."
    )
    parser.add_argument(
        "--kaggle-dir",
        type=Path,
        default=PROJECT_ROOT / "kaggle",
        help="Directorio que contiene los CSV descomprimidos de Kaggle (por defecto: ./kaggle).",
    )
    return parser.parse_args()


def sql_dtypes_for(df: pd.DataFrame) -> dict[str, TypeEngine]:
    """Tipos SQL explícitos para las columnas clave presentes en el DataFrame."""
    return {col: String(length) for col, length in VARCHAR_COLUMNS.items() if col in df.columns}


def index_statements(table_name: str) -> list[str]:
    """Sentencias CREATE INDEX para una tabla recién cargada (vacío si no tiene índices definidos)."""
    return [
        f"CREATE INDEX idx_{table_name}_{'_'.join(cols)} ON {table_name} ({', '.join(cols)})"
        for cols in TABLE_INDEXES.get(table_name, ())
    ]


def create_indexes(engine: Engine, table_name: str) -> None:
    """Crea los índices de la tabla (to_sql con replace la recrea sin ninguno)."""
    with engine.begin() as connection:
        for statement in index_statements(table_name):
            connection.execute(text(statement))


def load_csvs_to_mysql(kaggle_dir: Path) -> int:
    """Lee los 9 CSV, tipa fechas, carga tablas en MySQL y valida 99.441 pedidos."""
    if not kaggle_dir.exists():
        print(f"[ERROR] No existe el directorio de Kaggle: {kaggle_dir}", file=sys.stderr)
        return 1

    missing_files = [csv_name for csv_name in OLIST_TABLES if not (kaggle_dir / csv_name).exists()]
    if missing_files:
        print(
            f"[ERROR] Faltan archivos CSV obligatorios en {kaggle_dir}: {', '.join(missing_files)}",
            file=sys.stderr,
        )
        return 1

    try:
        config = get_config()
        engine = get_engine(config)
        test_connection(engine)
    except Exception as exc:
        print(f"[ERROR] No se pudo conectar a MySQL: {exc}", file=sys.stderr)
        return 2

    print(f"Conectado a MySQL ({config.host}:{config.port}/{config.database}). Iniciando carga...")
    for csv_name, table_name in OLIST_TABLES.items():
        csv_path = kaggle_dir / csv_name
        df = pd.read_csv(csv_path)
        for col in df.columns:
            if col.endswith(("_date", "_timestamp", "_at")):
                df[col] = pd.to_datetime(df[col], errors="coerce")
        df.to_sql(
            table_name,
            engine,
            if_exists="replace",
            index=False,
            chunksize=10000,
            dtype=sql_dtypes_for(df),
        )
        create_indexes(engine, table_name)
        print(f"  - {table_name:<22} -> {len(df):>9,} filas cargadas desde {csv_name}")

    with engine.connect() as connection:
        orders_count = int(connection.execute(text("SELECT COUNT(*) FROM orders")).scalar_one())

    print(f"Verificación final: SELECT COUNT(*) FROM orders = {orders_count:,}")
    if orders_count != EXPECTED_ORDERS_COUNT:
        print(
            f"[ADVERTENCIA] Se esperaban {EXPECTED_ORDERS_COUNT:,} pedidos en 'orders', "
            f"pero se encontraron {orders_count:,}.",
            file=sys.stderr,
        )
        return 3

    print("Carga completada correctamente.")
    return 0


if __name__ == "__main__":
    args = parse_args()
    raise SystemExit(load_csvs_to_mysql(args.kaggle_dir))
