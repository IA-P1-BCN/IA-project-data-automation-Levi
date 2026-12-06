"""Suite de pruebas QA end-to-end para contratos SQL, grano del ETL y Dashboard."""

from __future__ import annotations

import base64
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import plotly.io as plotly_io
import streamlit as st
from streamlit.testing.v1 import AppTest

from main import main as cli_main
from src.config import DatabaseConfig, get_config
from src.olist_ETL import (
    DATASET_SPECS,
    GrainValidationError,
    export_datasets_atomically,
    run_etl,
    transform_dataset,
    validate_dataset_grain,
    validate_financial_reconciliation,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _strip_sql_comments(sql_text: str) -> str:
    """Elimina comentarios de línea '--' para validar referencias reales a tablas."""
    return "\n".join(line for line in sql_text.splitlines() if not line.lstrip().startswith("--"))


def _decode_plotly_array(values: object) -> list[float]:
    """Decodifica arrays de Plotly serializados como {'dtype', 'bdata'} (base64) o listas planas."""
    if isinstance(values, dict) and "bdata" in values:
        return np.frombuffer(base64.b64decode(values["bdata"]), dtype=values["dtype"]).tolist()
    return list(values)  # type: ignore[arg-type]


def _build_synthetic_datasets() -> tuple[dict[str, pd.DataFrame], dict[str, float | int]]:
    """Genera 4 datasets consistentes que simulan pedidos multi-ítem, multi-pago y multi-reseña."""
    controls: dict[str, float | int] = {
        "total_orders": 3,
        "total_payments": 480.00,
        "total_items": 4,
        "total_items_price": 430.00,
        "total_customers_unique": 2,
        "total_products": 3,
        "total_sellers": 2,
    }

    entregas = pd.DataFrame(
        [
            {
                "order_id": "ord-1",
                "customer_unique_id": "cust-u-1",
                "customer_city": "sao paulo",
                "customer_state": "SP",
                "order_status": "delivered",
                "order_purchase_timestamp": "2018-03-10 10:00:00",
                "anio_compra": 2018,
                "mes_compra": "2018-03",
                "order_delivered_customer_date": "2018-03-18 12:00:00",
                "order_estimated_delivery_date": "2018-03-20 00:00:00",
                "dias_entrega_real": 8.08,
                "dias_entrega_estimada": 9.58,
                "dias_retraso": -2.0,
                "es_retraso": 0,
                "num_items": 2,
                "importe_productos": 150.00,
                "importe_flete": 20.00,
                "num_pagos": 2,
                "total_pagado": 170.00,
                "metodo_pago_principal": "credit_card",
                "max_cuotas": 3,
                "num_reviews": 2,
                "review_score_medio": 4.5,
            },
            {
                "order_id": "ord-2",
                "customer_unique_id": "cust-u-2",
                "customer_city": "rio de janeiro",
                "customer_state": "RJ",
                "order_status": "delivered",
                "order_purchase_timestamp": "2018-04-05 14:00:00",
                "anio_compra": 2018,
                "mes_compra": "2018-04",
                "order_delivered_customer_date": "2018-04-22 09:00:00",
                "order_estimated_delivery_date": "2018-04-18 00:00:00",
                "dias_entrega_real": 16.79,
                "dias_entrega_estimada": 12.42,
                "dias_retraso": 4.0,
                "es_retraso": 1,
                "num_items": 1,
                "importe_productos": 200.00,
                "importe_flete": 20.00,
                "num_pagos": 1,
                "total_pagado": 220.00,
                "metodo_pago_principal": "boleto",
                "max_cuotas": 1,
                "num_reviews": 1,
                "review_score_medio": 3.0,
            },
            {
                "order_id": "ord-3",
                "customer_unique_id": "cust-u-1",
                "customer_city": "campinas",
                "customer_state": "SP",
                "order_status": "canceled",
                "order_purchase_timestamp": "2018-05-01 09:00:00",
                "anio_compra": 2018,
                "mes_compra": "2018-05",
                "order_delivered_customer_date": None,
                "order_estimated_delivery_date": "2018-05-15 00:00:00",
                "dias_entrega_real": None,
                "dias_entrega_estimada": 13.63,
                "dias_retraso": None,
                "es_retraso": 0,
                "num_items": 1,
                "importe_productos": 80.00,
                "importe_flete": 10.00,
                "num_pagos": 1,
                "total_pagado": 90.00,
                "metodo_pago_principal": "credit_card",
                "max_cuotas": 2,
                "num_reviews": 1,
                "review_score_medio": 2.0,
            },
        ]
    )

    clientes = pd.DataFrame(
        [
            {
                "customer_unique_id": "cust-u-1",
                "customer_city": "campinas",
                "customer_state": "SP",
                "num_pedidos": 2,
                # 1 pedido entregado + 1 cancelado: el cancelado no cuenta como recompra
                "es_cliente_recurrente": 0,
                "total_items": 3,
                "gasto_total": 260.00,
                "ticket_medio": 130.00,
                "primera_compra": "2018-03-10 10:00:00",
                "ultima_compra": "2018-05-01 09:00:00",
                "anio_primera_compra": 2018,
                "dias_vida_cliente": 52,
                "review_score_medio": 3.25,
            },
            {
                "customer_unique_id": "cust-u-2",
                "customer_city": "rio de janeiro",
                "customer_state": "RJ",
                "num_pedidos": 1,
                "es_cliente_recurrente": 0,
                "total_items": 1,
                "gasto_total": 220.00,
                "ticket_medio": 220.00,
                "primera_compra": "2018-04-05 14:00:00",
                "ultima_compra": "2018-04-05 14:00:00",
                "anio_primera_compra": 2018,
                "dias_vida_cliente": 0,
                "review_score_medio": 3.0,
            },
        ]
    )

    productos = pd.DataFrame(
        [
            {
                "product_id": "prod-1",
                "categoria_pt": "informatica_acessorios",
                "categoria_en": "computers_accessories",
                "product_weight_g": 450.0,
                "product_photos_qty": 2.0,
                "unidades_vendidas": 2,
                "num_pedidos": 2,
                "ingresos_productos": 180.00,
                "ingresos_flete": 20.00,
                "ingresos_brutos": 200.00,
                "precio_medio": 90.00,
                "review_score_medio": 3.25,
            },
            {
                "product_id": "prod-2",
                "categoria_pt": "cama_mesa_banho",
                "categoria_en": "bed_bath_table",
                "product_weight_g": 800.0,
                "product_photos_qty": 1.0,
                "unidades_vendidas": 1,
                "num_pedidos": 1,
                "ingresos_productos": 50.00,
                "ingresos_flete": 10.00,
                "ingresos_brutos": 60.00,
                "precio_medio": 50.00,
                "review_score_medio": 4.5,
            },
            {
                "product_id": "prod-3",
                "categoria_pt": "esporte_lazer",
                "categoria_en": "sports_leisure",
                "product_weight_g": 1200.0,
                "product_photos_qty": 3.0,
                "unidades_vendidas": 1,
                "num_pedidos": 1,
                "ingresos_productos": 200.00,
                "ingresos_flete": 20.00,
                "ingresos_brutos": 220.00,
                "precio_medio": 200.00,
                "review_score_medio": 3.0,
            },
        ]
    )

    vendedores = pd.DataFrame(
        [
            {
                "seller_id": "sell-1",
                "seller_city": "sao paulo",
                "seller_state": "SP",
                "num_pedidos": 2,
                "unidades_vendidas": 3,
                "num_productos_distintos": 2,
                "ingresos_productos": 230.00,
                "ingresos_flete": 30.00,
                "ingresos_totales": 260.00,
                "precio_medio_item": 76.67,
                "pct_entregas_retraso": 0.0,
                "review_score_medio": 3.25,
                "primera_venta": "2018-03-10 10:00:00",
                "ultima_venta": "2018-05-01 09:00:00",
            },
            {
                "seller_id": "sell-2",
                "seller_city": "curitiba",
                "seller_state": "PR",
                "num_pedidos": 1,
                "unidades_vendidas": 1,
                "num_productos_distintos": 1,
                "ingresos_productos": 200.00,
                "ingresos_flete": 20.00,
                "ingresos_totales": 220.00,
                "precio_medio_item": 200.00,
                "pct_entregas_retraso": 100.0,
                "review_score_medio": 3.0,
                "primera_venta": "2018-04-05 14:00:00",
                "ultima_venta": "2018-04-05 14:00:00",
            },
        ]
    )

    raw_datasets = {
        "entregas_retrasos": entregas,
        "clientes_actividad": clientes,
        "catalogo_productos": productos,
        "vendedores": vendedores,
    }
    transformed = {name: transform_dataset(name, df) for name, df in raw_datasets.items()}
    return transformed, controls


class TestSqlContracts(unittest.TestCase):
    """Valida que las 4 consultas SQL respeten los contratos y CTEs sin trampa del grano."""

    def test_sql_files_use_ctes_and_match_contract_columns(self) -> None:
        queries_dir = PROJECT_ROOT / "queries"
        for name, spec in DATASET_SPECS.items():
            sql_path = queries_dir / spec.sql_file
            self.assertTrue(sql_path.exists(), f"Falta archivo SQL: {sql_path}")
            raw_sql = sql_path.read_text(encoding="utf-8")
            executable_sql = _strip_sql_comments(raw_sql)

            self.assertRegex(executable_sql, r"(?i)\bWITH\b", f"{spec.sql_file} debe usar CTEs")
            for col in spec.expected_columns:
                self.assertIn(col, executable_sql, f"Falta columna '{col}' en {spec.sql_file}")

            if name in ("catalogo_productos", "vendedores"):
                self.assertIsNone(
                    re.search(r"(?i)\border_payments\b", executable_sql),
                    f"{spec.sql_file} NO debe cruzar con order_payments",
                )

    def test_delay_compares_calendar_dates_and_recurrence_ignores_canceled_orders(self) -> None:
        def sql(name: str) -> str:
            return _strip_sql_comments((PROJECT_ROOT / "queries" / name).read_text(encoding="utf-8"))

        # La fecha estimada es 00:00:00: comparar DATETIME marcaría como tardía una entrega el mismo día
        date_cmp = r"DATE\(o\.order_delivered_customer_date\)\s*>\s*DATE\(o\.order_estimated_delivery_date\)"
        for sql_file in ("entregas_retrasos.sql", "vendedores.sql"):
            executable_sql = sql(sql_file)
            self.assertRegex(executable_sql, date_cmp, f"{sql_file} debe comparar fechas de calendario")
            self.assertNotRegex(
                executable_sql,
                r"(?<!DATE\()o\.order_delivered_customer_date\s*>\s*o\.order_estimated_delivery_date",
                f"{sql_file} no debe comparar DATETIME completos",
            )

        entregas_sql = sql("entregas_retrasos.sql")
        self.assertRegex(
            entregas_sql, r"DATEDIFF\(o\.order_delivered_customer_date, o\.order_estimated_delivery_date\)"
        )

        clientes_sql = sql("clientes_actividad.sql")
        self.assertRegex(clientes_sql, r"IN \('canceled', 'unavailable'\)")
        self.assertRegex(clientes_sql, r"SUM\(es_pedido_valido\) > 1")


class TestConfigSecurity(unittest.TestCase):
    """Verifica validación de entorno y protección de credenciales en logs/repr."""

    def test_missing_env_raises_clear_error_and_password_hidden_in_repr(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            empty_env = Path(tmp_dir) / ".env"
            empty_env.write_text("", encoding="utf-8")
            cleaned_env = {k: v for k, v in os.environ.items() if not k.startswith("DB_")}
            with patch.dict(os.environ, cleaned_env, clear=True):
                with self.assertRaises(ValueError) as ctx:
                    get_config(env_path=empty_env)
                self.assertIn(".env.example", str(ctx.exception))

        cfg = DatabaseConfig(
            host="localhost",
            port=3306,
            user="root",
            password="super_secret_password",
            database="olist",
            output_dir=PROJECT_ROOT / "output",
            queries_dir=PROJECT_ROOT / "queries",
        )
        self.assertNotIn("super_secret_password", repr(cfg))


class TestGrainAndReconciliation(unittest.TestCase):
    """Comprueba validación automática del grano, trampa del 26% y exportación atómica."""

    def test_valid_datasets_pass_grain_and_reconciliation(self) -> None:
        datasets, controls = _build_synthetic_datasets()
        for name, spec in DATASET_SPECS.items():
            grain_res = validate_dataset_grain(name, datasets[name], spec.pk_col, spec.expected_columns)
            self.assertEqual(grain_res["duplicate_pks"], 0)

        rec = validate_financial_reconciliation(datasets, controls)
        self.assertEqual(rec["entregas_retrasos"]["diff"], 0.0)
        self.assertEqual(rec["clientes_actividad"]["diff"], 0.0)
        self.assertEqual(rec["catalogo_productos"]["diff"], 0.0)
        self.assertEqual(rec["vendedores"]["diff"], 0.0)

    def test_grain_trap_duplicate_pk_raises_error(self) -> None:
        datasets, _ = _build_synthetic_datasets()
        dup_orders = pd.concat(
            [datasets["entregas_retrasos"], datasets["entregas_retrasos"].iloc[[0]]],
            ignore_index=True,
        )
        with self.assertRaises(GrainValidationError):
            validate_dataset_grain(
                "entregas_retrasos",
                dup_orders,
                "order_id",
                DATASET_SPECS["entregas_retrasos"].expected_columns,
            )

    def test_grain_trap_revenue_inflation_raises_error_and_protects_output(self) -> None:
        datasets, controls = _build_synthetic_datasets()
        # Simula inflación ~26% por JOIN sin pre-agregación
        datasets["entregas_retrasos"].loc[0, "total_pagado"] = (
            datasets["entregas_retrasos"].loc[0, "total_pagado"] + 124.80
        )
        with self.assertRaises(GrainValidationError):
            validate_financial_reconciliation(datasets, controls)

        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir)
            cfg = DatabaseConfig(
                host="localhost",
                port=3306,
                user="root",
                password="pwd",
                database="olist",
                output_dir=output_dir,
                queries_dir=PROJECT_ROOT / "queries",
            )
            fake_engine = MagicMock()
            fake_engine.connect.return_value.__enter__.return_value = MagicMock()

            inflated_raw = _build_synthetic_datasets()[0]
            inflated_raw["entregas_retrasos"].loc[0, "total_pagado"] += 124.80
            ordered_frames = [inflated_raw[name] for name in DATASET_SPECS]

            with (
                patch("src.olist_ETL.fetch_control_totals", return_value=controls),
                patch("src.olist_ETL.pd.read_sql_query", side_effect=ordered_frames),
            ):
                with self.assertRaises(GrainValidationError):
                    run_etl(config=cfg, engine=fake_engine)

            self.assertEqual(list(output_dir.glob("*.csv")), [])

    def test_transform_keeps_null_integers_instead_of_filling_with_zero(self) -> None:
        datasets, _ = _build_synthetic_datasets()
        raw = datasets["entregas_retrasos"].copy()
        raw["anio_compra"] = raw["anio_compra"].astype("object")
        raw.loc[0, "anio_compra"] = None

        with self.assertLogs("src.olist_ETL", level="WARNING") as logs:
            transformed = transform_dataset("entregas_retrasos", raw)

        self.assertTrue(pd.isna(transformed.loc[0, "anio_compra"]))
        self.assertEqual(str(transformed["anio_compra"].dtype), "Int64")
        self.assertIn("anio_compra", "\n".join(logs.output))

    def test_export_rolls_back_all_csvs_when_a_promotion_fails(self) -> None:
        datasets, _ = _build_synthetic_datasets()
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir)
            export_datasets_atomically(datasets, output_dir)
            previous = {p.name: p.read_bytes() for p in output_dir.glob("*.csv")}

            changed = {name: df.iloc[:1] for name, df in datasets.items()}
            real_replace = os.replace
            promotions = {"count": 0}

            def failing_replace(src, dst):
                # Falla al promover el segundo CSV (.tmp -> final), tras haber promovido el primero
                if str(src).endswith(".tmp"):
                    promotions["count"] += 1
                    if promotions["count"] == 2:
                        raise OSError("disco lleno simulado")
                return real_replace(src, dst)

            with patch("src.olist_ETL.os.replace", side_effect=failing_replace):
                with self.assertRaises(OSError):
                    export_datasets_atomically(changed, output_dir)

            current = {p.name: p.read_bytes() for p in output_dir.glob("*.csv")}
            self.assertEqual(current, previous)
            self.assertEqual([p.name for p in output_dir.iterdir() if p.name.startswith(".")], [])

    def test_run_etl_reads_controls_and_queries_in_a_single_transaction(self) -> None:
        datasets, controls = _build_synthetic_datasets()
        ordered_frames = [datasets[name] for name in DATASET_SPECS]

        with tempfile.TemporaryDirectory() as tmp_dir:
            cfg = DatabaseConfig(
                host="localhost",
                port=3306,
                user="root",
                password="pwd",
                database="olist",
                output_dir=Path(tmp_dir),
                queries_dir=PROJECT_ROOT / "queries",
            )
            fake_engine = MagicMock()
            connection = fake_engine.connect.return_value.__enter__.return_value
            tx_connection = connection.execution_options.return_value

            with (
                patch("src.olist_ETL.fetch_control_totals", return_value=controls) as fetch_mock,
                patch("src.olist_ETL.pd.read_sql_query", side_effect=ordered_frames) as read_mock,
            ):
                run_etl(config=cfg, engine=fake_engine)

            fake_engine.connect.assert_called_once()
            connection.execution_options.assert_called_once_with(isolation_level="REPEATABLE READ")
            tx_connection.begin.assert_called_once()
            fetch_mock.assert_called_once_with(tx_connection)
            for call in read_mock.call_args_list:
                self.assertIs(call.args[1], tx_connection)

    def test_run_etl_and_main_success(self) -> None:
        datasets, controls = _build_synthetic_datasets()
        ordered_frames = [datasets[name] for name in DATASET_SPECS]

        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir)
            cfg = DatabaseConfig(
                host="localhost",
                port=3306,
                user="root",
                password="pwd",
                database="olist",
                output_dir=output_dir,
                queries_dir=PROJECT_ROOT / "queries",
            )
            fake_engine = MagicMock()
            fake_engine.connect.return_value.__enter__.return_value = MagicMock()

            with (
                patch("src.olist_ETL.fetch_control_totals", return_value=controls),
                patch("src.olist_ETL.pd.read_sql_query", side_effect=ordered_frames),
            ):
                report = run_etl(config=cfg, engine=fake_engine)

            self.assertEqual(len(report["exported_paths"]), 4)
            for spec in DATASET_SPECS.values():
                self.assertTrue((output_dir / spec.output_file).exists())

            with (
                patch("main.get_config", return_value=cfg),
                patch("main.get_engine", return_value=fake_engine),
                patch("main.test_connection"),
                patch("main.run_etl", return_value=report),
            ):
                exit_code = cli_main()
                self.assertEqual(exit_code, 0)


