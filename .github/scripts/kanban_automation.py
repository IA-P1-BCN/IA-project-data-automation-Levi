"""Automatización de GitHub Projects v2 para Backlog Kanban y Dailys.

Módulo de librería pura + cliente ligero HTTP (solo stdlib de Python 3.12) para:
- Transicionar tarjetas del Backlog (`Backlog` -> `Ready` -> `In Progress` -> `In Review` -> `Done`).
- Ejecutar el rollover diario de Dailys (`Europe/Madrid`) y registrar actividad automática.
- Exportar el estado completo del Project v2 al contrato JSON compartido con Obsidian.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Protocol
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

STATUS_BACKLOG = "Backlog"
STATUS_READY = "Ready"
STATUS_IN_PROGRESS = "In Progress"
STATUS_IN_REVIEW = "In Review"
STATUS_DONE = "Done"

EXPORT_STATUS_MAP: dict[str, str] = {
    STATUS_BACKLOG: "backlog",
    STATUS_READY: "ready",
    STATUS_IN_PROGRESS: "in-progress",
    STATUS_IN_REVIEW: "in-review",
    STATUS_DONE: "done",
}

SPRINT_START = date(2026, 12, 1)
SPRINT_END = date(2026, 12, 8)
SPRINT_TOTAL_DAYS = 8

TASK_ID_PATTERN = re.compile(r"(?<![A-Za-z0-9])(T-(?:0[1-9]|1[0-9]|2[0-2]))(?![A-Za-z0-9])", re.IGNORECASE)
CLOSING_CLAUSE_PATTERN = re.compile(
    r"(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s*(#[0-9]+(?:\s*(?:,|and|&|y)\s*#[0-9]+)*)",
    re.IGNORECASE,
)
ISSUE_HASH_PATTERN = re.compile(r"#(\d+)")
BRANCH_ISSUE_PATTERN = re.compile(r"(?:^|[^A-Za-z0-9])issue[-_/]?(\d+)(?![A-Za-z0-9])", re.IGNORECASE)
DAILY_DATE_PATTERN = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
ACTIVITY_MARKER_PATTERN = re.compile(r"<!--\s*activity:([A-Za-z0-9_.:-]+)\s*-->")
PROJECT_URL_PATTERN = re.compile(
    r"^https?://github\.com/(orgs|users)/([^/]+)/projects/(\d+)(?:/.*)?$",
    re.IGNORECASE,
)

AUTO_ACTIVITY_START = "<!-- AUTO-ACTIVITY:START -->"
AUTO_ACTIVITY_END = "<!-- AUTO-ACTIVITY:END -->"


@dataclass
class IssueRecord:
    """Representa un issue de GitHub y su estado opcional dentro del Project v2."""

    number: int
    node_id: str
    title: str
    body: str = ""
    state: str = "OPEN"
    state_reason: str | None = None
    labels: list[str] = field(default_factory=list)
    assignees: list[str] = field(default_factory=list)
    item_id: str | None = None
    status: str | None = None
    tipo: str | None = None
    start_date: str | None = None
    end_date: str | None = None


@dataclass
class PullRequestRecord:
    """Representa un Pull Request de GitHub y sus metadatos relevantes."""

    number: int
    node_id: str
    title: str
    body: str = ""
    state: str = "OPEN"
    merged: bool = False
    draft: bool = False
    head_ref: str = ""
    base_ref: str = "main"
    closing_issues: list[int] = field(default_factory=list)
    item_id: str | None = None
    status: str | None = None


@dataclass
class ProjectMetadata:
    """Metadatos de esquema del Project v2 (IDs de proyecto, campos y opciones)."""

    project_id: str
    title: str
    fields: dict[str, dict[str, Any]]


class GitHubBackend(Protocol):
    """Contrato de operaciones sobre GitHub API (GraphQL + REST) para desacoplar lógica y tests."""

    def load_project_snapshot(
        self, owner_type: str, owner: str, project_number: int
    ) -> tuple[ProjectMetadata, dict[int, IssueRecord], dict[int, PullRequestRecord]]: ...

    def list_repo_issues(self, repo: str) -> list[IssueRecord]: ...

    def list_open_pull_requests(self, repo: str) -> list[PullRequestRecord]: ...

    def get_issue(self, repo: str, number: int) -> IssueRecord: ...

    def get_pull_request(self, repo: str, number: int) -> PullRequestRecord: ...

    def add_item_to_project(self, project_id: str, content_id: str) -> str: ...

    def set_single_select_field(self, project_id: str, item_id: str, field_id: str, option_id: str) -> None: ...

    def set_date_field(self, project_id: str, item_id: str, field_id: str, iso_date: str) -> None: ...

    def create_issue(self, repo: str, title: str, body: str, labels: list[str]) -> IssueRecord: ...

    def update_issue(
        self,
        repo: str,
        number: int,
        *,
        state: str | None = None,
        state_reason: str | None = None,
        body: str | None = None,
    ) -> None: ...

    def add_issue_comment(self, repo: str, number: int, body: str) -> None: ...

    def add_labels(self, repo: str, number: int, labels: list[str]) -> None: ...

    def remove_label(self, repo: str, number: int, label: str) -> None: ...


# ---------------------------------------------------------------------------
# Lógica pura (sin red ni dependencias externas)
# ---------------------------------------------------------------------------


def get_madrid_today(today_override: str | None = None) -> date:
    """Devuelve la fecha actual en Europe/Madrid (con fallback UTC+1 si falta tzdata)."""
    if today_override:
        return date.fromisoformat(today_override.strip())
    try:
        tz: timezone | ZoneInfo = ZoneInfo("Europe/Madrid")
    except ZoneInfoNotFoundError:
        tz = timezone(timedelta(hours=1))
    return datetime.now(tz).date()


def parse_project_url(project_url: str) -> tuple[str, str, int]:
    """Extrae (owner_type, owner_login, project_number) desde la URL de GitHub Projects v2."""
    match = PROJECT_URL_PATTERN.match(project_url.strip())
    if not match:
        raise ValueError(
            f"URL de Project v2 inválida: '{project_url}'. "
            "Formato esperado: https://github.com/orgs/<org>/projects/<num>"
        )
    scope, owner, number_str = match.groups()
    owner_type = "organization" if scope.lower() == "orgs" else "user"
    return owner_type, owner, int(number_str)


def extract_task_ids(text: str) -> list[str]:
    """Extrae identificadores T-01..T-22 sin duplicados preservando el orden."""
    seen: set[str] = set()
    result: list[str] = []
    for match in TASK_ID_PATTERN.finditer(text or ""):
        task_id = match.group(1).upper()
        if task_id not in seen:
            seen.add(task_id)
            result.append(task_id)
    return result


def extract_closing_issue_numbers(text: str) -> list[int]:
    """Extrae números de issue referenciados con Closes/Fixes/Resolves #N."""
    seen: set[int] = set()
    numbers: list[int] = []
    for clause_match in CLOSING_CLAUSE_PATTERN.finditer(text or ""):
        clause = clause_match.group(1)
        for num_match in ISSUE_HASH_PATTERN.finditer(clause):
            num = int(num_match.group(1))
            if num not in seen:
                seen.add(num)
                numbers.append(num)
    return numbers


