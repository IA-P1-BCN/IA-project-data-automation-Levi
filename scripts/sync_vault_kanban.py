"""Sincroniza el estado Kanban de GitHub Projects hacia el vault de Obsidian."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

VALID_STATUSES = ("backlog", "ready", "in-progress", "in-review", "done")
SUMMARY_STATUS_ORDER = ("done", "in-review", "in-progress", "ready", "backlog")

TASK_ID_RE = re.compile(r"\b(T-(?:0[1-9]|1[0-9]|2[0-2]))\b")
DAILY_DATE_RE = re.compile(r"^\[Daily\]\s*(\d{4}-\d{2}-\d{2})\b")
DAILY_FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})\.md$")

AUTO_ACTIVITY_START = "<!-- AUTO-ACTIVITY:START -->"
AUTO_ACTIVITY_END = "<!-- AUTO-ACTIVITY:END -->"

SPANISH_WEEKDAYS = (
    "Lunes",
    "Martes",
    "Miércoles",
    "Jueves",
    "Viernes",
    "Sábado",
    "Domingo",
)

DELIVERY_DEADLINE_DATE = date(2026, 12, 8)
DEFAULT_PROJECT_NUMBER = 70
DEFAULT_PROJECT_OWNER = "IA-P1-BCN"


def get_madrid_today() -> str:
    """Devuelve la fecha actual en Europe/Madrid en formato YYYY-MM-DD."""
    try:
        tz = ZoneInfo("Europe/Madrid")
    except ZoneInfoNotFoundError:
        tz = timezone(timedelta(hours=1))
    return datetime.now(tz).date().isoformat()


def normalize_status(raw_status: str) -> str:
    """Normaliza un estado Kanban al formato canonico en minusculas con guion."""
    normalized = raw_status.strip().lower().replace("_", "-").replace(" ", "-")
    if normalized not in VALID_STATUSES:
        raise ValueError(f"Estado Kanban invalido: {raw_status!r}. Valores validos: {VALID_STATUSES}")
    return normalized


def parse_frontmatter(text: str) -> tuple[list[tuple[str, Any]], str]:
    """Separa el frontmatter YAML plano/listas del cuerpo Markdown conservando el orden."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return [], text

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return [], text

    entries: list[tuple[str, Any]] = []
    fm_lines = lines[1:end_idx]
    idx = 0
    while idx < len(fm_lines):
        line = fm_lines[idx]
        if not line.strip() or line.lstrip().startswith("#"):
            idx += 1
            continue
        if ":" not in line:
            idx += 1
            continue

        key, raw_val = line.split(":", 1)
        key = key.strip()
        raw_val = raw_val.strip()

        if raw_val == "":
            list_items: list[str] = []
            lookahead = idx + 1
            while lookahead < len(fm_lines):
                next_line = fm_lines[lookahead]
                stripped = next_line.strip()
                if stripped.startswith("- "):
                    list_items.append(stripped[2:].strip())
                    lookahead += 1
                elif stripped == "":
                    lookahead += 1
                else:
                    break
            if list_items:
                entries.append((key, list_items))
                idx = lookahead
                continue
            entries.append((key, None))
            idx += 1
            continue

        if raw_val == "[]":
            entries.append((key, []))
        else:
            entries.append((key, raw_val))
        idx += 1

    body = "\n".join(lines[end_idx + 1 :])
    if text.endswith("\n") and not body.endswith("\n"):
        body += "\n"
    return entries, body


def serialize_frontmatter(entries: list[tuple[str, Any]], body: str) -> str:
    """Reconstruye el documento Markdown con su frontmatter YAML actualizado."""
    out: list[str] = ["---"]
    for key, value in entries:
        if isinstance(value, list):
            if not value:
                out.append(f"{key}: []")
            else:
                out.append(f"{key}:")
                for item in value:
                    out.append(f"  - {item}")
        elif value is None:
            out.append(f"{key}:")
        else:
            out.append(f"{key}: {value}")
    out.append("---")
    if body:
        if body.startswith("\n"):
            return "\n".join(out) + body
        return "\n".join(out) + "\n" + body
    return "\n".join(out) + "\n"


