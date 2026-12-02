"""Motor ETL para extraer, validar el grano y exportar los datasets de Olist."""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

from src.config import DatabaseConfig, get_config, get_engine

logger = logging.getLogger(__name__)


class GrainValidationError(RuntimeError):
    """Error lanzado cuando un dataset incumple su grano o cuadre financiero."""


@dataclass(frozen=True)
class DatasetSpec:
    """Especificación contractual de un dataset del pipeline Olist."""

    name: str
    sql_file: str
    output_file: str
    pk_col: str
    expected_columns: tuple[str, ...]
    datetime_cols: tuple[str, ...]
    int_cols: tuple[str, ...]
    float_cols: tuple[str, ...]


DATASET_SPECS: dict[str, DatasetSpec] = {
    "entregas_retrasos": DatasetSpec(
        name="entregas_retrasos",
        sql_file="entregas_retrasos.sql",
        output_file="entregas_retrasos.csv",
        pk_col="order_id",
        expected_columns=(
            "order_id",
            "customer_unique_id",
            "customer_city",
            "customer_state",
            "order_status",
            "order_purchase_timestamp",
            "anio_compra",
            "mes_compra",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
            "dias_entrega_real",
            "dias_entrega_estimada",
            "dias_retraso",
            "es_retraso",
            "num_items",
            "importe_productos",
            "importe_flete",
            "num_pagos",
            "total_pagado",
            "metodo_pago_principal",
            "max_cuotas",
            "num_reviews",
            "review_score_medio",
        ),
        datetime_cols=(
            "order_purchase_timestamp",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ),
        int_cols=("anio_compra", "es_retraso", "num_items", "num_pagos", "max_cuotas", "num_reviews"),
        float_cols=(
            "dias_entrega_real",
            "dias_entrega_estimada",
            "dias_retraso",
            "importe_productos",
            "importe_flete",
            "total_pagado",
            "review_score_medio",
        ),
    ),
    "clientes_actividad": DatasetSpec(
        name="clientes_actividad",
        sql_file="clientes_actividad.sql",
        output_file="clientes_actividad.csv",
        pk_col="customer_unique_id",
        expected_columns=(
            "customer_unique_id",
            "customer_city",
            "customer_state",
            "num_pedidos",
            "es_cliente_recurrente",
            "total_items",
            "gasto_total",
            "ticket_medio",
            "primera_compra",
            "ultima_compra",
            "anio_primera_compra",
            "dias_vida_cliente",
            "review_score_medio",
        ),
        datetime_cols=("primera_compra", "ultima_compra"),
        int_cols=("num_pedidos", "es_cliente_recurrente", "total_items", "anio_primera_compra", "dias_vida_cliente"),
        float_cols=("gasto_total", "ticket_medio", "review_score_medio"),
    ),
    "catalogo_productos": DatasetSpec(
        name="catalogo_productos",
        sql_file="catalogo_productos.sql",
        output_file="catalogo_productos.csv",
        pk_col="product_id",
        expected_columns=(
            "product_id",
            "categoria_pt",
            "categoria_en",
            "product_weight_g",
            "product_photos_qty",
            "unidades_vendidas",
            "num_pedidos",
            "ingresos_productos",
            "ingresos_flete",
            "ingresos_brutos",
            "precio_medio",
            "review_score_medio",
        ),
        datetime_cols=(),
        int_cols=("unidades_vendidas", "num_pedidos"),
        float_cols=(
            "product_weight_g",
            "product_photos_qty",
            "ingresos_productos",
            "ingresos_flete",
            "ingresos_brutos",
            "precio_medio",
            "review_score_medio",
        ),
    ),
    "vendedores": DatasetSpec(
        name="vendedores",
        sql_file="vendedores.sql",
        output_file="vendedores.csv",
        pk_col="seller_id",
        expected_columns=(
            "seller_id",
            "seller_city",
            "seller_state",
            "num_pedidos",
            "unidades_vendidas",
            "num_productos_distintos",
            "ingresos_productos",
            "ingresos_flete",
            "ingresos_totales",
            "precio_medio_item",
            "pct_entregas_retraso",
            "review_score_medio",
            "primera_venta",
            "ultima_venta",
        ),
        datetime_cols=("primera_venta", "ultima_venta"),
        int_cols=("num_pedidos", "unidades_vendidas", "num_productos_distintos"),
        float_cols=(
            "ingresos_productos",
            "ingresos_flete",
            "ingresos_totales",
            "precio_medio_item",
            "pct_entregas_retraso",
            "review_score_medio",
        ),
    ),
}


def load_sql_query(queries_dir: Path, sql_filename: str) -> str:
    """Lee una consulta SQL desde `queries_dir` validando su existencia."""
    sql_path = queries_dir / sql_filename
    if not sql_path.exists():
        raise FileNotFoundError(f"No se encontró la consulta SQL esperada: {sql_path}")
    query_text = sql_path.read_text(encoding="utf-8").strip()
    if not query_text:
        raise ValueError(f"La consulta SQL está vacía: {sql_path}")
    return query_text