def extract_branch_issue_numbers(branch_name: str) -> list[int]:
    """Extrae números de issue con patrón issue-N / issue_N desde el nombre de rama."""
    seen: set[int] = set()
    numbers: list[int] = []
    for match in BRANCH_ISSUE_PATTERN.finditer(branch_name or ""):
        num = int(match.group(1))
        if num not in seen:
            seen.add(num)
            numbers.append(num)
    return numbers


def extract_pr_references(
    *,
    head_ref: str = "",
    title: str = "",
    body: str = "",
    closing_issues: list[int] | None = None,
) -> tuple[list[int], list[str]]:
    """Extrae (issue_numbers, task_ids) de un Pull Request (tareas solo desde rama y título)."""
    issue_nums: list[int] = []
    seen_nums: set[int] = set()
    for num in [
        *(closing_issues or []),
        *extract_closing_issue_numbers(body),
        *extract_branch_issue_numbers(head_ref),
    ]:
        if num not in seen_nums:
            seen_nums.add(num)
            issue_nums.append(num)

    # Las tareas se vinculan solo por rama y título: la descripción suele citar otras tareas como
    # contexto y, al fusionar, las cerraría por error. Para cerrar issues, `Closes #N` en el cuerpo.
    task_ids = extract_task_ids(f"{head_ref}\n{title}")
    return issue_nums, task_ids


def extract_daily_date(title: str, start_date: str | None = None) -> date | None:
    """Obtiene la fecha YYYY-MM-DD de una tarjeta Daily a partir del título o fecha inicio."""
    match = DAILY_DATE_PATTERN.search(title or "")
    if match:
        try:
            return date.fromisoformat(match.group(1))
        except ValueError:
            pass
    if start_date:
        try:
            return date.fromisoformat(start_date)
        except ValueError:
            pass
    return None


def is_daily_issue(issue: IssueRecord) -> bool:
    """Determina si un issue pertenece al flujo de Dailys."""
    labels_lower = {lbl.lower() for lbl in issue.labels}
    if "daily" in labels_lower:
        return True
    return issue.title.strip().lower().startswith("[daily]")


def format_daily_title(day: date) -> str:
    """Construye el título estándar del issue Daily para una fecha."""
    if SPRINT_START <= day <= SPRINT_END:
        day_num = (day - SPRINT_START).days + 1
        return f"[Daily] {day.isoformat()} — Día {day_num}/{SPRINT_TOTAL_DAYS}"
    return f"[Daily] {day.isoformat()}"


def format_dia_option(day: date) -> str | None:
    """Devuelve el nombre de la opción del campo 'Día' en Project v2 si cae en el sprint."""
    if SPRINT_START <= day <= SPRINT_END:
        day_num = (day - SPRINT_START).days + 1
        return f"Día {day_num} ({day.day:02d}/{day.month:02d})"
    return None


def build_daily_issue_body(day: date) -> str:
    """Genera el cuerpo inicial estructurado para un issue Daily."""
    iso = day.isoformat()
    sprint_info = ""
    if SPRINT_START <= day <= SPRINT_END:
        day_num = (day - SPRINT_START).days + 1
        remaining = (SPRINT_END - day).days
        sprint_info = f"- **Día de sprint:** {day_num}/{SPRINT_TOTAL_DAYS} (quedan {remaining} días)\n"

    return (
        f"### Resumen Diario (`{iso}`)\n"
        f"{sprint_info}"
        f"- **Nota Obsidian:** `obsidian-vault/04-Dailies/{iso}.md`\n\n"
        "### Ayer\n"
        "- _(Completar o revisar bloque de actividad automática)_\n\n"
        "### Hoy\n"
        "- _(Tareas objetivo del día)_\n\n"
        "### Bloqueos\n"
        "- Ninguno (si existe bloqueo, añadir etiqueta `daily:blocked`)\n\n"
        "### Actividad automática\n"
        f"{AUTO_ACTIVITY_START}\n"
        f"{AUTO_ACTIVITY_END}\n"
    )


def compute_daily_target_state(
    day: date,
    today: date,
    *,
    is_closed: bool,
    labels: set[str],
) -> tuple[str, list[str], list[str], bool]:
    """Calcula (target_status, labels_to_add, labels_to_remove, should_close) para un Daily."""
    labels_lower = {lbl.lower() for lbl in labels}
    is_blocked = "daily:blocked" in labels_lower
    has_today = "daily:today" in labels_lower
    has_done = "daily:done" in labels_lower

    add_labels: list[str] = []
    remove_labels: list[str] = []
    should_close = False

    if day < today:
        if is_blocked:
            target_status = STATUS_IN_REVIEW
            if has_today:
                remove_labels.append("daily:today")
        else:
            target_status = STATUS_DONE
            if not has_done:
                add_labels.append("daily:done")
            if has_today:
                remove_labels.append("daily:today")
            should_close = not is_closed
    elif day == today:
        if is_closed:
            target_status = STATUS_DONE
            if not has_done:
                add_labels.append("daily:done")
            if has_today:
                remove_labels.append("daily:today")
        elif is_blocked:
            target_status = STATUS_IN_REVIEW
            if not has_today:
                add_labels.append("daily:today")
            if has_done:
                remove_labels.append("daily:done")
        else:
            target_status = STATUS_IN_PROGRESS
            if not has_today:
                add_labels.append("daily:today")
            if has_done:
                remove_labels.append("daily:done")
    elif day == today + timedelta(days=1):
        if is_closed:
            target_status = STATUS_DONE
            if not has_done:
                add_labels.append("daily:done")
        elif is_blocked:
            target_status = STATUS_IN_REVIEW
        else:
            target_status = STATUS_READY
        if has_today:
            remove_labels.append("daily:today")
    else:
        if is_closed:
            target_status = STATUS_DONE
            if not has_done:
                add_labels.append("daily:done")
        elif is_blocked:
            target_status = STATUS_IN_REVIEW
        else:
            target_status = STATUS_BACKLOG
        if has_today:
            remove_labels.append("daily:today")

    return target_status, add_labels, remove_labels, should_close


