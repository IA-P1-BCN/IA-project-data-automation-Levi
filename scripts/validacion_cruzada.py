"""Validación final cruzada 1:1: MySQL (SQL de control independiente) vs `output/*.csv` vs Dashboard.

Cada cifra se obtiene por tres vías independientes:

1. **MySQL:** consultas de control escritas aquí, directamente sobre las tablas fuente (sin `queries/*.sql`).
2. **CSV:** agregación con pandas de los 4 archivos de `output/`.
3. **Dashboard:** valores que muestra `dashboard/app.py` sin filtros, leídos con `streamlit.testing` (AppTest).

Uso (con MySQL local arrancado, `.env` configurado y `python main.py` ejecutado):

    .venv\\Scripts\\python.exe scripts/validacion_cruzada.py

Devuelve 0 si todas las comprobaciones cuadran y 1 en caso contrario.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from sqlalchemy import text

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import get_config, get_engine  # noqa: E402

TOLERANCE_BRL = 0.01
NON_BILLABLE = "('canceled', 'unavailable')"

# Totales de control calculados solo con las tablas fuente de MySQL
MYSQL_CONTROLS: dict[str, str] = {
    "pedidos": "SELECT COUNT(*) FROM orders",
    "total_pagado": "SELECT SUM(CAST(payment_value AS DECIMAL(14, 2))) FROM order_payments",
    "pedidos_facturables": f"SELECT COUNT(*) FROM orders WHERE order_status NOT IN {NON_BILLABLE}",
    "facturacion_neta": f"""
        SELECT SUM(CAST(p.payment_value AS DECIMAL(14, 2)))
        FROM order_payments p
        JOIN orders o ON o.order_id = p.order_id
        WHERE o.order_status NOT IN {NON_BILLABLE}
    """,
    "entregados_con_fechas": """
        SELECT COUNT(*) FROM orders
        WHERE order_status = 'delivered'
          AND order_delivered_customer_date IS NOT NULL
          AND order_estimated_delivery_date IS NOT NULL
    """,
    "entregados_con_retraso": """
        SELECT COUNT(*) FROM orders
        WHERE order_status = 'delivered'
          AND order_delivered_customer_date IS NOT NULL
          AND order_estimated_delivery_date IS NOT NULL
          AND DATE(order_delivered_customer_date) > DATE(order_estimated_delivery_date)
    """,
    "num_resenas": "SELECT COUNT(*) FROM order_reviews r JOIN orders o ON o.order_id = r.order_id",
    "resena_media": "SELECT AVG(r.review_score) FROM order_reviews r JOIN orders o ON o.order_id = r.order_id",
    "clientes_unicos": "SELECT COUNT(DISTINCT customer_unique_id) FROM customers",
    "clientes_recurrentes": f"""
        SELECT COUNT(*) FROM (
            SELECT c.customer_unique_id
            FROM orders o
            JOIN customers c ON c.customer_id = o.customer_id
            WHERE o.order_status NOT IN {NON_BILLABLE}
            GROUP BY c.customer_unique_id
            HAVING COUNT(*) > 1
        ) AS recurrentes
    """,
    "productos": "SELECT COUNT(*) FROM products",
    "vendedores": "SELECT COUNT(*) FROM sellers",
    "unidades_vendidas": "SELECT COUNT(*) FROM order_items",
    "ingresos_productos": "SELECT SUM(CAST(price AS DECIMAL(14, 2))) FROM order_items",
    "ingresos_flete": "SELECT SUM(CAST(freight_value AS DECIMAL(14, 2))) FROM order_items",
}


@dataclass
class Check:
    """Una comprobación 1:1 entre fuentes."""

    nombre: str
    mysql: float
    csv: float
    dashboard: str | None = None
    esperado_dashboard: str | None = None
    tolerancia: float = 0.0

    @property
    def ok(self) -> bool:
        cuadra_csv = abs(self.mysql - self.csv) <= self.tolerancia + 1e-9
        cuadra_dash = self.dashboard is None or self.dashboard == self.esperado_dashboard
        return cuadra_csv and cuadra_dash


def fetch_mysql_controls() -> dict[str, float]:
    """Ejecuta las consultas de control en una única conexión de solo lectura."""
    engine = get_engine()
    try:
        with engine.connect() as connection:
            return {name: float(connection.execute(text(sql)).scalar() or 0.0) for name, sql in MYSQL_CONTROLS.items()}
    finally:
        engine.dispose()


def load_csvs(output_dir: Path) -> dict[str, pd.DataFrame]:
    """Carga los 4 CSV del ETL."""
    names = ("entregas_retrasos", "clientes_actividad", "catalogo_productos", "vendedores")
    return {name: pd.read_csv(output_dir / f"{name}.csv") for name in names}


def read_dashboard_metrics(output_dir: Path) -> dict[str, str]:
    """Renderiza el dashboard sin filtros y devuelve {etiqueta: valor} de todos sus `st.metric`."""
    from streamlit.testing.v1 import AppTest

    previous = os.environ.get("OUTPUT_DIR")
    os.environ["OUTPUT_DIR"] = str(output_dir)
    try:
        app = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "app.py"), default_timeout=120)
        app.run()
        if app.exception:
            raise RuntimeError(f"El dashboard lanzó una excepción: {app.exception}")
        return {metric.label: metric.value for metric in app.metric}
    finally:
        if previous is None:
            os.environ.pop("OUTPUT_DIR", None)
        else:
            os.environ["OUTPUT_DIR"] = previous


def build_checks(sql: dict[str, float], csv: dict[str, pd.DataFrame], dash: dict[str, str]) -> list[Check]:
    """Construye las comprobaciones MySQL = CSV (= Dashboard cuando el dashboard muestra la cifra)."""
    from dashboard.app import format_brl, format_int, format_pct, format_score

    orders = csv["entregas_retrasos"]
    clients = csv["clientes_actividad"]
    products = csv["catalogo_productos"]
    sellers = csv["vendedores"]

    billable = ~orders["order_status"].isin(["canceled", "unavailable"])
    delivered = (
        (orders["order_status"] == "delivered")
        & orders["order_delivered_customer_date"].notna()
        & orders["order_estimated_delivery_date"].notna()
    )
    reviews_weight = orders["num_reviews"].fillna(0)
    reviewed = orders["review_score_medio"].notna() & (reviews_weight > 0)

    csv_facturacion = float(orders.loc[billable, "total_pagado"].sum())
    csv_facturables = int(billable.sum())
    csv_retraso = int((orders.loc[delivered, "es_retraso"] == 1).sum())
    csv_entregados = int(delivered.sum())
    csv_resena = float(
        (orders.loc[reviewed, "review_score_medio"] * reviews_weight[reviewed]).sum() / reviews_weight[reviewed].sum()
    )

    sql_aov = sql["facturacion_neta"] / sql["pedidos_facturables"]
    sql_pct_retraso = sql["entregados_con_retraso"] / sql["entregados_con_fechas"] * 100.0
    sql_recurrencia = sql["clientes_recurrentes"] / sql["clientes_unicos"] * 100.0
    sql_gasto_medio = sql["total_pagado"] / sql["clientes_unicos"]

    return [
        # entregas_retrasos.csv (grano pedido)
        Check(
            "Pedidos (filas de entregas_retrasos)",
            sql["pedidos"],
            len(orders),
            dash.get("Total de pedidos"),
            format_int(int(sql["pedidos"])),
        ),
        Check("Duplicados en order_id", 0, int(orders["order_id"].duplicated().sum())),
        Check(
            "Total pagado (order_payments)",
            sql["total_pagado"],
            float(orders["total_pagado"].sum()),
            tolerancia=TOLERANCE_BRL,
        ),
        # KPIs del dashboard
        Check(
            "Facturación neta (sin canceled/unavailable)",
            sql["facturacion_neta"],
            csv_facturacion,
            dash.get("Facturación total"),
            format_brl(sql["facturacion_neta"]),
            TOLERANCE_BRL,
        ),
        Check(
            "Ticket medio (AOV)",
            sql_aov,
            csv_facturacion / csv_facturables,
            dash.get("Ticket medio (AOV)"),
            format_brl(sql_aov),
            TOLERANCE_BRL,
        ),
        Check("Entregados con fechas completas", sql["entregados_con_fechas"], csv_entregados),
        Check("Entregados con retraso (fecha de calendario)", sql["entregados_con_retraso"], csv_retraso),
        Check(
            "% entregas con retraso",
            sql_pct_retraso,
            csv_retraso / csv_entregados * 100.0,
            dash.get("% Entregas con retraso"),
            format_pct(sql_pct_retraso),
            1e-9,
        ),
        Check("Reseñas de pedidos", sql["num_resenas"], float(reviews_weight.sum())),
        # entregas_retrasos.sql redondea la media por pedido a 2 decimales (ROUND(AVG(review_score), 2)):
        # la ponderada del CSV difiere ~2e-5 de AVG global; se tolera media unidad del valor mostrado (0,005).
        Check(
            "Reseña media ponderada",
            sql["resena_media"],
            csv_resena,
            dash.get("Reseña media"),
            format_score(sql["resena_media"]),
            0.005,
        ),
        # clientes_actividad.csv (grano cliente único)
        Check(
            "Clientes únicos",
            sql["clientes_unicos"],
            len(clients),
            dash.get("Clientes únicos"),
            format_int(int(sql["clientes_unicos"])),
        ),
        Check("SUM(num_pedidos) = pedidos", sql["pedidos"], float(clients["num_pedidos"].sum())),
        Check(
            "Gasto total = order_payments",
            sql["total_pagado"],
            float(clients["gasto_total"].sum()),
            tolerancia=TOLERANCE_BRL,
        ),
        Check(
            "Clientes recurrentes (≥2 pedidos válidos)",
            sql["clientes_recurrentes"],
            float(clients["es_cliente_recurrente"].sum()),
        ),
        Check(
            "Tasa de recurrencia (%)",
            sql_recurrencia,
            clients["es_cliente_recurrente"].mean() * 100.0,
            dash.get("Tasa de recurrencia"),
            format_pct(sql_recurrencia),
            1e-9,
        ),
        Check(
            "Gasto medio acumulado por cliente",
            sql_gasto_medio,
            float(clients["gasto_total"].mean()),
            dash.get("Gasto medio acumulado"),
            format_brl(sql_gasto_medio),
            TOLERANCE_BRL,
        ),
        # catalogo_productos.csv (grano producto)
        Check("Productos", sql["productos"], len(products)),
        Check("Unidades vendidas (catálogo)", sql["unidades_vendidas"], float(products["unidades_vendidas"].sum())),
        Check(
            "Ingresos de producto (catálogo)",
            sql["ingresos_productos"],
            float(products["ingresos_productos"].sum()),
            tolerancia=TOLERANCE_BRL,
        ),
        Check(
            "Ingresos de flete (catálogo)",
            sql["ingresos_flete"],
            float(products["ingresos_flete"].sum()),
            tolerancia=TOLERANCE_BRL,
        ),
        # vendedores.csv (grano vendedor)
        Check("Vendedores", sql["vendedores"], len(sellers)),
        Check("Unidades vendidas (vendedores)", sql["unidades_vendidas"], float(sellers["unidades_vendidas"].sum())),
        Check(
            "Ingresos de producto (vendedores)",
            sql["ingresos_productos"],
            float(sellers["ingresos_productos"].sum()),
            tolerancia=TOLERANCE_BRL,
        ),
    ]


def _fmt(value: float) -> str:
    text_value = f"{value:,.4f}".rstrip("0").rstrip(".")
    return text_value.replace(",", "_").replace(".", ",").replace("_", ".")


def main() -> int:
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if reconfigure is not None:
        reconfigure(encoding="utf-8")

    output_dir = get_config().output_dir
    checks = build_checks(fetch_mysql_controls(), load_csvs(output_dir), read_dashboard_metrics(output_dir))

    print(f"{'Comprobación':<46} | {'MySQL':>16} | {'CSV':>16} | {'Dashboard':>18} | Estado")
    print("-" * 112)
    for check in checks:
        dashboard = check.dashboard if check.dashboard is not None else "—"
        estado = "OK" if check.ok else "FALLO"
        print(f"{check.nombre:<46} | {_fmt(check.mysql):>16} | {_fmt(check.csv):>16} | {dashboard:>18} | {estado}")

    failed = [check.nombre for check in checks if not check.ok]
    print()
    if failed:
        print(f"{len(failed)} comprobación(es) no cuadran: {', '.join(failed)}")
        return 1
    print(f"Validación cruzada superada: {len(checks)}/{len(checks)} comprobaciones MySQL = CSV = Dashboard.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