class TestStreamlitDashboard(unittest.TestCase):
    """Pruebas de integración sobre `dashboard/app.py` con Streamlit AppTest."""

    def tearDown(self) -> None:
        st.cache_data.clear()

    def test_dashboard_renders_kpis_filters_and_handles_empty_filter_state(self) -> None:
        datasets, _ = _build_synthetic_datasets()
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir)
            export_datasets_atomically(datasets, output_dir)

            with patch.dict(os.environ, {"OUTPUT_DIR": str(output_dir)}):
                st.cache_data.clear()
                at = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "app.py"), default_timeout=30)
                at.run()

                self.assertFalse(at.exception, f"Error en dashboard: {at.exception}")
                self.assertGreaterEqual(len(at.metric), 4)
                self.assertGreaterEqual(len(at.multiselect), 4)

                # RJ + canceled no tiene filas -> valida estado vacío sin excepciones
                at.sidebar.multiselect(key="filter_states").select("RJ")
                at.sidebar.multiselect(key="filter_statuses").select("canceled")
                at.run()

                self.assertFalse(at.exception)
                self.assertGreaterEqual(len(at.info), 1)

    def test_state_delay_pct_uses_delivered_orders_as_denominator(self) -> None:
        datasets, _ = _build_synthetic_datasets()
        # RJ pasa a tener ord-2 (entregado con retraso) + ord-3 (cancelado):
        # con el denominador correcto (solo entregados) debe dar 100 %, no 50 %.
        orders = datasets["entregas_retrasos"]
        orders.loc[orders["order_id"] == "ord-3", "customer_state"] = "RJ"

        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir)
            export_datasets_atomically(datasets, output_dir)

            with patch.dict(os.environ, {"OUTPUT_DIR": str(output_dir)}):
                at = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "app.py"), default_timeout=30)
                at.run()
                self.assertFalse(at.exception)

                # Gráfico "Top 15 estados": eje y = UF, color de la barra = % de retraso
                pct_by_state: dict[str, float] = {}
                for element in at.get("plotly_chart"):
                    figure = plotly_io.from_json(element.proto.spec)
                    for trace in figure.data:
                        if trace.type == "bar" and "Top 15 estados" in (figure.layout.title.text or ""):
                            pct_by_state.update(zip(trace.y, _decode_plotly_array(trace.marker.color), strict=True))

                self.assertEqual(float(pct_by_state["RJ"]), 100.0)
                self.assertEqual(float(pct_by_state["SP"]), 0.0)

    def test_revenue_kpis_exclude_canceled_orders(self) -> None:
        datasets, _ = _build_synthetic_datasets()
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir)
            export_datasets_atomically(datasets, output_dir)

            with patch.dict(os.environ, {"OUTPUT_DIR": str(output_dir)}):
                at = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "app.py"), default_timeout=30)
                at.run()
                self.assertFalse(at.exception)

                # ord-3 (cancelado, 90 R$) no factura: 170 + 220 = 390 en 2 pedidos facturables
                self.assertEqual(at.metric[0].value, "R$ 390,00")
                self.assertEqual(at.metric[1].value, "3")
                self.assertEqual(at.metric[2].value, "R$ 195,00")

                at.sidebar.multiselect(key="filter_statuses").select("canceled")
                at.run()
                self.assertFalse(at.exception)
                self.assertEqual(at.metric[0].value, "R$ 0,00")
                self.assertEqual(at.metric[2].value, "R$ 0,00")

    def test_dashboard_reloads_csvs_rewritten_by_etl_without_manual_cache_clear(self) -> None:
        datasets, _ = _build_synthetic_datasets()
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir)
            export_datasets_atomically(datasets, output_dir)

            with patch.dict(os.environ, {"OUTPUT_DIR": str(output_dir)}):
                at = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "app.py"), default_timeout=30)
                at.run()
                self.assertEqual(at.metric[1].value, "3")

                # Simula `python main.py` reescribiendo los CSV con el dashboard abierto
                fewer_orders = dict(datasets)
                fewer_orders["entregas_retrasos"] = datasets["entregas_retrasos"].iloc[:2]
                csv_path = output_dir / DATASET_SPECS["entregas_retrasos"].output_file
                previous_mtime = csv_path.stat().st_mtime_ns
                export_datasets_atomically(fewer_orders, output_dir)
                os.utime(csv_path, ns=(previous_mtime + 10**9, previous_mtime + 10**9))

                at.run()
                self.assertFalse(at.exception)
                self.assertEqual(at.metric[1].value, "2")

    def test_rerun_etl_button_shows_success_message_after_rerun(self) -> None:
        datasets, _ = _build_synthetic_datasets()
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir)
            export_datasets_atomically(datasets, output_dir)
            fake_engine = MagicMock()

            with (
                patch.dict(os.environ, {"OUTPUT_DIR": str(output_dir)}),
                patch("src.config.get_config", return_value=MagicMock()),
                patch("src.config.get_engine", return_value=fake_engine),
                patch("src.config.test_connection"),
                patch("src.olist_ETL.run_etl", return_value={"duration_seconds": 1.5}),
            ):
                at = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "app.py"), default_timeout=30)
                at.run()
                at.sidebar.button(key="btn_rerun_etl").click()
                at.run()

                self.assertFalse(at.exception)
                success_texts = [element.value for element in at.sidebar.success]
                self.assertIn("ETL actualizado en 1.50 s.", success_texts)
                # El pool de conexiones del Engine creado por el clic se cierra
                fake_engine.dispose.assert_called_once()

    def test_state_filter_offers_states_that_only_have_sellers(self) -> None:
        datasets, _ = _build_synthetic_datasets()
        # MG solo existe como estado de vendedor (ningún cliente de MG)
        datasets["vendedores"].loc[datasets["vendedores"]["seller_id"] == "sell-2", "seller_state"] = "MG"
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir)
            export_datasets_atomically(datasets, output_dir)

            with patch.dict(os.environ, {"OUTPUT_DIR": str(output_dir)}):
                at = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "app.py"), default_timeout=30)
                at.run()
                state_filter = at.sidebar.multiselect(key="filter_states")
                self.assertIn("MG", state_filter.options)
                self.assertIn("SP", state_filter.options)

                state_filter.select("MG")
                at.run()
                self.assertFalse(at.exception)

    def test_dashboard_warns_gracefully_when_csvs_are_missing(self) -> None:
        with tempfile.TemporaryDirectory() as empty_dir:
            with patch.dict(os.environ, {"OUTPUT_DIR": empty_dir}):
                st.cache_data.clear()
                at = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "app.py"), default_timeout=30)
                at.run()

                self.assertFalse(at.exception)
                self.assertGreaterEqual(len(at.warning), 1)

    def test_weighted_mean_and_compute_order_kpis(self) -> None:
        from dashboard.app import _weighted_mean, compute_order_kpis

        # Ponderada distinta de la simple: (5*9 + 2*1) / 10 = 4.7 vs simple 3.5
        self.assertAlmostEqual(_weighted_mean(pd.Series([5.0, 2.0]), pd.Series([9, 1])), 4.7)
        # Ignora filas con review NaN o peso <= 0
        self.assertAlmostEqual(
            _weighted_mean(pd.Series([5.0, 1.0, np.nan]), pd.Series([3, 0, 10])),
            5.0,
        )
        # Fallback a media simple si peso total <= 0 y existen reseñas no nulas
        self.assertAlmostEqual(_weighted_mean(pd.Series([4.0, 2.0]), pd.Series([0, 0])), 3.0)
        # Sin reseñas válidas devuelve 0.0
        self.assertEqual(_weighted_mean(pd.Series([np.nan, np.nan]), pd.Series([0, 0])), 0.0)

        datasets, _ = _build_synthetic_datasets()
        orders = datasets["entregas_retrasos"].copy()
        # Añadir pedido sin reseña (num_reviews == 0, review_score_medio == NaN)
        no_review = orders.iloc[[0]].copy()
        no_review["order_id"] = "ord-4"
        no_review["num_reviews"] = 0
        no_review["review_score_medio"] = np.nan
        orders_with_null = pd.concat([orders, no_review], ignore_index=True)

        # Ponderada: (4.5*2 + 3.0*1 + 2.0*1) / 4 = 3.5 (media simple sería 3.1667)
        kpis = compute_order_kpis(orders_with_null)
        self.assertAlmostEqual(float(kpis["review_score_medio"]), 3.5)

        # Fallback a media simple si falta la columna num_reviews
        kpis_no_col = compute_order_kpis(orders_with_null.drop(columns=["num_reviews"]))
        self.assertAlmostEqual(float(kpis_no_col["review_score_medio"]), (4.5 + 3.0 + 2.0) / 3.0)

    def test_weighted_review_score_in_state_and_category_summaries(self) -> None:
        datasets, _ = _build_synthetic_datasets()
        orders = datasets["entregas_retrasos"].copy()
        # SP: ord-1 (num_reviews=2, score=4.5) y ord-3 (num_reviews=1, score=2.0) -> simple 3.25, ponderada 11/3
        # Añadimos otro pedido SP con num_reviews=0 y score NaN para validar manejo de nulos
        no_review_sp = orders.iloc[[0]].copy()
        no_review_sp["order_id"] = "ord-4"
        no_review_sp["customer_state"] = "SP"
        no_review_sp["num_reviews"] = 0
        no_review_sp["review_score_medio"] = np.nan
        datasets["entregas_retrasos"] = pd.concat([orders, no_review_sp], ignore_index=True)

        # Añadimos segundo producto en computers_accessories con distinto peso para separar media simple vs ponderada
        products = datasets["catalogo_productos"].copy()
        extra_prod = products.iloc[[0]].copy()
        extra_prod["product_id"] = "prod-4"
        extra_prod["num_pedidos"] = 8
        extra_prod["ingresos_productos"] = 400.0
        extra_prod["review_score_medio"] = 5.0
        # computers_accessories: (3.25*2 + 5.0*8) / 10 = 4.65 (simple sería 4.125)
        datasets["catalogo_productos"] = pd.concat([products, extra_prod], ignore_index=True)

        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir)
            export_datasets_atomically(datasets, output_dir)

            with patch.dict(os.environ, {"OUTPUT_DIR": str(output_dir)}):
                st.cache_data.clear()
                at = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "app.py"), default_timeout=30)
                at.run()
                self.assertFalse(at.exception)

                # KPI global ponderado: (4.5*2 + 3.0*1 + 2.0*1) / 4 = 3.50
                self.assertEqual(at.metric[4].value, "3,50 / 5,0")

                # Vista por defecto: "Resumen por Estado (UF)"
                state_df = at.dataframe[0].value
                sp_score = float(state_df.loc[state_df["customer_state"] == "SP", "resena_media"].iloc[0])
                self.assertAlmostEqual(sp_score, (4.5 * 2 + 2.0 * 1) / 3.0)

                # Gráfico "Top 15 categorías": color = review_score_medio ponderado por num_pedidos
                cat_scores: dict[str, float] = {}
                for element in at.get("plotly_chart"):
                    figure = plotly_io.from_json(element.proto.spec)
                    if "Top 15 categorías" in (figure.layout.title.text or ""):
                        for trace in figure.data:
                            cat_scores.update(zip(trace.y, _decode_plotly_array(trace.marker.color), strict=True))
                self.assertAlmostEqual(float(cat_scores["computers_accessories"]), 4.65)

                # Vista "Resumen por Categoría" en la tabla resumen
                at.selectbox(key="summary_view_selector").select("Resumen por Categoría")
                at.run()
                self.assertFalse(at.exception)
                cat_df = at.dataframe[0].value
                comp_score = float(
                    cat_df.loc[cat_df["categoria_en"] == "computers_accessories", "resena_media"].iloc[0]
                )
                self.assertAlmostEqual(comp_score, 4.65)

    def test_geography_map_tooltip_formats_brl_and_preserves_hovertext(self) -> None:
        datasets, _ = _build_synthetic_datasets()
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir)
            export_datasets_atomically(datasets, output_dir)

            with patch.dict(os.environ, {"OUTPUT_DIR": str(output_dir)}):
                st.cache_data.clear()
                at = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "app.py"), default_timeout=30)
                at.run()
                self.assertFalse(at.exception)

                scattergeo_traces = []
                for element in at.get("plotly_chart"):
                    figure = plotly_io.from_json(element.proto.spec)
                    for trace in figure.data:
                        if trace.type == "scattergeo":
                            scattergeo_traces.append(trace)

                self.assertEqual(len(scattergeo_traces), 1)
                trace = scattergeo_traces[0]
                self.assertIn("%{hovertext}", trace.hovertemplate)
                self.assertIn("%{customdata[2]}", trace.hovertemplate)
                self.assertIn("<extra></extra>", trace.hovertemplate)

                rows_by_uf = {
                    row[0]: (hover, row) for hover, row in zip(trace.hovertext, trace.customdata, strict=True)
                }
                self.assertEqual(rows_by_uf["SP"][0], "São Paulo")
                self.assertEqual(list(rows_by_uf["SP"][1]), ["SP", "2", "R$ 170,00", "0,00 %"])
                self.assertEqual(rows_by_uf["RJ"][0], "Rio de Janeiro")
                self.assertEqual(list(rows_by_uf["RJ"][1]), ["RJ", "1", "R$ 220,00", "100,00 %"])

    def test_visual_formatting_helpers(self) -> None:
        from dashboard.app import (
            format_brl_compact,
            format_category_label,
            format_city_title,
            format_pct,
            format_score,
        )

        self.assertEqual(format_city_title("sao paulo"), "Sao Paulo")
        self.assertEqual(format_city_title("rio de janeiro"), "Rio de Janeiro")
        self.assertEqual(format_category_label("bed_bath_table"), "Bed Bath Table")
        self.assertEqual(format_category_label("health_beauty"), "Health Beauty")
        self.assertEqual(format_brl_compact(5_880_000.0), "R$ 5,88 M")
        self.assertEqual(format_brl_compact(420_500.0), "R$ 420,5 mil")
        self.assertEqual(format_brl_compact(850.0), "R$ 850,00")
        self.assertEqual(format_pct(6.773), "6,77 %")
        self.assertEqual(format_score(4.0912), "4,09 / 5,0")

    def test_executive_dark_mode_charts_and_annotations(self) -> None:
        datasets, _ = _build_synthetic_datasets()
        # Añadir vendedor con >= 5 pedidos para activar el scatter plot en AppTest
        sellers = datasets["vendedores"].copy()
        sellers.loc[sellers["seller_id"] == "sell-1", "num_pedidos"] = 6
        datasets["vendedores"] = sellers

        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir)
            export_datasets_atomically(datasets, output_dir)

            with patch.dict(os.environ, {"OUTPUT_DIR": str(output_dir)}):
                st.cache_data.clear()
                at = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "app.py"), default_timeout=30)
                at.run()
                self.assertFalse(at.exception)

                figures = [plotly_io.from_json(el.proto.spec) for el in at.get("plotly_chart")]
                self.assertEqual(len(figures), 10)

                titles = {}
                for fig in figures:
                    self.assertEqual(fig.layout.paper_bgcolor, "rgba(0,0,0,0)")
                    self.assertEqual(fig.layout.plot_bgcolor, "rgba(0,0,0,0)")
                    self.assertTrue(fig.layout.autosize)
                    self.assertLessEqual(fig.layout.height, 420)
                    titles[fig.layout.title.text] = fig

                # Mapa Dark Mode
                geo = titles["Mapa de Brasil: facturación por estado (UF)"].layout.geo
                self.assertEqual(geo.bgcolor, "rgba(0,0,0,0)")
                self.assertEqual(geo.landcolor, "#1E293B")
                self.assertEqual(geo.lakecolor, "#0B0F19")
                self.assertEqual(geo.subunitcolor, "#334155")

                # Histograma clientes con líneas Media y Mediana
                hist_fig = titles["Distribución de gasto acumulado por cliente (hasta P99)"]
                ann_texts = [ann.text for ann in hist_fig.layout.annotations]
                self.assertTrue(any(t.startswith("Media:") for t in ann_texts))
                self.assertTrue(any(t.startswith("Mediana:") for t in ann_texts))

                # Ciudades en Title Case
                city_fig = titles["Top 15 ciudades por facturación"]
                self.assertIn("Sao Paulo (SP)", list(city_fig.data[0].y))
                self.assertIn("Rio de Janeiro (RJ)", list(city_fig.data[0].y))

                # Categorías con ticktext limpio sin guiones bajos
                cat_fig = titles["Top 15 categorías por ingresos de producto"]
                self.assertIn("Computers Accessories", list(cat_fig.layout.yaxis.ticktext))
                self.assertIn("Bed Bath Table", list(cat_fig.layout.yaxis.ticktext))

                # Tiempo y Logística: líneas spline y leyenda arriba a la izquierda
                trend_fig = titles["Evolución mensual de facturación y volumen de pedidos"]
                self.assertEqual(trend_fig.data[1].line.shape, "spline")
                self.assertEqual(trend_fig.layout.legend.x, 0)
                delay_fig = titles["Tendencia mensual de retrasos y tiempo medio de entrega"]
                self.assertEqual(delay_fig.data[0].line.shape, "spline")
                self.assertEqual(delay_fig.data[1].line.shape, "spline")

                # Vendedores: tooltip con ID completo y línea promedio en scatter
                sellers_fig = titles["Top 15 vendedores por ingresos de producto"]
                self.assertEqual(sellers_fig.data[0].customdata[-1][0], "sell-1")
                scatter_fig = titles["Desempeño de vendedores (>= 5 pedidos): volumen vs % de retraso"]
                self.assertTrue(any("Promedio retraso:" in (ann.text or "") for ann in scatter_fig.layout.annotations))

    def test_summary_table_all_views_render_with_column_config(self) -> None:
        datasets, _ = _build_synthetic_datasets()
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir)
            export_datasets_atomically(datasets, output_dir)

            with patch.dict(os.environ, {"OUTPUT_DIR": str(output_dir)}):
                st.cache_data.clear()
                at = AppTest.from_file(str(PROJECT_ROOT / "dashboard" / "app.py"), default_timeout=30)
                at.run()
                self.assertFalse(at.exception)

                for view_name in (
                    "Resumen por Estado (UF)",
                    "Resumen por Categoría",
                    "Top Vendedores",
                    "Detalle de Pedidos (muestra hasta 5.000 filas)",
                ):
                    at.selectbox(key="summary_view_selector").select(view_name)
                    at.run()
                    self.assertFalse(at.exception, f"Error en vista {view_name}: {at.exception}")
                    self.assertEqual(len(at.dataframe), 1)
                    self.assertEqual(len(at.get("download_button")), 1)


class TestKaggleLoader(unittest.TestCase):
    """Verifica que el cargador cree columnas indexables e índices sobre las claves de JOIN."""

    def test_id_columns_are_varchar_and_join_keys_get_indexes(self) -> None:
        import scripts.load_olist_mysql as loader

        df = pd.DataFrame({"order_id": ["a"], "customer_id": ["b"], "order_status": ["delivered"]})
        dtypes = loader.sql_dtypes_for(df)
        self.assertEqual(set(dtypes), {"order_id", "customer_id"})
        self.assertEqual(dtypes["order_id"].length, 64)

        for table in loader.OLIST_TABLES.values():
            for statement in loader.index_statements(table):
                self.assertRegex(statement, rf"^CREATE INDEX idx_{table}_\w+ ON {table} \(")
        self.assertIn(
            "CREATE INDEX idx_order_items_seller_id ON order_items (seller_id)",
            loader.index_statements("order_items"),
        )
        self.assertEqual(loader.index_statements("geolocation"), [])


if __name__ == "__main__":
    unittest.main()