def _set_or_insert_entry(
    entries: list[tuple[str, Any]],
    key: str,
    value: Any,
    after_key: str | None = None,
) -> list[tuple[str, Any]]:
    """Actualiza una clave en el frontmatter o la inserta tras `after_key` si no existe."""
    updated: list[tuple[str, Any]] = []
    found = False
    for k, v in entries:
        if k == key:
            updated.append((key, value))
            found = True
        else:
            updated.append((k, v))
    if found:
        return updated

    if after_key is not None:
        for idx, (k, _) in enumerate(updated):
            if k == after_key:
                updated.insert(idx + 1, (key, value))
                return updated

    # Insertar antes de `tags` si existe para mantener convencion del vault
    for idx, (k, _) in enumerate(updated):
        if k == "tags":
            updated.insert(idx, (key, value))
            return updated

    updated.append((key, value))
    return updated


def _unquote(val: Any) -> str:
    """Elimina comillas envolventes de un escalar YAML si existen."""
    text = str(val).strip()
    if len(text) >= 2 and ((text[0] == '"' and text[-1] == '"') or (text[0] == "'" and text[-1] == "'")):
        return text[1:-1]
    return text


def _parse_effort_hours(raw: Any) -> float:
    """Convierte esfuerzo_h a float tolerando coma o punto."""
    if raw is None:
        return 0.0
    text = _unquote(raw).replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return 0.0


def _format_hours_es(hours: float) -> str:
    """Formatea horas al estilo del MOC (`33,0 h`, `1,5 h`)."""
    return f"{hours:.1f}".replace(".", ",") + " h"


def sync_task_file(path: Path, task_state: dict[str, Any]) -> dict[str, Any]:
    """Actualiza frontmatter de una ficha T-XX.md preservando su cuerpo manual."""
    original = path.read_text(encoding="utf-8")
    entries, body = parse_frontmatter(original)
    meta = dict(entries)

    task_id = _unquote(meta.get("id", path.stem))
    new_status = normalize_status(str(task_state["status"]))
    github_issue = task_state.get("github_issue")

    entries = _set_or_insert_entry(entries, "tipo", "tarea", after_key="id")
    entries = _set_or_insert_entry(entries, "estado", new_status, after_key="entrega_limite")
    if github_issue is not None:
        entries = _set_or_insert_entry(entries, "github_issue", int(github_issue), after_key="estado")

    # Actualizar etiqueta de estado en `tags` si existe alguna etiqueta de estado
    updated_entries: list[tuple[str, Any]] = []
    for k, v in entries:
        if k == "tags" and isinstance(v, list):
            has_status_tag = any(_unquote(tag) in VALID_STATUSES for tag in v)
            if has_status_tag:
                new_tags: list[str] = []
                replaced = False
                for tag in v:
                    if _unquote(tag) in VALID_STATUSES:
                        if not replaced:
                            new_tags.append(new_status)
                            replaced = True
                    else:
                        new_tags.append(tag)
                updated_entries.append((k, new_tags))
            else:
                updated_entries.append((k, v))
        else:
            updated_entries.append((k, v))

    # Mantener sincronizado el badge inline `> **Estado:** `...`` en el cuerpo si existe
    body_synced = re.sub(r"(>\s*\*\*Estado:\*\*\s*)`[^`]+`", rf"\g<1>`{new_status}`", body, count=1)
    rendered = serialize_frontmatter(updated_entries, body_synced)
    if rendered != original:
        path.write_text(rendered, encoding="utf-8")

    return {
        "id": task_id,
        "status": new_status,
        "priority": _unquote(meta.get("prioridad", "P0")),
        "effort": _parse_effort_hours(meta.get("esfuerzo_h", 0)),
        "github_issue": github_issue,
    }


def _build_status_description(status: str, count: int) -> str:
    """Devuelve una descripcion clara del grupo Kanban para la tabla resumen."""
    descriptions = {
        "done": f"{count} tareas completadas y fusionadas en `main`",
        "in-review": f"{count} tareas en revisión / Pull Request pendiente de merge",
        "in-progress": f"{count} tareas en desarrollo o verificación local activa",
        "ready": f"{count} tareas con dependencias listas para ejecutar",
        "backlog": f"{count} tareas planificadas en backlog",
    }
    return descriptions.get(status, f"{count} tareas en estado `{status}`")


