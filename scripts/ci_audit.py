"""Auditoría automatizada de estructura, seguridad y contratos SQL para CI/CD."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections.abc import Iterable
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
    ("GitHub Fine-Grained PAT", re.compile("github_" + "pat_[A-Za-z0-9_]{20,}")),
    ("AWS Access Key", re.compile("AKI" + "A[0-9A-Z]{16}")),
    ("Private Key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)

TEXT_SCAN_EXTENSIONS = {".py", ".sql", ".md", ".yml", ".yaml", ".toml", ".txt", ".example", ".ps1", ".json"}

DB_PASSWORD_ASSIGNMENT_RE = re.compile(
    r"(?<![A-Za-z0-9_])DB_PASSWORD\s*=\s*"
    r"(?P<value>\$\{\{[^}]*\}\}|\$\{[^}]*\}|<[^>]*>|\"[^\"]*\"|'[^']*'|[^\s#;,}\]]+)"
)
DB_PASSWORD_ENV_VAR_RE = re.compile(r"\$[A-Za-z_][A-Za-z0-9_]*")
KNOWN_DB_PASSWORD_PLACEHOLDERS = frozenset(
    {
        "tu_password_mysql",
        "ci_olist_pass",
        "ci_root_password",
        "pwd",
        "test",
        "root",
        "changeme",
        "placeholder",
        "example",
        "your_password",
        "your_password_here",
    }
)

FORBIDDEN_VAULT_YAML_KEYS = {"title", "type", "status", "created", "updated", "date"}
VALID_TASK_STATUSES = {"backlog", "ready", "in-progress", "in-review", "done"}
WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]")
DAILY_FILE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}\.md$")
TASK_FILE_RE = re.compile(r"^T-\d{2}\.md$")
UNCHECKED_BOX_RE = re.compile(r"^\s*[-*] \[ \]", re.MULTILINE)

REQUIRED_VAULT_DOCS = (
    "AGENTS.md",
    "CLAUDE.md",
    "obsidian-vault/00-Home/MOC-Proyecto-Olist.md",
    "obsidian-vault/01-Arquitectura-y-Conocimiento/MOC-Arquitectura.md",
    "obsidian-vault/02-Decisiones-ADR/MOC-Decisiones.md",
    "obsidian-vault/03-Tareas/MOC-Tareas-y-Kanban.md",
    "obsidian-vault/04-Dailies/MOC-Dailies-y-Checkpoints.md",
)


def _parse_vault_frontmatter(text: str) -> tuple[dict[str, str] | None, str]:
    """Extrae pares clave-valor de primer nivel del frontmatter YAML y el cuerpo Markdown."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, text

    meta: dict[str, str] = {}
    for line in lines[1:end_idx]:
        if not line.strip() or line.lstrip().startswith("#") or line.startswith((" ", "\t", "-")):
            continue
        if ":" in line:
            key, val = line.split(":", 1)
            meta[key.strip()] = val.strip().strip("\"'")

    body = "\n".join(lines[end_idx + 1 :])
    return meta, body


def audit_obsidian_vault(project_root: Path = PROJECT_ROOT) -> list[str]:
    """Valida reglas de agentes, esquema YAML en español, wikilinks y coherencia de tareas/ADRs/dailies."""
    issues: list[str] = []

    for rel in REQUIRED_VAULT_DOCS:
        if not (project_root / rel).is_file():
            issues.append(f"Falta documento clave de Gobernanza/Vault: {rel}")

    vault_dir = project_root / "obsidian-vault"
    if not vault_dir.is_dir():
        issues.append("No existe el directorio obsidian-vault/")
        return issues

    md_files = sorted(vault_dir.rglob("*.md"))
    valid_targets = {p.stem for p in md_files} | {p.name for p in vault_dir.rglob("*.canvas")}

    for md_path in md_files:
        rel = md_path.relative_to(vault_dir).as_posix()
        text = md_path.read_text(encoding="utf-8")
        meta, body = _parse_vault_frontmatter(text)
        if meta is None:
            issues.append(f"{rel}: falta frontmatter YAML válido")
            continue

        forbidden = sorted(FORBIDDEN_VAULT_YAML_KEYS & set(meta.keys()))
        if forbidden:
            issues.append(f"{rel}: claves YAML en inglés prohibidas ({', '.join(forbidden)})")

        if not meta.get("tipo"):
            issues.append(f"{rel}: falta clave YAML obligatoria 'tipo'")

        # Wikilinks rotos (ignorar placeholders con {{ en 05-Templates/)
        is_template = rel.startswith("05-Templates/")
        for match in WIKILINK_RE.finditer(text):
            target = match.group(1).strip()
            if is_template and "{{" in target:
                continue
            if target not in valid_targets:
                issues.append(f"{rel}: wikilink roto [[{target}]]")

        # Contratos específicos por carpeta
        if rel.startswith("03-Tareas/") and TASK_FILE_RE.match(md_path.name):
            if meta.get("tipo") != "tarea":
                issues.append(f"{rel}: 'tipo' debe ser 'tarea' (actual: {meta.get('tipo')!r})")
            fm_status = meta.get("estado", "")
            if fm_status not in VALID_TASK_STATUSES:
                issues.append(f"{rel}: 'estado' inválido ({fm_status!r})")
            body_status_match = re.search(r">\s*\*\*Estado:\*\*\s*`([^`]+)`", body)
            if body_status_match and body_status_match.group(1) != fm_status:
                issues.append(
                    f"{rel}: desajuste de estado entre frontmatter ({fm_status!r}) "
                    f"y cuerpo ({body_status_match.group(1)!r})"
                )
            # Una tarea `done` no puede tener criterios de aceptación sin marcar (AGENTS.md §4)
            pending_checks = len(UNCHECKED_BOX_RE.findall(body))
            if fm_status == "done" and pending_checks:
                issues.append(
                    f"{rel}: 'estado' es 'done' pero tiene {pending_checks} criterios de aceptación sin marcar (- [ ])"
                )

        if rel.startswith("02-Decisiones-ADR/ADR-"):
            if meta.get("tipo") != "adr":
                issues.append(f"{rel}: 'tipo' debe ser 'adr' (actual: {meta.get('tipo')!r})")
            for req_key in ("id", "estado", "fecha"):
                if not meta.get(req_key):
                    issues.append(f"{rel}: falta clave YAML '{req_key}' en ADR")

        if rel.startswith("04-Dailies/") and DAILY_FILE_RE.match(md_path.name):
            if meta.get("tipo") != "daily":
                issues.append(f"{rel}: 'tipo' debe ser 'daily' (actual: {meta.get('tipo')!r})")
            for req_key in ("fecha", "estado"):
                if not meta.get(req_key):
                    issues.append(f"{rel}: falta clave YAML '{req_key}' en Daily")

    return issues


