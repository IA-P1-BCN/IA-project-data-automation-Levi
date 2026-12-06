"""Configuración de entorno y conexión MySQL mediante SQLAlchemy."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, Engine

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REQUIRED_ENV_VARS = ("DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME")


@dataclass(frozen=True)
class DatabaseConfig:
    """Parámetros de conexión a MySQL y rutas base del proyecto."""

    host: str
    port: int
    user: str
    password: str = field(repr=False)
    database: str
    output_dir: Path
    queries_dir: Path


def _resolve_project_path(raw_path: str, default_relative: str) -> Path:
    """Resuelve rutas relativas respecto a la raíz del proyecto."""
    candidate = Path(raw_path.strip()) if raw_path and raw_path.strip() else Path(default_relative)
    return candidate if candidate.is_absolute() else PROJECT_ROOT / candidate


def get_config(env_path: Path | str | None = None) -> DatabaseConfig:
    """Carga variables desde `.env` y valida la configuración obligatoria."""
    dotenv_target = Path(env_path) if env_path is not None else PROJECT_ROOT / ".env"
    if dotenv_target.exists():
        load_dotenv(dotenv_path=dotenv_target, override=False)

    missing = [var for var in REQUIRED_ENV_VARS if not (os.getenv(var) or "").strip()]
    if missing:
        missing_list = ", ".join(missing)
        raise ValueError(
            f"Faltan variables de entorno obligatorias ({missing_list}). "
            "Copia '.env.example' a '.env' y configura tus credenciales de MySQL."
        )

    raw_port = (os.getenv("DB_PORT") or "3306").strip()
    try:
        port = int(raw_port)
    except ValueError as exc:
        raise ValueError(f"DB_PORT debe ser un número entero válido, recibido: {raw_port!r}") from exc

    output_dir = _resolve_project_path(os.getenv("OUTPUT_DIR", "output"), "output")
    queries_dir = _resolve_project_path(os.getenv("QUERIES_DIR", "queries"), "queries")

    return DatabaseConfig(
        host=os.environ["DB_HOST"].strip(),
        port=port,
        user=os.environ["DB_USER"].strip(),
        # La contraseña no se recorta: los espacios al inicio o al final pueden formar parte de ella
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"].strip(),
        output_dir=output_dir,
        queries_dir=queries_dir,
    )


def get_engine(config: DatabaseConfig | None = None) -> Engine:
    """Construye el motor SQLAlchemy hacia MySQL con charset utf8mb4."""
    cfg = config or get_config()
    url = URL.create(
        drivername="mysql+mysqlconnector",
        username=cfg.user,
        password=cfg.password,
        host=cfg.host,
        port=cfg.port,
        database=cfg.database,
        query={"charset": "utf8mb4"},
    )
    return create_engine(url, pool_pre_ping=True)


def test_connection(engine: Engine) -> None:
    """Verifica conectividad ejecutando una consulta mínima contra MySQL."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