def compute_issue_event_transition(
    action: str,
    issue: IssueRecord,
    *,
    current_status: str | None,
    label_name: str | None,
    has_open_pr: bool,
    today: date,
) -> tuple[str | None, list[str], list[str], bool]:
    """Calcula la transición de un issue ante eventos `issues.*`."""
    labels_lower = {lbl.lower() for lbl in issue.labels}
    is_closed = issue.state.upper() == "CLOSED"

    if is_daily_issue(issue):
        day = extract_daily_date(issue.title, issue.start_date) or today
        if action == "closed":
            add_lbls = ["daily:done"] if "daily:done" not in labels_lower else []
            rem_lbls = ["daily:today"] if "daily:today" in labels_lower else []
            return STATUS_DONE, add_lbls, rem_lbls, False
        if action == "reopened":
            rem_lbls = ["daily:done"] if "daily:done" in labels_lower else []
            if day == today:
                add_lbls = ["daily:today"] if "daily:today" not in labels_lower else []
                return STATUS_IN_PROGRESS, add_lbls, rem_lbls, False
            add_lbls = []
            return STATUS_READY, add_lbls, rem_lbls, False
        if action in {"opened", "labeled", "unlabeled"}:
            if action in {"labeled", "unlabeled"} and (label_name or "").lower() not in {"daily", "daily:blocked"}:
                return None, [], [], False
            return compute_daily_target_state(day, today, is_closed=is_closed, labels=labels_lower)
        return None, [], [], False

    # Reglas estándar de Backlog/Tareas
    if action == "opened":
        if issue.assignees:
            return STATUS_IN_PROGRESS, [], [], False
        if "ready" in labels_lower:
            return STATUS_READY, [], [], False
        return STATUS_BACKLOG, [], [], False

    if action == "labeled":
        lbl = (label_name or "").lower()
        if lbl == "ready" and current_status in {None, STATUS_BACKLOG}:
            return STATUS_READY, [], [], False
        if lbl == "kanban" and current_status is None:
            if is_closed:
                return STATUS_DONE, [], [], False
            if issue.assignees:
                return STATUS_IN_PROGRESS, [], [], False
            if "ready" in labels_lower:
                return STATUS_READY, [], [], False
            return STATUS_BACKLOG, [], [], False
        return None, [], [], False

    if action == "reopened":
        return STATUS_READY, [], [], False

    if action == "assigned":
        if current_status in {None, STATUS_BACKLOG, STATUS_READY}:
            return STATUS_IN_PROGRESS, [], [], False
        return None, [], [], False

    if action == "unassigned":
        if not issue.assignees and not has_open_pr and current_status == STATUS_IN_PROGRESS:
            return STATUS_READY, [], [], False
        return None, [], [], False

    if action == "closed":
        return STATUS_DONE, [], [], False

    return None, [], [], False


def resolve_task_issues(task_ids: list[str], issues: list[IssueRecord]) -> list[IssueRecord]:
    """Resuelve IDs T-XX a los issues canónicos correspondientes del repositorio."""
    resolved: list[IssueRecord] = []
    seen_nums: set[int] = set()

    for task_id in task_ids:
        prefix = f"[{task_id}]".lower()
        candidates = [
            issue
            for issue in issues
            if issue.title.strip().lower().startswith(prefix) or task_id in extract_task_ids(issue.title)
        ]
        if not candidates:
            continue

        # Priorizar: 1) ya en Project v2, 2) estado OPEN o cerrado completed, 3) menor número
        def _rank(item: IssueRecord) -> tuple[int, int, int]:
            in_project = 0 if item.item_id else 1
            not_planned = 1 if (item.state.upper() == "CLOSED" and item.state_reason == "not_planned") else 0
            return (in_project, not_planned, item.number)

        best = sorted(candidates, key=_rank)[0]
        if best.number not in seen_nums:
            seen_nums.add(best.number)
            resolved.append(best)

    return resolved


def format_activity_entry(event_name: str, payload: dict[str, Any]) -> tuple[str, str] | None:
    """Genera (clave_idempotente, bullet_markdown) para eventos de actividad diaria."""
    action = str(payload.get("action", "")).lower()

    if event_name == "pull_request":
        pr = payload.get("pull_request") or {}
        number = pr.get("number")
        title = str(pr.get("title", "")).strip()
        head_ref = str((pr.get("head") or {}).get("ref", "")).strip()
        base_ref = str((pr.get("base") or {}).get("ref", "main")).strip()
        is_draft = bool(pr.get("draft", False))
        is_merged = bool(pr.get("merged", False))

        if not number:
            return None
        if action == "opened":
            state_txt = "en borrador" if is_draft else "para revisión"
            return f"pr-{number}-opened", f"- PR #{number} abierto {state_txt}: {title} (`{head_ref}`)"
        if action == "ready_for_review":
            return f"pr-{number}-ready_for_review", f"- PR #{number} listo para revisión: {title} (`{head_ref}`)"
        if action == "closed":
            if is_merged:
                return f"pr-{number}-merged", f"- PR #{number} fusionado en `{base_ref}`: {title}"
            return f"pr-{number}-closed", f"- PR #{number} cerrado sin fusionar: {title}"
        return None

    if event_name == "issues" and action == "closed":
        issue = payload.get("issue") or {}
        number = issue.get("number")
        title = str(issue.get("title", "")).strip()
        labels = {str(lbl.get("name", "")).lower() for lbl in issue.get("labels", []) if isinstance(lbl, dict)}
        if not number or "daily" in labels or title.lower().startswith("[daily]"):
            return None
        return f"issue-{number}-closed", f"- Issue #{number} cerrada: {title}"

    return None


def append_activity_to_body(body: str, key: str, bullet: str) -> tuple[str, bool]:
    """Inserta de forma idempotente un bullet de actividad en el cuerpo del Daily."""
    marker = f"<!-- activity:{key} -->"
    if marker in (body or ""):
        return body, False

    clean_bullet = bullet.rstrip()
    if not clean_bullet.startswith("- "):
        clean_bullet = f"- {clean_bullet}"
    entry_line = f"{clean_bullet} {marker}"

    current = body or ""
    if AUTO_ACTIVITY_START in current and AUTO_ACTIVITY_END in current:
        start_idx = current.index(AUTO_ACTIVITY_START) + len(AUTO_ACTIVITY_START)
        end_idx = current.index(AUTO_ACTIVITY_END, start_idx)
        existing_block = current[start_idx:end_idx].strip("\n")
        new_block = f"{existing_block}\n{entry_line}" if existing_block.strip() else entry_line
        updated = f"{current[:start_idx]}\n{new_block}\n{current[end_idx:]}"
        return updated, True

    suffix = f"\n\n### Actividad automática\n{AUTO_ACTIVITY_START}\n{entry_line}\n{AUTO_ACTIVITY_END}\n"
    return f"{current.rstrip()}{suffix}", True