def sync_tasks_moc(moc_path: Path, tasks_meta: dict[str, dict[str, Any]], today: str) -> None:
    """Actualiza tabla resumen, tabla maestra, fecha y puntero Hoy en MOC-Tareas-y-Kanban.md."""
    if not moc_path.exists():
        return

    original = moc_path.read_text(encoding="utf-8")
    entries, body = parse_frontmatter(original)
    entries = _set_or_insert_entry(entries, "fecha_actualizacion", today, after_key="fecha_creacion")

    # 1. Actualizar puntero de corte y enlace Hoy
    body = re.sub(
        r"(> - \*\*Estado sincronizado al:\*\* )[^\n]+",
        rf"\g<1>`{today}` (sincronizado automáticamente con GitHub Projects)",
        body,
    )
    body = re.sub(r"Hoy: \[\[\d{4}-\d{2}-\d{2}\]\]", f"Hoy: [[{today}]]", body)

    # 2. Regenerar tabla resumen del tablero Kanban
    by_status: dict[str, list[str]] = {st: [] for st in SUMMARY_STATUS_ORDER}
    hours_by_status: dict[str, float] = {st: 0.0 for st in SUMMARY_STATUS_ORDER}
    core_hours = 0.0
    extra_hours = 0.0

    for tid in sorted(tasks_meta):
        info = tasks_meta[tid]
        st = info["status"]
        by_status.setdefault(st, []).append(f"[[{tid}]]")
        hours_by_status[st] = hours_by_status.get(st, 0.0) + info["effort"]
        if info["priority"] == "P2":
            extra_hours += info["effort"]
        else:
            core_hours += info["effort"]

    total_tasks = len(tasks_meta)
    total_hours = core_hours + extra_hours

    summary_lines = [
        "| Estado Kanban | Tareas | Horas | Descripción de situación actual |",
        "| :--- | :--- | ---: | :--- |",
    ]
    for st in SUMMARY_STATUS_ORDER:
        t_list = by_status.get(st, [])
        if not t_list:
            continue
        summary_lines.append(
            f"| **`{st}`** | {', '.join(t_list)} | {_format_hours_es(hours_by_status[st])} | "
            f"{_build_status_description(st, len(t_list))} |"
        )
    summary_lines.append(
        f"| **Total** | **{total_tasks} tareas** | **{_format_hours_es(total_hours)}** | "
        f"**{_format_hours_es(core_hours)} Core (`P0`+`P1`) + {_format_hours_es(extra_hours)} Extras (`P2`)** |"
    )
    summary_block = "\n".join(summary_lines)

    body = re.sub(
        r"(## 📊 Resumen del tablero Kanban )(?:\(corte `[^`]+`\))?([^\n]*\n\n)(?:\|[^\n]*\n)+",
        rf"\g<1>(corte `{today}`)\g<2>{summary_block}\n",
        body,
        count=1,
    )

    # 3. Actualizar estados de cada fila en la tabla maestra
    updated_lines: list[str] = []
    for line in body.splitlines():
        match = re.match(r"^(\|\s*\[\[(T-\d{2})\]\]\s*\|.*\|)\s*`[^`]+`\s*\|\s*$", line)
        if match and match.group(2) in tasks_meta:
            tid = match.group(2)
            line = f"{match.group(1)} `{tasks_meta[tid]['status']}` |"
        updated_lines.append(line)

    new_body = "\n".join(updated_lines)
    if body.endswith("\n"):
        new_body += "\n"

    rendered = serialize_frontmatter(entries, new_body)
    if rendered != original:
        moc_path.write_text(rendered, encoding="utf-8")