def _git_tracked_files(project_root: Path = PROJECT_ROOT) -> list[str]:
    """Devuelve la lista de archivos actualmente rastreados por Git."""
    result = subprocess.run(
        ["git", "ls-files"],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=True,
    )
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def _is_ignored_db_password_value(raw_value: str) -> bool:
    """Indica si el valor asignado a DB_PASSWORD es vacío o un placeholder conocido."""
    value = raw_value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"', "`"}:
        value = value[1:-1].strip()
    else:
        value = value.strip("\"'`").strip()

    if not value:
        return True
    if value.startswith("<") and value.endswith(">"):
        return True
    if value.startswith("${") and value.endswith("}"):
        return True
    if value.startswith("{{") and value.endswith("}}"):
        return True
    if DB_PASSWORD_ENV_VAR_RE.fullmatch(value):
        return True
    return value.lower() in KNOWN_DB_PASSWORD_PLACEHOLDERS


def _has_real_db_password_assignment(content: str) -> bool:
    """Detecta asignaciones reales de DB_PASSWORD ignorando comentarios, vacíos y placeholders."""
    for line in content.splitlines():
        stripped = line.lstrip()
        if not stripped or stripped.startswith(("#", "//", "--")):
            continue
        for match in DB_PASSWORD_ASSIGNMENT_RE.finditer(line):
            if not _is_ignored_db_password_value(match.group("value")):
                return True
    return False


def scan_tracked_secrets(
    project_root: Path = PROJECT_ROOT,
    tracked_files: Iterable[str] | None = None,
) -> list[str]:
    """Escanea archivos rastreados en busca de secretos y asignaciones reales de DB_PASSWORD."""
    files_to_scan = list(tracked_files) if tracked_files is not None else _git_tracked_files(project_root)
    secret_hits: list[str] = []

    for rel in files_to_scan:
        file_path = project_root / rel
        if not file_path.is_file():
            continue
        if file_path.suffix.lower() not in TEXT_SCAN_EXTENSIONS and file_path.name != ".env.example":
            continue

        content = file_path.read_text(encoding="utf-8", errors="ignore")
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(content):
                secret_hits.append(f"{rel} ({label})")

        if file_path.name != ".env.example" and _has_real_db_password_assignment(content):
            secret_hits.append(f"{rel} (DB_PASSWORD)")

    return secret_hits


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
    secret_hits = scan_tracked_secrets(PROJECT_ROOT, tracked)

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

    # 6. Integridad del Segundo Cerebro Obsidian y reglas de agentes
    vault_issues = audit_obsidian_vault(PROJECT_ROOT)
    if vault_issues:
        msg = "; ".join(vault_issues)
        checks.append(("Segundo Cerebro Obsidian y reglas de agentes", "FAIL", msg))
        failures.append(msg)
    else:
        vault_md_count = len(list((PROJECT_ROOT / "obsidian-vault").rglob("*.md")))
        checks.append(
            (
                "Segundo Cerebro Obsidian y reglas de agentes",
                "PASS",
                f"{vault_md_count} notas YAML unificadas, 0 wikilinks rotos, AGENTS.md/CLAUDE.md activos",
            )
        )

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


def _configure_utf8_output() -> None:
    """Fuerza UTF-8 en stdout/stderr: en Windows la salida redirigida usa cp1252 y rompe con acentos o '→'."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")


def main() -> int:
    """Ejecuta la auditoría e imprime el resultado."""
    _configure_utf8_output()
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
