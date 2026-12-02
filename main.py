"""Punto de entrada único para ejecutar el ETL de Olist (MySQL -> CSV)."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

from src.config import get_config, get_engine, test_connection
from src.olist_ETL import GrainValidationError, run_etl


def _configure_utf8_output() -> None:
    """Fuerza UTF-8 en stdout/stderr para que los acentos no se corrompan al redirigir la salida.

    En Windows, la salida redirigida a un archivo o pipe usa la página de códigos local (cp1252);
    en una consola interactiva Python ya escribe Unicode y este cambio no la afecta.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")


def _configure_logging() -> None:
    """Configura un formato de logs limpio y uniforme en consola."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def _print_summary(report: dict) -> None:
    """Imprime un resumen tabular con filas, validación de grano y cuadres."""
    print("\n=== Resumen de ejecución ETL Olist ===")
    print(f"Duración total: {report['duration_seconds']:.2f} s\n")
    header = f"{'Dataset':<22} | {'Filas':>8} | {'Dup PK':>6} | {'Métrica':<18} | {'Diferencia':>10} | Archivo"
    print(header)
    print("-" * len(header) + "-" * 24)

    for name, grain_info in report["grain"].items():
        rec = report["reconciliation"][name]
        csv_name = Path(report["exported_paths"][name]).name
        print(
            f"{name:<22} | "
            f"{grain_info['rows']:>8,} | "
            f"{grain_info['duplicate_pks']:>6} | "
            f"{rec['metric']:<18} | "
            f"{rec['diff']:>10.4f} | "
            f"{csv_name}"
        )

    print("\nTodos los datasets pasaron la validación de grano y reconciliación financiera.")


def main() -> int:
    """Orquesta la configuración, prueba de conexión, ejecución ETL y manejo de errores."""
    _configure_utf8_output()
    _configure_logging()
    logger = logging.getLogger("main")

    try:
        config = get_config()
    except ValueError as exc:
        logger.error("Error de configuración (.env): %s", exc)
        return 1

    try:
        engine = get_engine(config)
        test_connection(engine)
    except SQLAlchemyError as exc:
        logger.error(
            "No se pudo conectar a MySQL (%s:%s/%s): %s",
            config.host,
            config.port,
            config.database,
            exc,
        )
        return 2
    except Exception as exc:
        logger.error("Error inesperado preparando la conexión MySQL: %s", exc)
        return 2

    try:
        report = run_etl(config=config, engine=engine)
    except GrainValidationError as exc:
        logger.error("Validación de grano / cuadre fallida (no se sobrescribió output/): %s", exc)
        return 3
    except FileNotFoundError as exc:
        logger.error("Archivo SQL faltante: %s", exc)
        return 4
    except SQLAlchemyError as exc:
        logger.error("Error ejecutando consultas en MySQL: %s", exc)
        return 2
    except Exception as exc:
        logger.exception("Error inesperado durante el ETL: %s", exc)
        return 4

    _print_summary(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