def fetch_control_totals(connectable: Connection | Engine) -> dict[str, float | int]:
    """Obtiene totales de control directamente de las tablas fuente de MySQL.

    Acepta una `Connection` para leer dentro de la misma transacción que las consultas
    del ETL (snapshot consistente) o un `Engine` para una lectura independiente.
    """
    control_sql = text(
        """
        SELECT
            (SELECT COUNT(*) FROM orders) AS total_orders,
            (SELECT COALESCE(SUM(CAST(payment_value AS DECIMAL(14, 2))), 0.00) FROM order_payments) AS total_payments,
            (SELECT COUNT(*) FROM order_items) AS total_items,
            (SELECT COALESCE(SUM(CAST(price AS DECIMAL(14, 2))), 0.00) FROM order_items) AS total_items_price,
            (SELECT COUNT(DISTINCT customer_unique_id) FROM customers) AS total_customers_unique,
            (SELECT COUNT(*) FROM products) AS total_products,
            (SELECT COUNT(*) FROM sellers) AS total_sellers
        """
    )
    if isinstance(connectable, Engine):
        with connectable.connect() as connection:
            row = connection.execute(control_sql).mappings().one()
    else:
        row = connectable.execute(control_sql).mappings().one()

    return {
        "total_orders": int(row["total_orders"]),
        "total_payments": float(row["total_payments"]),
        "total_items": int(row["total_items"]),
        "total_items_price": float(row["total_items_price"]),
        "total_customers_unique": int(row["total_customers_unique"]),
        "total_products": int(row["total_products"]),
        "total_sellers": int(row["total_sellers"]),
    }