def _update_auto_activity_block(body: str, activities: list[str]) -> str:
    """Inserta o actualiza el bloque gestionado AUTO-ACTIVITY sin tocar contenido manual."""
    if not activities:
        return body

    block_lines = [
        AUTO_ACTIVITY_START,
        "## 🤖 Actividad automática registrada",
        *[f"- {item}" for item in activities],
        AUTO_ACTIVITY_END,
    ]
    block_text = "\n".join(block_lines)

    pattern = re.compile(
        rf"{re.escape(AUTO_ACTIVITY_START)}.*?{re.escape(AUTO_ACTIVITY_END)}",
        flags=re.DOTALL,
    )
    if pattern.search(body):
        return pattern.sub(block_text, body, count=1)

    refs_match = re.search(r"(?m)^## 🔗 Referencias del día", body)
    if refs_match:
        idx = refs_match.start()
        prefix = body[:idx].rstrip("\n")
        suffix = body[idx:]
        return f"{prefix}\n\n{block_text}\n\n{suffix}"

    stripped = body.rstrip("\n")
    trailing = "\n" if body.endswith("\n") else ""
    return f"{stripped}\n\n{block_text}{trailing}"


def sync_daily_file(
    path: Path,
    daily_date: str,
    daily_state: dict[str, Any] | None,
    today: str,
) -> dict[str, Any]:
    """Actualiza una nota diaria 2026-12-XX.md de forma idempotente."""
    original = path.read_text(encoding="utf-8")
    entries, body = parse_frontmatter(original)
    meta = dict(entries)

    # Normalizar `type: daily` -> `tipo: daily` si existiera y eliminar clave inglesa `type`
    has_tipo = any(k == "tipo" for k, _ in entries)
    has_type = any(k == "type" for k, _ in entries)
    if has_type and not has_tipo:
        entries = [("tipo" if k == "type" else k, "daily" if k == "type" else v) for k, v in entries]
    else:
        entries = [(k, v) for k, v in entries if k != "type"]
        after_title = "titulo" if any(k == "titulo" for k, _ in entries) else "title"
        entries = _set_or_insert_entry(entries, "tipo", "daily", after_key=after_title)

    existing_estado = _unquote(meta.get("estado", ""))
    if daily_state and daily_state.get("status"):
        estado = normalize_status(str(daily_state["status"]))
    elif existing_estado in VALID_STATUSES:
        estado = existing_estado
    else:
        if daily_date < today:
            estado = "done"
        elif daily_date == today:
            estado = "in-progress"
        elif (date.fromisoformat(daily_date) - date.fromisoformat(today)).days == 1:
            estado = "ready"
        else:
            estado = "backlog"

    entries = _set_or_insert_entry(entries, "estado", estado, after_key="entrega_limite")

    github_issue = daily_state.get("github_issue") if daily_state else meta.get("github_issue")
    if github_issue is not None and str(github_issue).strip() != "":
        entries = _set_or_insert_entry(entries, "github_issue", int(github_issue), after_key="estado")

    # Mantener tag `hoy` unicamente en la nota de `today`
    is_today = daily_date == today
    updated_entries: list[tuple[str, Any]] = []
    has_tags = False
    for k, v in entries:
        if k == "tags" and isinstance(v, list):
            has_tags = True
            cleaned_tags = [tag for tag in v if _unquote(tag) != "hoy"]
            if is_today:
                # Insertar `hoy` justo despues de `daily` si existe
                if "daily" in cleaned_tags:
                    pos = cleaned_tags.index("daily") + 1
                    cleaned_tags.insert(pos, "hoy")
                else:
                    cleaned_tags.insert(0, "hoy")
            updated_entries.append((k, cleaned_tags))
        else:
            updated_entries.append((k, v))
    if not has_tags:
        updated_entries.append(("tags", ["daily", "hoy"] if is_today else ["daily"]))

    activities = list(daily_state.get("activities", [])) if daily_state else []
    body = _update_auto_activity_block(body, activities)

    rendered = serialize_frontmatter(updated_entries, body)
    if rendered != original:
        path.write_text(rendered, encoding="utf-8")

    return {"fecha": daily_date, "status": estado, "github_issue": github_issue}


def _remaining_days_label(days_left: int) -> str:
    """Devuelve texto legible para los dias restantes hasta la entrega."""
    if days_left == 1:
        return "1 día restante"
    return f"{days_left} días restantes"