def extract_activities_from_body(body: str) -> list[str]:
    """Extrae la lista limpia de actividades registradas en el cuerpo del Daily."""
    activities: list[str] = []
    for raw_line in (body or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if "<!-- activity:" in line:
            cleaned = ACTIVITY_MARKER_PATTERN.sub("", line).strip()
            if cleaned.startswith("- "):
                cleaned = cleaned[2:].strip()
            if cleaned:
                activities.append(cleaned)
    return activities


def normalize_export_status(status: str | None, state: str) -> str:
    """Convierte el nombre de columna en GitHub Projects al valor normalizado del contrato."""
    if status and status in EXPORT_STATUS_MAP:
        return EXPORT_STATUS_MAP[status]
    if state.upper() == "CLOSED":
        return "done"
    return "backlog"


def build_export_state(
    *,
    today: date,
    project_issues: dict[int, IssueRecord],
    repo_issues: list[IssueRecord],
) -> dict[str, Any]:
    """Construye el payload JSON exacto compartido con `scripts/sync_vault_kanban.py`."""
    merged_by_number: dict[int, IssueRecord] = {issue.number: issue for issue in repo_issues}
    for num, p_issue in project_issues.items():
        merged_by_number[num] = p_issue

    all_issues = list(merged_by_number.values())
    tasks_raw: dict[str, tuple[tuple[int, int, int], dict[str, Any]]] = {}
    dailies_raw: dict[str, tuple[tuple[int, int], dict[str, Any]]] = {}

    for issue in all_issues:
        if is_daily_issue(issue):
            day = extract_daily_date(issue.title, issue.start_date)
            if not day:
                continue
            day_key = day.isoformat()
            rank = (0 if issue.item_id else 1, issue.number)
            payload = {
                "status": normalize_export_status(issue.status, issue.state),
                "github_issue": issue.number,
                "activities": extract_activities_from_body(issue.body),
            }
            if day_key not in dailies_raw or rank < dailies_raw[day_key][0]:
                dailies_raw[day_key] = (rank, payload)
            continue

        task_ids = extract_task_ids(issue.title)
        if not task_ids:
            continue
        task_id = task_ids[0]
        not_planned = 1 if (issue.state.upper() == "CLOSED" and issue.state_reason == "not_planned") else 0
        rank_task = (0 if issue.item_id else 1, not_planned, issue.number)
        task_payload = {
            "status": normalize_export_status(issue.status, issue.state),
            "github_issue": issue.number,
            "title": issue.title,
        }
        if task_id not in tasks_raw or rank_task < tasks_raw[task_id][0]:
            tasks_raw[task_id] = (rank_task, task_payload)

    tasks = {k: tasks_raw[k][1] for k in sorted(tasks_raw)}
    dailies = {k: dailies_raw[k][1] for k in sorted(dailies_raw)}

    return {
        "today": today.isoformat(),
        "tasks": tasks,
        "dailies": dailies,
    }


# ---------------------------------------------------------------------------
# Capa API GraphQL / REST (urllib.request, sin gh CLI)
# ---------------------------------------------------------------------------


class GitHubApiClient:
    """Cliente minimalista para GitHub GraphQL v4 y REST v3 usando `urllib.request`."""

    GRAPHQL_URL = "https://api.github.com/graphql"
    REST_BASE_URL = "https://api.github.com"

    def __init__(self, token: str) -> None:
        self.token = token

    def _request_json(self, method: str, url: str, payload: dict[str, Any] | None = None) -> Any:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "olist-kanban-automation/1.0",
        }
        if data is not None:
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"GitHub API HTTP {exc.code} en {method} {url}: {err_body}") from exc

    def graphql(self, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        result = self._request_json("POST", self.GRAPHQL_URL, {"query": query, "variables": variables or {}})
        if "errors" in result and result["errors"]:
            raise RuntimeError(f"GitHub GraphQL error: {json.dumps(result['errors'])}")
        return result.get("data", {})

    def rest(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        url = f"{self.REST_BASE_URL}{path}"
        return self._request_json(method, url, payload)

    def load_project_snapshot(
        self, owner_type: str, owner: str, project_number: int
    ) -> tuple[ProjectMetadata, dict[int, IssueRecord], dict[int, PullRequestRecord]]:
        root_field = "organization" if owner_type == "organization" else "user"
        query = f"""
        query($owner: String!, $number: Int!, $cursor: String) {{
          {root_field}(login: $owner) {{
            projectV2(number: $number) {{
              id
              title
              fields(first: 50) {{
                nodes {{
                  __typename
                  ... on ProjectV2Field {{
                    id
                    name
                    dataType
                  }}
                  ... on ProjectV2SingleSelectField {{
                    id
                    name
                    dataType
                    options {{
                      id
                      name
                    }}
                  }}
                }}
              }}
              items(first: 100, after: $cursor) {{
                pageInfo {{
                  hasNextPage
                  endCursor
                }}
                nodes {{
                  id
                  fieldValues(first: 20) {{
                    nodes {{
                      __typename
                      ... on ProjectV2ItemFieldSingleSelectValue {{
                        name
                        field {{
                          ... on ProjectV2FieldCommon {{
                            name
                          }}
                        }}
                      }}
                      ... on ProjectV2ItemFieldDateValue {{
                        date
                        field {{
                          ... on ProjectV2FieldCommon {{
                            name
                          }}
                        }}
                      }}
                    }}
                  }}
                  content {{
                    __typename
                    ... on Issue {{
                      id
                      number
                      title
                      body
                      state
                      stateReason
                      labels(first: 30) {{
                        nodes {{ name }}
                      }}
                      assignees(first: 20) {{
                        nodes {{ login }}
                      }}
                    }}
                    ... on PullRequest {{
                      id
                      number
                      title
                      body
                      state
                      merged
                      isDraft
                      headRefName
                      baseRefName
                      closingIssuesReferences(first: 20) {{
                        nodes {{ number }}
                      }}
                    }}
                  }}
                }}
              }}
            }}
          }}
        }}
        """

        cursor: str | None = None
        metadata: ProjectMetadata | None = None
        issues: dict[int, IssueRecord] = {}
        prs: dict[int, PullRequestRecord] = {}

        while True:
            data = self.graphql(query, {"owner": owner, "number": project_number, "cursor": cursor})
            owner_node = data.get(root_field) or {}
            proj = owner_node.get("projectV2")
            if not proj:
                raise RuntimeError(f"No se encontró Project v2 #{project_number} para {owner_type} '{owner}'.")

            if metadata is None:
                fields_map: dict[str, dict[str, Any]] = {}
                for fld in (proj.get("fields") or {}).get("nodes", []):
                    if not fld or not fld.get("name"):
                        continue
                    options_map = {
                        opt["name"]: opt["id"]
                        for opt in fld.get("options", [])
                        if isinstance(opt, dict) and opt.get("name") and opt.get("id")
                    }
                    fields_map[fld["name"]] = {
                        "id": fld["id"],
                        "name": fld["name"],
                        "dataType": fld.get("dataType", ""),
                        "options": options_map,
                    }
                metadata = ProjectMetadata(project_id=proj["id"], title=proj.get("title", ""), fields=fields_map)

            items_conn = proj.get("items") or {}
            for node in items_conn.get("nodes", []):
                if not node or not node.get("content"):
                    continue
                item_id = node["id"]
                field_vals = _parse_field_values(node.get("fieldValues", {}).get("nodes", []))
                content = node["content"]
                typename = content.get("__typename")
                if typename == "Issue":
                    num = int(content["number"])
                    issues[num] = IssueRecord(
                        number=num,
                        node_id=content["id"],
                        title=content.get("title", ""),
                        body=content.get("body") or "",
                        state=content.get("state", "OPEN"),
                        state_reason=_normalize_state_reason(content.get("stateReason")),
                        labels=[lbl["name"] for lbl in (content.get("labels") or {}).get("nodes", []) if lbl],
                        assignees=[asn["login"] for asn in (content.get("assignees") or {}).get("nodes", []) if asn],
                        item_id=item_id,
                        status=field_vals.get("Status"),
                        tipo=field_vals.get("Tipo"),
                        start_date=field_vals.get("Fecha inicio"),
                        end_date=field_vals.get("Fecha fin"),
                    )
                elif typename == "PullRequest":
                    num = int(content["number"])
                    prs[num] = PullRequestRecord(
                        number=num,
                        node_id=content["id"],
                        title=content.get("title", ""),
                        body=content.get("body") or "",
                        state=content.get("state", "OPEN"),
                        merged=bool(content.get("merged", False)),
                        draft=bool(content.get("isDraft", False)),
                        head_ref=content.get("headRefName", ""),
                        base_ref=content.get("baseRefName", "main"),
                        closing_issues=[
                            int(ref["number"])
                            for ref in (content.get("closingIssuesReferences") or {}).get("nodes", [])
                            if ref and ref.get("number")
                        ],
                        item_id=item_id,
                        status=field_vals.get("Status"),
                    )

            page_info = items_conn.get("pageInfo") or {}
            if not page_info.get("hasNextPage"):
                break
            cursor = page_info.get("endCursor")

        assert metadata is not None
        return metadata, issues, prs

    def list_repo_issues(self, repo: str) -> list[IssueRecord]:
        results: list[IssueRecord] = []
        page = 1
        while True:
            batch = self.rest("GET", f"/repos/{repo}/issues?state=all&per_page=100&page={page}")
            if not batch:
                break
            for item in batch:
                if "pull_request" in item:
                    continue
                results.append(_rest_to_issue(item))
            if len(batch) < 100:
                break
            page += 1
        return results

    def list_open_pull_requests(self, repo: str) -> list[PullRequestRecord]:
        results: list[PullRequestRecord] = []
        page = 1
        while True:
            batch = self.rest("GET", f"/repos/{repo}/pulls?state=open&per_page=100&page={page}")
            if not batch:
                break
            for item in batch:
                results.append(_rest_to_pr(item))
            if len(batch) < 100:
                break
            page += 1
        return results

    def get_issue(self, repo: str, number: int) -> IssueRecord:
        item = self.rest("GET", f"/repos/{repo}/issues/{number}")
        return _rest_to_issue(item)

    def get_pull_request(self, repo: str, number: int) -> PullRequestRecord:
        item = self.rest("GET", f"/repos/{repo}/pulls/{number}")
        return _rest_to_pr(item)

    def add_item_to_project(self, project_id: str, content_id: str) -> str:
        mutation = """
        mutation($projectId: ID!, $contentId: ID!) {
          addProjectV2ItemById(input: {projectId: $projectId, contentId: $contentId}) {
            item {
              id
            }
          }
        }
        """
        data = self.graphql(mutation, {"projectId": project_id, "contentId": content_id})
        return data["addProjectV2ItemById"]["item"]["id"]

    def set_single_select_field(self, project_id: str, item_id: str, field_id: str, option_id: str) -> None:
        mutation = """
        mutation($projectId: ID!, $itemId: ID!, $fieldId: ID!, $optionId: String!) {
          updateProjectV2ItemFieldValue(
            input: {
              projectId: $projectId,
              itemId: $itemId,
              fieldId: $fieldId,
              value: { singleSelectOptionId: $optionId }
            }
          ) {
            projectV2Item {
              id
            }
          }
        }
        """
        self.graphql(
            mutation,
            {"projectId": project_id, "itemId": item_id, "fieldId": field_id, "optionId": option_id},
        )

    def set_date_field(self, project_id: str, item_id: str, field_id: str, iso_date: str) -> None:
        mutation = """
        mutation($projectId: ID!, $itemId: ID!, $fieldId: ID!, $date: Date!) {
          updateProjectV2ItemFieldValue(
            input: {
              projectId: $projectId,
              itemId: $itemId,
              fieldId: $fieldId,
              value: { date: $date }
            }
          ) {
            projectV2Item {
              id
            }
          }
        }
        """
        self.graphql(
            mutation,
            {"projectId": project_id, "itemId": item_id, "fieldId": field_id, "date": iso_date},
        )

    def create_issue(self, repo: str, title: str, body: str, labels: list[str]) -> IssueRecord:
        item = self.rest("POST", f"/repos/{repo}/issues", {"title": title, "body": body, "labels": labels})
        return _rest_to_issue(item)

    def update_issue(
        self,
        repo: str,
        number: int,
        *,
        state: str | None = None,
        state_reason: str | None = None,
        body: str | None = None,
    ) -> None:
        payload: dict[str, Any] = {}
        if state is not None:
            payload["state"] = state
        if state_reason is not None:
            payload["state_reason"] = state_reason
        if body is not None:
            payload["body"] = body
        if payload:
            self.rest("PATCH", f"/repos/{repo}/issues/{number}", payload)

    def add_issue_comment(self, repo: str, number: int, body: str) -> None:
        self.rest("POST", f"/repos/{repo}/issues/{number}/comments", {"body": body})

    def add_labels(self, repo: str, number: int, labels: list[str]) -> None:
        if labels:
            self.rest("POST", f"/repos/{repo}/issues/{number}/labels", {"labels": labels})

    def remove_label(self, repo: str, number: int, label: str) -> None:
        encoded = urllib.parse.quote(label, safe="")
        try:
            self.rest("DELETE", f"/repos/{repo}/issues/{number}/labels/{encoded}")
        except RuntimeError as exc:
            if "HTTP 404" not in str(exc):
                raise


def _parse_field_values(nodes: list[dict[str, Any]]) -> dict[str, str]:
    values: dict[str, str] = {}
    for fv in nodes:
        if not isinstance(fv, dict):
            continue
        field_name = ((fv.get("field") or {}).get("name")) or ""
        if not field_name:
            continue
        if fv.get("__typename") == "ProjectV2ItemFieldSingleSelectValue" and fv.get("name"):
            values[field_name] = fv["name"]
        elif fv.get("__typename") == "ProjectV2ItemFieldDateValue" and fv.get("date"):
            values[field_name] = fv["date"]
    return values


def _normalize_state_reason(reason: str | None) -> str | None:
    if not reason:
        return None
    return reason.lower()


def _rest_to_issue(item: dict[str, Any]) -> IssueRecord:
    return IssueRecord(
        number=int(item["number"]),
        node_id=item.get("node_id", ""),
        title=item.get("title", ""),
        body=item.get("body") or "",
        state=str(item.get("state", "open")).upper(),
        state_reason=_normalize_state_reason(item.get("state_reason")),
        labels=[lbl["name"] for lbl in item.get("labels", []) if isinstance(lbl, dict) and lbl.get("name")],
        assignees=[asn["login"] for asn in item.get("assignees", []) if isinstance(asn, dict) and asn.get("login")],
    )


def _rest_to_pr(item: dict[str, Any]) -> PullRequestRecord:
    return PullRequestRecord(
        number=int(item["number"]),
        node_id=item.get("node_id", ""),
        title=item.get("title", ""),
        body=item.get("body") or "",
        state=str(item.get("state", "open")).upper(),
        merged=bool(item.get("merged", False)),
        draft=bool(item.get("draft", False)),
        head_ref=str((item.get("head") or {}).get("ref", "")),
        base_ref=str((item.get("base") or {}).get("ref", "main")),
    )


# ---------------------------------------------------------------------------
# Orquestación de casos de uso
# ---------------------------------------------------------------------------


class KanbanAutomationService:
    """Coordina las operaciones del tablero Kanban y Dailys sobre un `GitHubBackend`."""

    def __init__(self, backend: GitHubBackend, project_url: str, repo: str) -> None:
        self.backend = backend
        self.owner_type, self.owner, self.project_number = parse_project_url(project_url)
        self.repo = repo

    def _set_single_select(
        self,
        metadata: ProjectMetadata,
        item_id: str,
        field_name: str,
        option_name: str,
    ) -> bool:
        fld = metadata.fields.get(field_name)
        if not fld:
            return False
        option_id = fld["options"].get(option_name)
        if not option_id:
            return False
        self.backend.set_single_select_field(metadata.project_id, item_id, fld["id"], option_id)
        return True

    def _set_date(self, metadata: ProjectMetadata, item_id: str, field_name: str, day: date) -> bool:
        fld = metadata.fields.get(field_name)
        if not fld:
            return False
        self.backend.set_date_field(metadata.project_id, item_id, fld["id"], day.isoformat())
        return True

    def _ensure_issue_in_project(
        self,
        metadata: ProjectMetadata,
        project_issues: dict[int, IssueRecord],
        issue: IssueRecord,
        *,
        tipo_value: str | None = None,
    ) -> IssueRecord:
        existing = project_issues.get(issue.number)
        if existing and existing.item_id:
            item_id = existing.item_id
            merged = IssueRecord(
                number=issue.number,
                node_id=issue.node_id or existing.node_id,
                title=issue.title or existing.title,
                body=issue.body if issue.body != "" else existing.body,
                state=issue.state,
                state_reason=issue.state_reason or existing.state_reason,
                labels=issue.labels if issue.labels else existing.labels,
                assignees=issue.assignees,
                item_id=item_id,
                status=existing.status,
                tipo=existing.tipo,
                start_date=existing.start_date,
                end_date=existing.end_date,
            )
        else:
            node_id = issue.node_id or self.backend.get_issue(self.repo, issue.number).node_id
            item_id = self.backend.add_item_to_project(metadata.project_id, node_id)
            merged = IssueRecord(
                number=issue.number,
                node_id=node_id,
                title=issue.title,
                body=issue.body,
                state=issue.state,
                state_reason=issue.state_reason,
                labels=list(issue.labels),
                assignees=list(issue.assignees),
                item_id=item_id,
                status=None,
                tipo=None,
            )

        desired_tipo = tipo_value or ("Daily" if is_daily_issue(merged) else "Tarea")
        if merged.tipo != desired_tipo:
            if self._set_single_select(metadata, item_id, "Tipo", desired_tipo):
                merged.tipo = desired_tipo
        project_issues[merged.number] = merged
        return merged

    def _ensure_pr_in_project(
        self,
        metadata: ProjectMetadata,
        project_prs: dict[int, PullRequestRecord],
        pr: PullRequestRecord,
    ) -> PullRequestRecord:
        existing = project_prs.get(pr.number)
        if existing and existing.item_id:
            item_id = existing.item_id
            current_status = existing.status
        else:
            node_id = pr.node_id or self.backend.get_pull_request(self.repo, pr.number).node_id
            item_id = self.backend.add_item_to_project(metadata.project_id, node_id)
            current_status = None
            self._set_single_select(metadata, item_id, "Tipo", "Tarea")

        pr.item_id = item_id
        pr.status = current_status
        project_prs[pr.number] = pr
        return pr

    def _set_issue_status(
        self,
        metadata: ProjectMetadata,
        issue: IssueRecord,
        target_status: str | None,
    ) -> None:
        if not target_status or not issue.item_id:
            return
        if issue.status != target_status:
            if self._set_single_select(metadata, issue.item_id, "Status", target_status):
                issue.status = target_status

    def _set_pr_status(
        self,
        metadata: ProjectMetadata,
        pr: PullRequestRecord,
        target_status: str | None,
    ) -> None:
        if not target_status or not pr.item_id:
            return
        if pr.status != target_status:
            if self._set_single_select(metadata, pr.item_id, "Status", target_status):
                pr.status = target_status

    def _all_issues_merged(self, project_issues: dict[int, IssueRecord]) -> list[IssueRecord]:
        repo_issues = self.backend.list_repo_issues(self.repo)
        by_num: dict[int, IssueRecord] = {issue.number: issue for issue in repo_issues}
        for num, p_issue in project_issues.items():
            by_num[num] = p_issue
        return list(by_num.values())

    def _find_open_prs_for_issue(
        self,
        issue: IssueRecord,
        *,
        exclude_pr_number: int | None = None,
    ) -> list[PullRequestRecord]:
        open_prs = self.backend.list_open_pull_requests(self.repo)
        task_ids = set(extract_task_ids(issue.title))
        matched: list[PullRequestRecord] = []
        for pr in open_prs:
            if exclude_pr_number is not None and pr.number == exclude_pr_number:
                continue
            ref_nums, ref_tasks = extract_pr_references(
                head_ref=pr.head_ref,
                title=pr.title,
                body=pr.body,
                closing_issues=pr.closing_issues,
            )
            if issue.number in ref_nums or bool(task_ids & set(ref_tasks)):
                matched.append(pr)
        return matched

    def _resolve_linked_issues_for_pr(
        self,
        pr: PullRequestRecord,
        project_issues: dict[int, IssueRecord],
    ) -> list[IssueRecord]:
        ref_nums, ref_tasks = extract_pr_references(
            head_ref=pr.head_ref,
            title=pr.title,
            body=pr.body,
            closing_issues=pr.closing_issues,
        )
        all_issues = self._all_issues_merged(project_issues)
        by_num = {item.number: item for item in all_issues}

        resolved: list[IssueRecord] = []
        seen: set[int] = set()
        for num in ref_nums:
            issue = by_num.get(num)
            if issue is None:
                try:
                    issue = self.backend.get_issue(self.repo, num)
                except RuntimeError:
                    continue
            if issue.number not in seen:
                seen.add(issue.number)
                resolved.append(issue)

        for issue in resolve_task_issues(ref_tasks, all_issues):
            if issue.number not in seen:
                seen.add(issue.number)
                resolved.append(issue)

        return resolved

    def handle_kanban_event(
        self,
        event_name: str,
        payload: dict[str, Any],
        *,
        today: date | None = None,
    ) -> None:
        """Procesa un evento de GitHub Actions y ejecuta las transiciones de Kanban."""
        effective_today = today or get_madrid_today()
        metadata, project_issues, project_prs = self.backend.load_project_snapshot(
            self.owner_type, self.owner, self.project_number
        )
        action = str(payload.get("action", "")).lower()

        if event_name == "issues":
            raw_issue = payload.get("issue")
            if not isinstance(raw_issue, dict):
                return
            issue = _rest_to_issue(raw_issue)
            if not issue.node_id and issue.number in project_issues:
                issue.node_id = project_issues[issue.number].node_id

            ensured = self._ensure_issue_in_project(metadata, project_issues, issue)
            label_name = (payload.get("label") or {}).get("name")
            has_open_pr = False
            if action == "unassigned" and not ensured.assignees:
                has_open_pr = bool(self._find_open_prs_for_issue(ensured))

            target_status, add_lbls, rem_lbls, should_close = compute_issue_event_transition(
                action,
                ensured,
                current_status=ensured.status,
                label_name=label_name,
                has_open_pr=has_open_pr,
                today=effective_today,
            )
            self._set_issue_status(metadata, ensured, target_status)
            if add_lbls:
                self.backend.add_labels(self.repo, ensured.number, add_lbls)
            for lbl in rem_lbls:
                self.backend.remove_label(self.repo, ensured.number, lbl)
            if should_close and ensured.state.upper() == "OPEN":
                self.backend.update_issue(self.repo, ensured.number, state="closed", state_reason="completed")
            return

        if event_name == "create":
            if str(payload.get("ref_type", "")).lower() != "branch":
                return
            branch_name = str(payload.get("ref", ""))
            task_ids = extract_task_ids(branch_name)
            branch_nums = extract_branch_issue_numbers(branch_name)
            if not task_ids and not branch_nums:
                return

            all_issues = self._all_issues_merged(project_issues)
            by_num = {item.number: item for item in all_issues}
            targets: list[IssueRecord] = []
            seen: set[int] = set()
            for num in branch_nums:
                if num in by_num and num not in seen:
                    seen.add(num)
                    targets.append(by_num[num])
            for issue in resolve_task_issues(task_ids, all_issues):
                if issue.number not in seen:
                    seen.add(issue.number)
                    targets.append(issue)

            for target in targets:
                ensured = self._ensure_issue_in_project(metadata, project_issues, target)
                if ensured.state.upper() == "OPEN" and ensured.status in {None, STATUS_BACKLOG, STATUS_READY}:
                    self._set_issue_status(metadata, ensured, STATUS_IN_PROGRESS)
            return

        if event_name in {"pull_request", "pull_request_review"}:
            raw_pr = payload.get("pull_request")
            if not isinstance(raw_pr, dict):
                return
            pr = _rest_to_pr(raw_pr)
            if pr.number in project_prs and project_prs[pr.number].closing_issues:
                pr.closing_issues = project_prs[pr.number].closing_issues
            ensured_pr = self._ensure_pr_in_project(metadata, project_prs, pr)
            linked_issues = self._resolve_linked_issues_for_pr(ensured_pr, project_issues)

            if event_name == "pull_request_review":
                review_state = str((payload.get("review") or {}).get("state", "")).lower()
                if action == "submitted" and review_state == "changes_requested":
                    if ensured_pr.state.upper() == "OPEN":
                        self._set_pr_status(metadata, ensured_pr, STATUS_IN_PROGRESS)
                    for issue in linked_issues:
                        ensured_issue = self._ensure_issue_in_project(metadata, project_issues, issue)
                        if ensured_issue.state.upper() == "OPEN" and ensured_issue.status != STATUS_DONE:
                            self._set_issue_status(metadata, ensured_issue, STATUS_IN_PROGRESS)
                return

            # Eventos pull_request
            if action in {"opened", "reopened", "converted_to_draft"}:
                target = STATUS_IN_PROGRESS if ensured_pr.draft else STATUS_IN_REVIEW
                self._set_pr_status(metadata, ensured_pr, target)
                for issue in linked_issues:
                    ensured_issue = self._ensure_issue_in_project(metadata, project_issues, issue)
                    if ensured_issue.state.upper() == "OPEN" and ensured_issue.status != STATUS_DONE:
                        self._set_issue_status(metadata, ensured_issue, target)
                return

            if action == "ready_for_review" or (action == "synchronize" and not ensured_pr.draft):
                self._set_pr_status(metadata, ensured_pr, STATUS_IN_REVIEW)
                for issue in linked_issues:
                    ensured_issue = self._ensure_issue_in_project(metadata, project_issues, issue)
                    if ensured_issue.state.upper() == "OPEN" and ensured_issue.status != STATUS_DONE:
                        self._set_issue_status(metadata, ensured_issue, STATUS_IN_REVIEW)
                return

            if action == "closed":
                if ensured_pr.merged:
                    self._set_pr_status(metadata, ensured_pr, STATUS_DONE)
                    for issue in linked_issues:
                        ensured_issue = self._ensure_issue_in_project(metadata, project_issues, issue)
                        self._set_issue_status(metadata, ensured_issue, STATUS_DONE)
                        if ensured_issue.state.upper() == "OPEN":
                            self.backend.add_issue_comment(
                                self.repo,
                                ensured_issue.number,
                                f"Cerrado automáticamente al fusionar PR #{ensured_pr.number}.",
                            )
                            self.backend.update_issue(
                                self.repo,
                                ensured_issue.number,
                                state="closed",
                                state_reason="completed",
                            )
                else:
                    for issue in linked_issues:
                        ensured_issue = self._ensure_issue_in_project(metadata, project_issues, issue)
                        if ensured_issue.state.upper() != "OPEN":
                            continue
                        other_open_prs = self._find_open_prs_for_issue(
                            ensured_issue, exclude_pr_number=ensured_pr.number
                        )
                        if other_open_prs:
                            if any(not other.draft for other in other_open_prs):
                                self._set_issue_status(metadata, ensured_issue, STATUS_IN_REVIEW)
                            else:
                                self._set_issue_status(metadata, ensured_issue, STATUS_IN_PROGRESS)
                        elif ensured_issue.assignees:
                            self._set_issue_status(metadata, ensured_issue, STATUS_IN_PROGRESS)
                        else:
                            self._set_issue_status(metadata, ensured_issue, STATUS_READY)

    def _ensure_daily_issue(
        self,
        metadata: ProjectMetadata,
        project_issues: dict[int, IssueRecord],
        repo_issues: list[IssueRecord],
        day: date,
    ) -> IssueRecord:
        """Busca o crea el issue Daily para `day` y lo registra en Project v2."""
        for issue in [*project_issues.values(), *repo_issues]:
            if is_daily_issue(issue) and extract_daily_date(issue.title, issue.start_date) == day:
                ensured = self._ensure_issue_in_project(metadata, project_issues, issue, tipo_value="Daily")
                self._sync_daily_metadata_fields(metadata, ensured, day)
                return ensured

        title = format_daily_title(day)
        body = build_daily_issue_body(day)
        created = self.backend.create_issue(self.repo, title, body, ["daily", "daily:today"])
        ensured = self._ensure_issue_in_project(metadata, project_issues, created, tipo_value="Daily")
        self._sync_daily_metadata_fields(metadata, ensured, day)
        return ensured

    def _sync_daily_metadata_fields(self, metadata: ProjectMetadata, issue: IssueRecord, day: date) -> None:
        if not issue.item_id:
            return
        iso = day.isoformat()
        if issue.start_date != iso:
            if self._set_date(metadata, issue.item_id, "Fecha inicio", day):
                issue.start_date = iso
        if issue.end_date != iso:
            if self._set_date(metadata, issue.item_id, "Fecha fin", day):
                issue.end_date = iso
        dia_opt = format_dia_option(day)
        if dia_opt:
            self._set_single_select(metadata, issue.item_id, "Día", dia_opt)

    def daily_rollover(self, *, today: date | None = None) -> None:
        """Asegura el Daily de hoy y transiciona todos los issues `daily` según fecha."""
        effective_today = today or get_madrid_today()
        metadata, project_issues, _ = self.backend.load_project_snapshot(
            self.owner_type, self.owner, self.project_number
        )
        repo_issues = self.backend.list_repo_issues(self.repo)
        self._ensure_daily_issue(metadata, project_issues, repo_issues, effective_today)

        # Recombinar tras asegurar el de hoy
        combined: dict[int, IssueRecord] = {issue.number: issue for issue in repo_issues}
        for num, p_issue in project_issues.items():
            combined[num] = p_issue

        for issue in sorted(combined.values(), key=lambda item: item.number):
            if not is_daily_issue(issue):
                continue
            day = extract_daily_date(issue.title, issue.start_date)
            if day is None:
                continue

            ensured = self._ensure_issue_in_project(metadata, project_issues, issue, tipo_value="Daily")
            self._sync_daily_metadata_fields(metadata, ensured, day)

            target_status, add_lbls, rem_lbls, should_close = compute_daily_target_state(
                day,
                effective_today,
                is_closed=(ensured.state.upper() == "CLOSED"),
                labels=set(ensured.labels),
            )
            self._set_issue_status(metadata, ensured, target_status)
            if add_lbls:
                self.backend.add_labels(self.repo, ensured.number, add_lbls)
            for lbl in rem_lbls:
                self.backend.remove_label(self.repo, ensured.number, lbl)
            if should_close:
                self.backend.update_issue(self.repo, ensured.number, state="closed", state_reason="completed")

    def daily_activity(
        self,
        event_name: str,
        payload: dict[str, Any],
        *,
        today: date | None = None,
    ) -> bool:
        """Registra de forma idempotente un evento relevante en el Daily de hoy."""
        entry = format_activity_entry(event_name, payload)
        if entry is None:
            return False

        key, bullet = entry
        effective_today = today or get_madrid_today()
        metadata, project_issues, _ = self.backend.load_project_snapshot(
            self.owner_type, self.owner, self.project_number
        )
        repo_issues = self.backend.list_repo_issues(self.repo)
        daily_issue = self._ensure_daily_issue(metadata, project_issues, repo_issues, effective_today)

        new_body, changed = append_activity_to_body(daily_issue.body, key, bullet)
        if not changed:
            return False

        self.backend.update_issue(self.repo, daily_issue.number, body=new_body)
        return True

    def export_state(self, *, today: date | None = None) -> dict[str, Any]:
        """Exporta el estado del tablero y dailys en el contrato JSON compartido."""
        effective_today = today or get_madrid_today()
        _, project_issues, _ = self.backend.load_project_snapshot(self.owner_type, self.owner, self.project_number)
        repo_issues = self.backend.list_repo_issues(self.repo)
        return build_export_state(today=effective_today, project_issues=project_issues, repo_issues=repo_issues)


# ---------------------------------------------------------------------------
# CLI y degradación segura en GitHub Actions
# ---------------------------------------------------------------------------


def _write_step_summary_notice(message: str) -> None:
    print(message)
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write(f"\n> [!WARNING]\n> {message}\n")


def _check_ci_prerequisites(project_url: str, token: str) -> bool:
    missing: list[str] = []
    if not token.strip():
        missing.append("secret `ADD_TO_PROJECT_PAT` (`GH_TOKEN`)")
    if not project_url.strip():
        missing.append("variable `PROJECT_URL`")
    if missing:
        _write_step_summary_notice(
            "Automatización Kanban/Daily omitida sin error porque falta configurar: "
            + " y ".join(missing)
            + ". Configúralos en **Settings → Secrets and variables → Actions**."
        )
        return False
    return True


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Automatización Kanban y Dailys para GitHub Projects v2.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_event = subparsers.add_parser("handle-kanban-event", help="Procesa un evento de GitHub Actions.")
    p_event.add_argument("--event-name", required=True)
    p_event.add_argument("--event-path", required=True)
    p_event.add_argument("--project-url", default="")
    p_event.add_argument("--repo", required=True)
    p_event.add_argument("--today", default=None)

    p_rollover = subparsers.add_parser("daily-rollover", help="Ejecuta el rollover diario de Dailys.")
    p_rollover.add_argument("--project-url", default="")
    p_rollover.add_argument("--repo", required=True)
    p_rollover.add_argument("--today", default=None)

    p_activity = subparsers.add_parser("daily-activity", help="Registra actividad de PR/Issue en el Daily de hoy.")
    p_activity.add_argument("--event-name", required=True)
    p_activity.add_argument("--event-path", required=True)
    p_activity.add_argument("--project-url", default="")
    p_activity.add_argument("--repo", required=True)
    p_activity.add_argument("--today", default=None)

    p_export = subparsers.add_parser("export-state", help="Exporta el estado actual a JSON para sync_vault_kanban.py.")
    p_export.add_argument("--project-url", default="")
    p_export.add_argument("--repo", required=True)
    p_export.add_argument("--out", required=True)
    p_export.add_argument("--today", default=None)

    return parser


def _configure_utf8_output() -> None:
    """Fuerza UTF-8 en stdout/stderr: en Windows la salida redirigida usa cp1252 y rompe con acentos o '→'."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_output()
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    token = os.environ.get("GH_TOKEN", "").strip()
    if not _check_ci_prerequisites(args.project_url, token):
        return 0

    backend = GitHubApiClient(token)
    service = KanbanAutomationService(backend, args.project_url, args.repo)
    effective_today = get_madrid_today(args.today)

    if args.command == "handle-kanban-event":
        payload = json.loads(Path(args.event_path).read_text(encoding="utf-8"))
        service.handle_kanban_event(args.event_name, payload, today=effective_today)
        return 0

    if args.command == "daily-rollover":
        service.daily_rollover(today=effective_today)
        return 0

    if args.command == "daily-activity":
        payload = json.loads(Path(args.event_path).read_text(encoding="utf-8"))
        service.daily_activity(args.event_name, payload, today=effective_today)
        return 0

    if args.command == "export-state":
        state = service.export_state(today=effective_today)
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
