"""Auditoría automatizada de estructura, seguridad y contratos SQL para CI/CD."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = (
    "main.py",
    "src/__init__.py",
    "src/config.py",
    "src/olist_ETL.py",
    "queries/entregas_retrasos.sql",
    "queries/clientes_actividad.sql",
    "queries/catalogo_productos.sql",
    "queries/vendedores.sql",
    "dashboard/app.py",
    "dashboard/README.md",
    "README.md",
    ".env.example",
    "requirements.txt",
    ".gitignore",
    "docs/briefing.md",
    "docs/plan-trabajo.md",
    "tests/test_pipeline.py",
)

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("GitHub OAuth token", re.compile("gh" + "o_[A-Za-z0-9_]{20,}")),
    ("GitHub PAT", re.compile("gh" + "p_[A-Za-z0-9_]{20,}")),
    ("AWS Access Key", re.compile("AKI" + "A[0-9A-Z]{16}")),
    ("Private Key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)

TEXT_SCAN_EXTENSIONS = {".py", ".sql", ".md", ".yml", ".yaml", ".toml", ".txt", ".example", ".ps1"}


def _git_tracked_files() -> list[str]:
    """Devuelve la lista de archivos actualmente rastreados por Git."""
    result = subprocess.run(
        ["git", "ls-files"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def _strip_sql_comments(sql_text: str) -> str:
    """Elimina comentarios de línea '--' antes de validar tablas."""
    return "\n".join(line for line in sql_text.splitlines() if not line.lstrip().startswith("--"))


def run_audit() -> tuple[list[tuple[str, str, str]], list[str]]:
    """Ejecuta los checks de estructura, Git/seguridad, secretos y contratos SQL."""
    checks: list[tuple[str, str, str]] = []
    failures: list[str] = []

    # 1. Estructura obligatoria del briefing
    missing_files = [rel for rel in REQUIRED_FILES if not (PROJECT_ROOT / rel).exists()]
    if missing_files:
        msg = f"Faltan archivos obligatorios: {', '.join(missing_files)}"
        checks.append(("Estructura del proyecto", "FAIL", msg))
        failures.append(msg)
    else:
        checks.append(("Estructura del proyecto", "PASS", f"{len(REQUIRED_FILES)}/{len(REQUIRED_FILES)} archivos"))

    # 2. Reglas en .gitignore
    gitignore_text = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
    gitignore_lines = {line.strip() for line in gitignore_text.splitlines() if line.strip()}
    missing_ignores = [entry for entry in (".env", "output/") if entry not in gitignore_lines]
    if missing_ignores:
        msg = f".gitignore no excluye: {', '.join(missing_ignores)}"
        checks.append(("Reglas .gitignore", "FAIL", msg))
        failures.append(msg)
    else:
        checks.append(("Reglas .gitignore", "PASS", "`.env` y `output/` excluidos"))

    # 3. Archivos sensibles o generados rastreados por Git
    tracked = _git_tracked_files()
    forbidden_tracked = [
        path
        for path in tracked
        if (
            path == ".env"
            or (path.startswith(".env.") and path != ".env.example")
            or path.startswith(("output/", "kaggle/", ".venv/", "dist/"))
        )
    ]
    if forbidden_tracked:
        msg = f"Archivos sensibles o artefactos rastreados en Git: {', '.join(forbidden_tracked)}"
        checks.append(("Higiene Git (sin secretos/CSV)", "FAIL", msg))
        failures.append(msg)
    else:
        checks.append(("Higiene Git (sin secretos/CSV)", "PASS", "0 archivos sensibles o output/ rastreados"))

    # 4. Escaneo básico de credenciales en archivos rastreados
    secret_hits: list[str] = []
    for rel in tracked:
        file_path = PROJECT_ROOT / rel
        if not file_path.is_file():
            continue
        if file_path.suffix.lower() not in TEXT_SCAN_EXTENSIONS and file_path.name != ".env.example":
            continue
        content = file_path.read_text(encoding="utf-8", errors="ignore")
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(content):
                secret_hits.append(f"{rel} ({label})")

    if secret_hits:
        msg = f"Posibles secretos detectados: {', '.join(secret_hits)}"
        checks.append(("Escaneo de credenciales", "FAIL", msg))
        failures.append(msg)
    else:
        checks.append(("Escaneo de credenciales", "PASS", "0 patrones de credenciales encontrados"))

    # 5. Contratos anti-trampa del grano en queries/*.sql
    sql_issues: list[str] = []
    for sql_name in (
        "entregas_retrasos.sql",
        "clientes_actividad.sql",
        "catalogo_productos.sql",
        "vendedores.sql",
    ):
        sql_path = PROJECT_ROOT / "queries" / sql_name
        if not sql_path.exists():
            continue
        executable_sql = _strip_sql_comments(sql_path.read_text(encoding="utf-8"))
        if not re.search(r"\bWITH\b", executable_sql, flags=re.IGNORECASE):
            sql_issues.append(f"{sql_name}: falta bloque WITH (CTE)")
        if sql_name in ("catalogo_productos.sql", "vendedores.sql") and re.search(
            r"\border_payments\b", executable_sql, flags=re.IGNORECASE
        ):
            sql_issues.append(f"{sql_name}: referencia prohibida a order_payments")

    if sql_issues:
        msg = "; ".join(sql_issues)
        checks.append(("Contratos SQL anti-trampa del grano", "FAIL", msg))
        failures.append(msg)
    else:
        checks.append(("Contratos SQL anti-trampa del grano", "PASS", "4 consultas con CTEs y sin cruce indebido"))

    return checks, failures


def write_summary(summary_path: Path, checks: list[tuple[str, str, str]]) -> None:
    """Genera un informe Markdown resumido para GitHub Step Summary o artefactos."""
    lines = [
        "### Auditoría Automatizada de Calidad y Seguridad",
        "",
        "| Control | Estado | Detalle |",
        "| :--- | :---: | :--- |",
    ]
    for name, status, detail in checks:
        badge = "✅ PASS" if status == "PASS" else "❌ FAIL"
        lines.append(f"| {name} | {badge} | {detail} |")
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    """Procesa argumentos opcionales de línea de comandos."""
    parser = argparse.ArgumentParser(description="Auditoría de calidad y seguridad del repositorio Olist.")
    parser.add_argument(
        "--summary-file",
        type=Path,
        default=None,
        help="Ruta opcional donde escribir el resumen en formato Markdown.",
    )
    return parser.parse_args()


def main() -> int:
    """Ejecuta la auditoría e imprime el resultado."""
    args = parse_args()
    checks, failures = run_audit()

    for name, status, detail in checks:
        print(f"[{status}] {name}: {detail}")

    if args.summary_file is not None:
        write_summary(args.summary_file, checks)

    if failures:
        print("\nLa auditoría detectó fallos:", file=sys.stderr)
        for item in failures:
            print(f" - {item}", file=sys.stderr)
        return 1

    print("\nAuditoría de calidad y seguridad superada correctamente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