def sync_dailies_moc(moc_path: Path, dailies_meta: dict[str, dict[str, Any]], today: str) -> None:
    """Actualiza el puntero HOY, columna Estado y Dataview en MOC-Dailies-y-Checkpoints.md."""
    if not moc_path.exists():
        return

    original = moc_path.read_text(encoding="utf-8")
    entries, body = parse_frontmatter(original)

    today_dt = date.fromisoformat(today)
    weekday = SPANISH_WEEKDAYS[today_dt.weekday()]
    days_left = (DELIVERY_DEADLINE_DATE - today_dt).days

    body = re.sub(
        r"(> - \*\*HOY:\*\* )[^\n]+",
        rf"\g<1>{weekday} `{today}` → [[{today}]] (**{_remaining_days_label(days_left)}** hasta la entrega).",
        body,
    )

    updated_lines: list[str] = []
    for line in body.splitlines():
        if line.startswith("| Día | Fecha |"):
            updated_lines.append(
                "| Día | Fecha | Día semana | Cuenta regresiva | "
                "Nota Daily | Estado | Foco y Checkpoint de cierre | Tareas clave |"
            )
            continue
        if line.startswith("| :---: | :---: |"):
            updated_lines.append("| :---: | :---: | :--- | :---: | :--- | :---: | :--- | :--- |")
            continue

        if line.startswith("| **Día ") and line.rstrip().endswith("|"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            day_match = re.match(r"\*\*Día\s+(\d+)\*\*", cells[0])
            date_match = re.match(r"`(\d{4}-\d{2}-\d{2})`", cells[1])
            if day_match and date_match and len(cells) in (7, 8):
                day_num = day_match.group(1)
                row_date = date_match.group(1)
                row_dt = date.fromisoformat(row_date)
                row_weekday = SPANISH_WEEKDAYS[row_dt.weekday()]
                row_left = (DELIVERY_DEADLINE_DATE - row_dt).days

                if row_date == today:
                    day_cell = f"**Día {day_num}**"
                    weekday_cell = f"**{row_weekday} (HOY)**"
                    left_cell = f"**`-{row_left} días`**" if row_left > 0 else "**`0 días (23:59)`**"
                elif row_date == DELIVERY_DEADLINE_DATE.isoformat():
                    day_cell = f"**Día {day_num}**"
                    weekday_cell = f"**{row_weekday} (ENTREGA)**"
                    left_cell = "**`0 días (23:59)`**"
                else:
                    day_cell = f"**Día {day_num}**"
                    weekday_cell = row_weekday
                    left_cell = f"`-{row_left} día`" if row_left == 1 else f"`-{row_left} días`"

                note_cell = cells[4]
                focus_cell = cells[5] if len(cells) == 7 else cells[6]
                tasks_cell = cells[6] if len(cells) == 7 else cells[7]
                estado = dailies_meta.get(row_date, {}).get("status", "backlog")

                updated_lines.append(
                    f"| {day_cell} | `{row_date}` | {weekday_cell} | {left_cell} | "
                    f"{note_cell} | `{estado}` | {focus_cell} | {tasks_cell} |"
                )
                continue

        if line.strip() == 'WHERE type = "daily"':
            line = 'WHERE tipo = "daily"'
        if line.startswith("TABLE fecha AS ") and 'estado AS "Estado"' not in line:
            line = (
                'TABLE fecha AS "Fecha", dia_semana AS "Día", dia_sprint AS "Sprint", '
                'dias_restantes AS "Cuenta atrás", estado AS "Estado", github_issue AS "Issue"'
            )
        updated_lines.append(line)

    new_body = "\n".join(updated_lines)
    if body.endswith("\n"):
        new_body += "\n"

    rendered = serialize_frontmatter(entries, new_body)
    if rendered != original:
        moc_path.write_text(rendered, encoding="utf-8")


def fetch_github_project_state(
    project_number: int = DEFAULT_PROJECT_NUMBER,
    owner: str = DEFAULT_PROJECT_OWNER,
) -> dict[str, Any]:
    """Consulta GitHub Projects v2 mediante gh CLI y construye el estado canonico."""
    proc = subprocess.run(
        [
            "gh",
            "project",
            "item-list",
            str(project_number),
            "--owner",
            owner,
            "--limit",
            "200",
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(proc.stdout)
    return parse_github_items_payload(payload)


def parse_github_items_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Convierte la salida JSON de `gh project item-list` al contrato compartido."""
    tasks: dict[str, dict[str, Any]] = {}
    dailies: dict[str, dict[str, Any]] = {}

    for item in payload.get("items", []):
        content = item.get("content") or {}
        if content.get("type") not in (None, "Issue"):
            continue
        title = str(item.get("title") or content.get("title") or "")
        raw_status = str(item.get("status") or "backlog")
        status = normalize_status(raw_status)
        issue_number = content.get("number")

        daily_match = DAILY_DATE_RE.match(title)
        if daily_match:
            d_date = daily_match.group(1)
            dailies[d_date] = {"status": status, "github_issue": issue_number, "activities": []}
            continue

        task_match = TASK_ID_RE.search(title)
        if task_match:
            tid = task_match.group(1)
            tasks[tid] = {"status": status, "github_issue": issue_number}

    return {"today": get_madrid_today(), "tasks": tasks, "dailies": dailies}


def sync_vault(
    vault_dir: Path,
    state: dict[str, Any],
    today: str,
) -> dict[str, Any]:
    """Sincroniza todas las tareas, dailies y MOCs dentro de `vault_dir`."""
    tasks_state: dict[str, Any] = state.get("tasks", {})
    dailies_state: dict[str, Any] = state.get("dailies", {})

    tareas_dir = vault_dir / "03-Tareas"
    tasks_meta: dict[str, dict[str, Any]] = {}
    if tareas_dir.exists():
        for task_file in sorted(tareas_dir.rglob("T-*.md")):
            tid = task_file.stem
            if tid in tasks_state:
                tasks_meta[tid] = sync_task_file(task_file, tasks_state[tid])
            else:
                entries, _ = parse_frontmatter(task_file.read_text(encoding="utf-8"))
                meta = dict(entries)
                raw_status = _unquote(meta.get("estado", "backlog"))
                tasks_meta[tid] = {
                    "id": tid,
                    "status": normalize_status(raw_status),
                    "priority": _unquote(meta.get("prioridad", "P0")),
                    "effort": _parse_effort_hours(meta.get("esfuerzo_h", 0)),
                    "github_issue": meta.get("github_issue"),
                }
        sync_tasks_moc(tareas_dir / "MOC-Tareas-y-Kanban.md", tasks_meta, today)

    dailies_dir = vault_dir / "04-Dailies"
    dailies_meta: dict[str, dict[str, Any]] = {}
    if dailies_dir.exists():
        for daily_file in sorted(dailies_dir.glob("*.md")):
            match = DAILY_FILENAME_RE.match(daily_file.name)
            if not match:
                continue
            d_date = match.group(1)
            dailies_meta[d_date] = sync_daily_file(
                daily_file,
                d_date,
                dailies_state.get(d_date),
                today,
            )
        sync_dailies_moc(dailies_dir / "MOC-Dailies-y-Checkpoints.md", dailies_meta, today)

    return {
        "today": today,
        "tasks_synced": len(tasks_meta),
        "dailies_synced": len(dailies_meta),
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Procesa los argumentos de linea de comandos."""
    parser = argparse.ArgumentParser(
        description="Sincroniza tareas Kanban y dailies de GitHub Projects hacia obsidian-vault/."
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--state-json",
        type=Path,
        help="Ruta al archivo JSON con el estado canonico de tareas y dailies.",
    )
    source.add_argument(
        "--from-github",
        action="store_true",
        help="Consulta directamente `gh project item-list 70 --owner IA-P1-BCN --format json`.",
    )
    parser.add_argument(
        "--today",
        type=str,
        default=None,
        help="Fecha actual YYYY-MM-DD (por defecto hoy en Europe/Madrid o el campo `today` del JSON).",
    )
    parser.add_argument(
        "--vault-dir",
        type=Path,
        default=Path("obsidian-vault"),
        help="Ruta al directorio del vault de Obsidian (por defecto `obsidian-vault`).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI de sincronizacion del vault."""
    args = parse_args(argv)
    if args.from_github:
        state = fetch_github_project_state()
    else:
        state = json.loads(args.state_json.read_text(encoding="utf-8"))

    today = args.today or state.get("today") or get_madrid_today()
    date.fromisoformat(today)  # Valida formato YYYY-MM-DD

    summary = sync_vault(args.vault_dir, state, today)
    print(
        f"Sincronización completada (today={summary['today']}): "
        f"{summary['tasks_synced']} tareas y {summary['dailies_synced']} dailies."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
