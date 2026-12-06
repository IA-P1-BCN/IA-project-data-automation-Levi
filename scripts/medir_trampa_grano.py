"""Mide en MySQL la inflación que provoca un JOIN directo sin pre-agregar (trampa del grano).

Compara el total real de `order_payments` con la suma de `payment_value` tras cruzar `orders`
directamente con sus tablas de detalle 1:N. Uso (con MySQL local arrancado y `.env` configurado):

    .venv\\Scripts\\python.exe scripts/medir_trampa_grano.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy import text

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import get_engine  # noqa: E402

PAYMENT = "CAST(p.payment_value AS DECIMAL(14, 2))"

CONTROL_SQL = f"SELECT SUM({PAYMENT}) FROM order_payments p"

# JOIN ingenuos: cada pago se repite tantas veces como artículos (y reseñas) tenga su pedido
NAIVE_JOINS: dict[str, str] = {
    "orders × order_items × order_payments": f"""
        SELECT SUM({PAYMENT})
        FROM orders o
        JOIN order_items i ON i.order_id = o.order_id
        JOIN order_payments p ON p.order_id = o.order_id
    """,
    "orders × order_items × order_payments × order_reviews": f"""
        SELECT SUM({PAYMENT})
        FROM orders o
        JOIN order_items i ON i.order_id = o.order_id
        JOIN order_payments p ON p.order_id = o.order_id
        LEFT JOIN order_reviews r ON r.order_id = o.order_id
    """,
}


def _format_brl(value: float) -> str:
    """Formatea un importe en reales con separadores españoles."""
    return f"R$ {value:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def measure_grain_trap() -> list[tuple[str, float, float]]:
    """Devuelve (cruce, total inflado, % de inflación) frente al total real de pagos."""
    engine = get_engine()
    try:
        with engine.connect() as connection:
            control = float(connection.execute(text(CONTROL_SQL)).scalar() or 0.0)
            results = [("Control: SUM(order_payments.payment_value)", control, 0.0)]
            for label, sql in NAIVE_JOINS.items():
                inflated = float(connection.execute(text(sql)).scalar() or 0.0)
                results.append((label, inflated, (inflated / control - 1.0) * 100.0))
    finally:
        engine.dispose()
    return results


def main() -> int:
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if reconfigure is not None:
        reconfigure(encoding="utf-8")
    for label, total, pct in measure_grain_trap():
        suffix = "" if pct == 0.0 else f"  (+{pct:.2f} %)".replace(".", ",")
        print(f"{label:<55} {_format_brl(total):>20}{suffix}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