def transform_dataset(name: str, df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza tipos de fechas y columnas numéricas según el contrato del dataset."""
    if name not in DATASET_SPECS:
        raise KeyError(f"Dataset desconocido: {name!r}")
    spec = DATASET_SPECS[name]
    result = df.copy()

    for col in spec.datetime_cols:
        if col in result.columns:
            result[col] = pd.to_datetime(result[col], errors="coerce")

    for col in spec.int_cols:
        if col in result.columns:
            # Int64 (nullable) conserva los NULL: rellenarlos con 0 ocultaría datos ausentes
            # (p. ej. un año de compra inexistente exportado como 0).
            result[col] = pd.to_numeric(result[col], errors="coerce").round().astype("Int64")
            null_count = int(result[col].isna().sum())
            if null_count > 0:
                logger.warning("[%s] %d valores nulos o no numéricos en la columna entera '%s'.", name, null_count, col)

    for col in spec.float_cols:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors="coerce").astype("float64")

    ordered_cols = [col for col in spec.expected_columns if col in result.columns]
    extra_cols = [col for col in result.columns if col not in ordered_cols]
    return result[ordered_cols + extra_cols]


def validate_dataset_grain(
    name: str,
    df: pd.DataFrame,
    pk_col: str,
    expected_columns: list[str] | tuple[str, ...],
) -> dict[str, Any]:
    """Valida que el dataset no esté vacío, tenga su esquema completo y 0 duplicados en PK."""
    if df.empty:
        raise GrainValidationError(f"[{name}] El dataset está vacío; no cumple su grano ({pk_col}).")

    missing_cols = [col for col in expected_columns if col not in df.columns]
    if missing_cols:
        raise GrainValidationError(f"[{name}] Faltan columnas obligatorias en el contrato: {', '.join(missing_cols)}.")

    null_pks = int(df[pk_col].isna().sum())
    if null_pks > 0:
        raise GrainValidationError(f"[{name}] Se detectaron {null_pks} valores nulos en la clave de grano '{pk_col}'.")

    duplicate_pks = int(df[pk_col].duplicated().sum())
    if duplicate_pks > 0:
        raise GrainValidationError(
            f"[{name}] Trampa del grano detectada: {duplicate_pks} filas duplicadas en '{pk_col}'."
        )

    return {
        "rows": int(len(df)),
        "pk_col": pk_col,
        "null_pks": 0,
        "duplicate_pks": 0,
    }


def validate_financial_reconciliation(
    datasets: dict[str, pd.DataFrame],
    controls: dict[str, float | int],
    tolerance: float = 0.01,
) -> dict[str, dict[str, Any]]:
    """Verifica cuadres de cardinalidad, unidades y facturación frente a MySQL."""
    missing_datasets = [name for name in DATASET_SPECS if name not in datasets]
    if missing_datasets:
        raise GrainValidationError(f"Faltan datasets para la reconciliación financiera: {', '.join(missing_datasets)}.")

    report: dict[str, dict[str, Any]] = {}
    errors: list[str] = []

    total_orders = int(controls["total_orders"])
    total_payments = float(controls["total_payments"])
    total_items = int(controls["total_items"])
    total_items_price = float(controls["total_items_price"])
    total_customers_unique = int(controls["total_customers_unique"])
    total_products = int(controls["total_products"])
    total_sellers = int(controls["total_sellers"])

    # 1. entregas_retrasos (grano pedido)
    df_orders = datasets["entregas_retrasos"]
    orders_rows = int(len(df_orders))
    orders_paid = float(df_orders["total_pagado"].fillna(0.0).sum())
    orders_diff = abs(orders_paid - total_payments)
    if orders_rows != total_orders:
        errors.append(f"[entregas_retrasos] Cardinalidad distinta a MySQL orders: {orders_rows} vs {total_orders}.")
    if orders_diff > tolerance:
        errors.append(
            f"[entregas_retrasos] Descuadre de facturación frente a order_payments: "
            f"CSV={orders_paid:.2f} vs MySQL={total_payments:.2f} (dif={orders_diff:.2f})."
        )
    report["entregas_retrasos"] = {
        "rows": orders_rows,
        "expected_rows": total_orders,
        "metric": "total_pagado",
        "actual_sum": round(orders_paid, 2),
        "expected_sum": round(total_payments, 2),
        "diff": round(orders_diff, 4),
    }

    # 2. clientes_actividad (grano cliente único)
    df_clients = datasets["clientes_actividad"]
    clients_rows = int(len(df_clients))
    clients_orders_sum = int(df_clients["num_pedidos"].fillna(0).sum())
    clients_paid = float(df_clients["gasto_total"].fillna(0.0).sum())
    clients_diff = abs(clients_paid - total_payments)
    if clients_rows != total_customers_unique:
        errors.append(
            f"[clientes_actividad] Cardinalidad distinta a customer_unique_id únicos: "
            f"{clients_rows} vs {total_customers_unique}."
        )
    if clients_orders_sum != total_orders:
        errors.append(f"[clientes_actividad] SUM(num_pedidos)={clients_orders_sum} != orders={total_orders}.")
    if clients_diff > tolerance:
        errors.append(
            f"[clientes_actividad] Descuadre de gasto_total frente a order_payments: "
            f"CSV={clients_paid:.2f} vs MySQL={total_payments:.2f} (dif={clients_diff:.2f})."
        )
    report["clientes_actividad"] = {
        "rows": clients_rows,
        "expected_rows": total_customers_unique,
        "orders_sum": clients_orders_sum,
        "metric": "gasto_total",
        "actual_sum": round(clients_paid, 2),
        "expected_sum": round(total_payments, 2),
        "diff": round(clients_diff, 4),
    }

    # 3. catalogo_productos (grano producto)
    df_products = datasets["catalogo_productos"]
    products_rows = int(len(df_products))
    products_units = int(df_products["unidades_vendidas"].fillna(0).sum())
    products_rev = float(df_products["ingresos_productos"].fillna(0.0).sum())
    products_diff = abs(products_rev - total_items_price)
    if products_rows != total_products:
        errors.append(f"[catalogo_productos] Cardinalidad distinta a products: {products_rows} vs {total_products}.")
    if products_units != total_items:
        errors.append(f"[catalogo_productos] SUM(unidades_vendidas)={products_units} != order_items={total_items}.")
    if products_diff > tolerance:
        errors.append(
            f"[catalogo_productos] Descuadre de ingresos_productos frente a order_items.price: "
            f"CSV={products_rev:.2f} vs MySQL={total_items_price:.2f} (dif={products_diff:.2f})."
        )
    report["catalogo_productos"] = {
        "rows": products_rows,
        "expected_rows": total_products,
        "units_sum": products_units,
        "expected_units": total_items,
        "metric": "ingresos_productos",
        "actual_sum": round(products_rev, 2),
        "expected_sum": round(total_items_price, 2),
        "diff": round(products_diff, 4),
    }

    # 4. vendedores (grano vendedor)
    df_sellers = datasets["vendedores"]
    sellers_rows = int(len(df_sellers))
    sellers_units = int(df_sellers["unidades_vendidas"].fillna(0).sum())
    sellers_rev = float(df_sellers["ingresos_productos"].fillna(0.0).sum())
    sellers_diff = abs(sellers_rev - total_items_price)
    if sellers_rows != total_sellers:
        errors.append(f"[vendedores] Cardinalidad distinta a sellers: {sellers_rows} vs {total_sellers}.")
    if sellers_units != total_items:
        errors.append(f"[vendedores] SUM(unidades_vendidas)={sellers_units} != order_items={total_items}.")
    if sellers_diff > tolerance:
        errors.append(
            f"[vendedores] Descuadre de ingresos_productos frente a order_items.price: "
            f"CSV={sellers_rev:.2f} vs MySQL={total_items_price:.2f} (dif={sellers_diff:.2f})."
        )
    report["vendedores"] = {
        "rows": sellers_rows,
        "expected_rows": total_sellers,
        "units_sum": sellers_units,
        "expected_units": total_items,
        "metric": "ingresos_productos",
        "actual_sum": round(sellers_rev, 2),
        "expected_sum": round(total_items_price, 2),
        "diff": round(sellers_diff, 4),
    }

    if errors:
        raise GrainValidationError("Falló la validación de reconciliación:\n - " + "\n - ".join(errors))

    return report


def export_datasets_atomically(datasets: dict[str, pd.DataFrame], output_dir: Path) -> dict[str, Path]:
    """Escribe los CSV en temporales y los promueve como conjunto: o se actualizan todos o ninguno.

    Cada `os.replace` es atómico por archivo; para que el conjunto también lo sea, los CSV
    anteriores se respaldan en `.bak` y, si falla cualquier promoción, se restauran todos.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    staged_files: list[tuple[Path, Path]] = []
    backups: list[tuple[Path, Path]] = []
    promoted: list[Path] = []
    exported_paths: dict[str, Path] = {}

    try:
        for name, df in datasets.items():
            spec = DATASET_SPECS[name]
            final_path = output_dir / spec.output_file
            tmp_path = output_dir / f".{spec.output_file}.tmp"
            staged_files.append((tmp_path, final_path))
            df.to_csv(tmp_path, index=False, encoding="utf-8")
            exported_paths[name] = final_path

        for tmp_path, final_path in staged_files:
            if final_path.exists():
                backup_path = final_path.with_name(f".{final_path.name}.bak")
                os.replace(final_path, backup_path)
                backups.append((backup_path, final_path))
            os.replace(tmp_path, final_path)
            promoted.append(final_path)
    except Exception:
        # Rollback: retirar lo promovido, restaurar las versiones anteriores y limpiar temporales
        for final_path in promoted:
            final_path.unlink(missing_ok=True)
        for backup_path, final_path in backups:
            os.replace(backup_path, final_path)
        for tmp_path, _ in staged_files:
            tmp_path.unlink(missing_ok=True)
        raise

    for backup_path, _ in backups:
        backup_path.unlink(missing_ok=True)

    return exported_paths


def run_etl(
    config: DatabaseConfig | None = None,
    engine: Engine | None = None,
    tolerance: float = 0.01,
) -> dict[str, Any]:
    """Ejecuta el pipeline completo: extracción, transformación, validación y exportación."""
    start_time = time.perf_counter()
    cfg = config or get_config()
    db_engine = engine or get_engine(cfg)

    # Se leen todas las consultas antes de conectar: un .sql ausente falla sin tocar MySQL
    queries = {name: load_sql_query(cfg.queries_dir, spec.sql_file) for name, spec in DATASET_SPECS.items()}

    datasets: dict[str, pd.DataFrame] = {}
    grain_report: dict[str, dict[str, Any]] = {}
    raw_frames: dict[str, pd.DataFrame] = {}

    # Totales de control y las 4 consultas en UNA transacción REPEATABLE READ: InnoDB fija el
    # snapshot en la primera lectura, así que una carga concurrente no provoca falsos descuadres.
    with db_engine.connect() as connection:
        connection = connection.execution_options(isolation_level="REPEATABLE READ")
        with connection.begin():
            logger.info("Extrayendo totales de control desde MySQL (%s)...", cfg.database)
            controls = fetch_control_totals(connection)

            for name, spec in DATASET_SPECS.items():
                logger.info("Ejecutando consulta %s...", spec.sql_file)
                raw_frames[name] = pd.read_sql_query(text(queries[name]), connection)

    for name, spec in DATASET_SPECS.items():
        transformed_df = transform_dataset(name, raw_frames[name])
        grain_report[name] = validate_dataset_grain(
            name=name,
            df=transformed_df,
            pk_col=spec.pk_col,
            expected_columns=spec.expected_columns,
        )
        datasets[name] = transformed_df

    logger.info("Validando reconciliación financiera y de cardinalidad contra MySQL...")
    reconciliation_report = validate_financial_reconciliation(
        datasets=datasets,
        controls=controls,
        tolerance=tolerance,
    )

    logger.info("Exportando CSV de forma atómica en %s...", cfg.output_dir)
    exported_paths = export_datasets_atomically(datasets=datasets, output_dir=cfg.output_dir)

    duration_seconds = round(time.perf_counter() - start_time, 2)
    return {
        "duration_seconds": duration_seconds,
        "controls": controls,
        "grain": grain_report,
        "reconciliation": reconciliation_report,
        "exported_paths": {name: str(path) for name, path in exported_paths.items()},
    }
