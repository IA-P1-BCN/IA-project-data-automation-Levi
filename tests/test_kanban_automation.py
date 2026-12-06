"""Suite de pruebas unitarias para `.github/scripts/kanban_automation.py` (sin red ni gh CLI)."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from typing import Any
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = PROJECT_ROOT / ".github" / "scripts" / "kanban_automation.py"

_SPEC = importlib.util.spec_from_file_location("kanban_automation", SCRIPT_PATH)
assert _SPEC is not None and _SPEC.loader is not None
ka = importlib.util.module_from_spec(_SPEC)
sys.modules["kanban_automation"] = ka
_SPEC.loader.exec_module(ka)


class FakeGitHubBackend:
    """Backend en memoria para probar KanbanAutomationService sin llamadas de red."""

    def __init__(self) -> None:
        self.project_id = "PVT_test"
        self.fields: dict[str, dict[str, Any]] = {
            "Status": {
                "id": "FLD_STATUS",
                "name": "Status",
                "dataType": "SINGLE_SELECT",
                "options": {
                    "Backlog": "OPT_BACKLOG",
                    "Ready": "OPT_READY",
                    "In Progress": "OPT_IN_PROGRESS",
                    "In Review": "OPT_IN_REVIEW",
                    "Done": "OPT_DONE",
                },
            },
            "Tipo": {
                "id": "FLD_TIPO",
                "name": "Tipo",
                "dataType": "SINGLE_SELECT",
                "options": {
                    "Tarea": "OPT_TAREA",
                    "Daily": "OPT_DAILY",
                },
            },
            "Día": {
                "id": "FLD_DIA",
                "name": "Día",
                "dataType": "SINGLE_SELECT",
                "options": {f"Día {i} (0{i}/12)": f"OPT_DIA_{i}" for i in range(1, 9)},
            },
            "Fecha inicio": {"id": "FLD_START", "name": "Fecha inicio", "dataType": "DATE", "options": {}},
            "Fecha fin": {"id": "FLD_END", "name": "Fecha fin", "dataType": "DATE", "options": {}},
        }
        self.issues: dict[int, Any] = {}
        self.prs: dict[int, Any] = {}
        self.comments: list[tuple[int, str]] = []
        self._next_issue_number = 100
        self._next_item_seq = 1

    def add_issue(self, issue: Any, *, in_project: bool = True) -> None:
        if in_project and not issue.item_id:
            issue.item_id = f"PVTI_issue_{issue.number}"
        self.issues[issue.number] = issue

    def add_pr(self, pr: Any, *, in_project: bool = True) -> None:
        if in_project and not pr.item_id:
            pr.item_id = f"PVTI_pr_{pr.number}"
        self.prs[pr.number] = pr

    def _option_name(self, field_id: str, option_id: str) -> str:
        for fld in self.fields.values():
            if fld["id"] == field_id:
                for opt_name, opt_val in fld["options"].items():
                    if opt_val == option_id:
                        return opt_name
        raise KeyError(f"Option {option_id} not found for field {field_id}")

    def load_project_snapshot(
        self, owner_type: str, owner: str, project_number: int
    ) -> tuple[Any, dict[int, Any], dict[int, Any]]:
        metadata = ka.ProjectMetadata(project_id=self.project_id, title="Test Board", fields=self.fields)
        proj_issues = {num: item for num, item in self.issues.items() if item.item_id}
        proj_prs = {num: item for num, item in self.prs.items() if item.item_id}
        return metadata, proj_issues, proj_prs

    def list_repo_issues(self, repo: str) -> list[Any]:
        return list(self.issues.values())

    def list_open_pull_requests(self, repo: str) -> list[Any]:
        return [pr for pr in self.prs.values() if pr.state.upper() == "OPEN"]

    def get_issue(self, repo: str, number: int) -> Any:
        if number not in self.issues:
            raise RuntimeError(f"GitHub API HTTP 404: issue {number}")
        return self.issues[number]

    def get_pull_request(self, repo: str, number: int) -> Any:
        if number not in self.prs:
            raise RuntimeError(f"GitHub API HTTP 404: pr {number}")
        return self.prs[number]

    def add_item_to_project(self, project_id: str, content_id: str) -> str:
        for item in [*self.issues.values(), *self.prs.values()]:
            if item.node_id == content_id:
                if not item.item_id:
                    item.item_id = f"PVTI_auto_{self._next_item_seq}"
                    self._next_item_seq += 1
                return item.item_id
        new_id = f"PVTI_auto_{self._next_item_seq}"
        self._next_item_seq += 1
        return new_id

    def set_single_select_field(self, project_id: str, item_id: str, field_id: str, option_id: str) -> None:
        name = self._option_name(field_id, option_id)
        for item in [*self.issues.values(), *self.prs.values()]:
            if item.item_id != item_id:
                continue
            if field_id == "FLD_STATUS":
                item.status = name
            elif field_id == "FLD_TIPO" and hasattr(item, "tipo"):
                item.tipo = name

    def set_date_field(self, project_id: str, item_id: str, field_id: str, iso_date: str) -> None:
        for issue in self.issues.values():
            if issue.item_id != item_id:
                continue
            if field_id == "FLD_START":
                issue.start_date = iso_date
            elif field_id == "FLD_END":
                issue.end_date = iso_date

    def create_issue(self, repo: str, title: str, body: str, labels: list[str]) -> Any:
        num = self._next_issue_number
        self._next_issue_number += 1
        created = ka.IssueRecord(
            number=num,
            node_id=f"I_node_{num}",
            title=title,
            body=body,
            state="OPEN",
            labels=list(labels),
        )
        self.issues[num] = created
        return created

    def update_issue(
        self,
        repo: str,
        number: int,
        *,
        state: str | None = None,
        state_reason: str | None = None,
        body: str | None = None,
    ) -> None:
        issue = self.issues[number]
        if state is not None:
            issue.state = state.upper()
        if state_reason is not None:
            issue.state_reason = state_reason.lower()
        if body is not None:
            issue.body = body

    def add_issue_comment(self, repo: str, number: int, body: str) -> None:
        self.comments.append((number, body))

    def add_labels(self, repo: str, number: int, labels: list[str]) -> None:
        issue = self.issues[number]
        for lbl in labels:
            if lbl not in issue.labels:
                issue.labels.append(lbl)

    def remove_label(self, repo: str, number: int, label: str) -> None:
        issue = self.issues[number]
        issue.labels = [lbl for lbl in issue.labels if lbl != label]


class TestPureHelpers(unittest.TestCase):
    """Pruebas unitarias de funciones puras (parsing, extracción, formateo)."""

    def test_parse_project_url(self) -> None:
        self.assertEqual(
            ka.parse_project_url("https://github.com/orgs/IA-P1-BCN/projects/70"),
            ("organization", "IA-P1-BCN", 70),
        )
        self.assertEqual(
            ka.parse_project_url("https://github.com/users/levifvy/projects/5/views/1"),
            ("user", "levifvy", 5),
        )
        with self.assertRaises(ValueError):
            ka.parse_project_url("https://github.com/IA-P1-BCN/repo")

    def test_extract_task_ids(self) -> None:
        text = "feat/t-06_sql-queries and [T-01] plus T-22, ignore T-00 T-23 T-010 AT-05"
        self.assertEqual(ka.extract_task_ids(text), ["T-06", "T-01", "T-22"])

    def test_extract_closing_and_branch_issues(self) -> None:
        body = "Resumen\nCloses #27\nFixes: #31, #32\nVer #99 sin keyword."
        self.assertEqual(ka.extract_closing_issue_numbers(body), [27, 31, 32])
        self.assertEqual(ka.extract_branch_issue_numbers("feat/issue-42-fix"), [42])
        self.assertEqual(ka.extract_branch_issue_numbers("fix/issue_7"), [7])

    def test_pr_task_ids_ignore_body_mentions(self) -> None:
        nums, tasks = ka.extract_pr_references(
            head_ref="fix/t-06_ajuste-sql",
            title="fix: ajustar consulta de entregas",
            body="Contexto: no afecta a T-18 ni T-19.\nCloses #31",
        )
        self.assertEqual(tasks, ["T-06"])
        self.assertEqual(nums, [31])

        _, tasks_title = ka.extract_pr_references(head_ref="fix/varios", title="[T-12] Filtros", body="Ver T-13")
        self.assertEqual(tasks_title, ["T-12"])

    def test_daily_formatting_and_activity_idempotency(self) -> None:
        day = date(2026, 12, 3)
        self.assertEqual(ka.format_daily_title(day), "[Daily] 2026-12-03 — Día 3/8")
        self.assertEqual(ka.format_dia_option(day), "Día 3 (03/12)")
        self.assertEqual(ka.format_daily_title(date(2026, 12, 10)), "[Daily] 2026-12-10")
        self.assertIsNone(ka.format_dia_option(date(2026, 12, 10)))

        body = ka.build_daily_issue_body(day)
        new_body, changed1 = ka.append_activity_to_body(body, "pr-48-merged", "- PR #48 fusionado en `main`: Fix")
        self.assertTrue(changed1)
        same_body, changed2 = ka.append_activity_to_body(new_body, "pr-48-merged", "- PR #48 fusionado en `main`: Fix")
        self.assertFalse(changed2)
        self.assertEqual(new_body, same_body)
        self.assertEqual(ka.extract_activities_from_body(new_body), ["PR #48 fusionado en `main`: Fix"])


class TestBacklogTransitions(unittest.TestCase):
    """Pruebas de transiciones de Backlog en `handle_kanban_event`."""

    PROJECT_URL = "https://github.com/orgs/IA-P1-BCN/projects/70"
    REPO = "IA-P1-BCN/IA-project-data-automation-Levi"

    def setUp(self) -> None:
        self.backend = FakeGitHubBackend()
        self.service = ka.KanbanAutomationService(self.backend, self.PROJECT_URL, self.REPO)
        self.today = date(2026, 12, 3)

    def test_issues_opened_variants(self) -> None:
        self.backend.add_issue(
            ka.IssueRecord(number=10, node_id="I_10", title="[T-10] Audit", labels=["kanban"]),
            in_project=False,
        )
        self.backend.add_issue(
            ka.IssueRecord(number=11, node_id="I_11", title="[T-11] Main", labels=["kanban", "ready"]),
            in_project=False,
        )
        self.backend.add_issue(
            ka.IssueRecord(
                number=12,
                node_id="I_12",
                title="[T-12] App",
                labels=["ready"],
                assignees=["levifvy"],
            ),
            in_project=False,
        )

        # 1. Sin assignees ni ready -> Backlog
        self.service.handle_kanban_event(
            "issues",
            {
                "action": "opened",
                "issue": {
                    "number": 10,
                    "node_id": "I_10",
                    "title": "[T-10] Audit",
                    "state": "open",
                    "labels": [{"name": "kanban"}],
                    "assignees": [],
                },
            },
            today=self.today,
        )
        self.assertEqual(self.backend.issues[10].status, "Backlog")
        self.assertEqual(self.backend.issues[10].tipo, "Tarea")

        # 2. Con label ready -> Ready
        self.service.handle_kanban_event(
            "issues",
            {
                "action": "opened",
                "issue": {
                    "number": 11,
                    "node_id": "I_11",
                    "title": "[T-11] Main",
                    "state": "open",
                    "labels": [{"name": "kanban"}, {"name": "ready"}],
                    "assignees": [],
                },
            },
            today=self.today,
        )
        self.assertEqual(self.backend.issues[11].status, "Ready")

        # 3. Con assignee -> In Progress
        self.service.handle_kanban_event(
            "issues",
            {
                "action": "opened",
                "issue": {
                    "number": 12,
                    "node_id": "I_12",
                    "title": "[T-12] App",
                    "state": "open",
                    "labels": [{"name": "ready"}],
                    "assignees": [{"login": "levifvy"}],
                },
            },
            today=self.today,
        )
        self.assertEqual(self.backend.issues[12].status, "In Progress")

    def test_issue_labeled_assigned_unassigned_reopened_closed(self) -> None:
        issue = ka.IssueRecord(
            number=35,
            node_id="I_35",
            title="[T-10] Auditoría",
            status="Backlog",
            labels=["kanban"],
        )
        self.backend.add_issue(issue)

        # labeled ready desde Backlog -> Ready
        self.service.handle_kanban_event(
            "issues",
            {
                "action": "labeled",
                "label": {"name": "ready"},
                "issue": {
                    "number": 35,
                    "node_id": "I_35",
                    "title": "[T-10] Auditoría",
                    "state": "open",
                    "labels": [{"name": "kanban"}, {"name": "ready"}],
                    "assignees": [],
                },
            },
            today=self.today,
        )
        self.assertEqual(self.backend.issues[35].status, "Ready")

        # assigned -> In Progress
        self.service.handle_kanban_event(
            "issues",
            {
                "action": "assigned",
                "issue": {
                    "number": 35,
                    "node_id": "I_35",
                    "title": "[T-10] Auditoría",
                    "state": "open",
                    "labels": [{"name": "kanban"}, {"name": "ready"}],
                    "assignees": [{"login": "dev2"}],
                },
            },
            today=self.today,
        )
        self.assertEqual(self.backend.issues[35].status, "In Progress")

        # labeled ready desde In Progress NO retrocede
        self.service.handle_kanban_event(
            "issues",
            {
                "action": "labeled",
                "label": {"name": "ready"},
                "issue": {
                    "number": 35,
                    "node_id": "I_35",
                    "title": "[T-10] Auditoría",
                    "state": "open",
                    "labels": [{"name": "kanban"}, {"name": "ready"}],
                    "assignees": [{"login": "dev2"}],
                },
            },
            today=self.today,
        )
        self.assertEqual(self.backend.issues[35].status, "In Progress")

        # unassigned con PR abierto NO retrocede a Ready
        self.backend.add_pr(
            ka.PullRequestRecord(number=90, node_id="PR_90", title="[T-10] WIP", body="Closes #35", draft=True)
        )
        self.service.handle_kanban_event(
            "issues",
            {
                "action": "unassigned",
                "issue": {
                    "number": 35,
                    "node_id": "I_35",
                    "title": "[T-10] Auditoría",
                    "state": "open",
                    "labels": [{"name": "kanban"}],
                    "assignees": [],
                },
            },
            today=self.today,
        )
        self.assertEqual(self.backend.issues[35].status, "In Progress")

        # unassigned sin PR abierto -> Ready
        self.backend.prs.clear()
        self.service.handle_kanban_event(
            "issues",
            {
                "action": "unassigned",
                "issue": {
                    "number": 35,
                    "node_id": "I_35",
                    "title": "[T-10] Auditoría",
                    "state": "open",
                    "labels": [{"name": "kanban"}],
                    "assignees": [],
                },
            },
            today=self.today,
        )
        self.assertEqual(self.backend.issues[35].status, "Ready")

        # closed -> Done, reopened -> Ready
        self.service.handle_kanban_event(
            "issues",
            {
                "action": "closed",
                "issue": {
                    "number": 35,
                    "node_id": "I_35",
                    "title": "[T-10] Auditoría",
                    "state": "closed",
                    "labels": [{"name": "kanban"}],
                    "assignees": [],
                },
            },
            today=self.today,
        )
        self.assertEqual(self.backend.issues[35].status, "Done")

        self.service.handle_kanban_event(
            "issues",
            {
                "action": "reopened",
                "issue": {
                    "number": 35,
                    "node_id": "I_35",
                    "title": "[T-10] Auditoría",
                    "state": "open",
                    "labels": [{"name": "kanban"}],
                    "assignees": [],
                },
            },
            today=self.today,
        )
        self.assertEqual(self.backend.issues[35].status, "Ready")

    def test_create_branch_moves_only_from_backlog_or_ready(self) -> None:
        self.backend.add_issue(ka.IssueRecord(number=38, node_id="I_38", title="[T-16] QA", status="Ready"))
        self.backend.add_issue(ka.IssueRecord(number=39, node_id="I_39", title="[T-17] Docs", status="In Review"))

        self.service.handle_kanban_event(
            "create",
            {"ref_type": "branch", "ref": "feat/T-16-qa-e2e"},
            today=self.today,
        )
        self.assertEqual(self.backend.issues[38].status, "In Progress")

        # No retrocede desde In Review
        self.service.handle_kanban_event(
            "create",
            {"ref_type": "branch", "ref": "docs/issue-39"},
            today=self.today,
        )
        self.assertEqual(self.backend.issues[39].status, "In Review")

        # Ignora tags
        self.backend.add_issue(ka.IssueRecord(number=40, node_id="I_40", title="[T-18] Check", status="Backlog"))
        self.service.handle_kanban_event(
            "create",
            {"ref_type": "tag", "ref": "T-18"},
            today=self.today,
        )
        self.assertEqual(self.backend.issues[40].status, "Backlog")

    def test_pull_request_lifecycle_and_auto_close_on_merge(self) -> None:
        self.backend.add_issue(
            ka.IssueRecord(number=39, node_id="I_39", title="[T-17] Documentación", status="Ready", assignees=["dev1"])
        )
        self.backend.add_pr(
            ka.PullRequestRecord(
                number=51,
                node_id="PR_51",
                title="docs: readme",
                body="Closes #39",
                draft=True,
                head_ref="docs/T-17-readme",
            ),
            in_project=False,
        )

        # 1. PR abierto en draft -> In Progress
        pr_payload = {
            "number": 51,
            "node_id": "PR_51",
            "title": "docs: readme",
            "body": "Closes #39",
            "state": "open",
            "draft": True,
            "merged": False,
            "head": {"ref": "docs/T-17-readme"},
            "base": {"ref": "main"},
        }
        self.service.handle_kanban_event(
            "pull_request",
            {"action": "opened", "pull_request": pr_payload},
            today=self.today,
        )
        self.assertEqual(self.backend.prs[51].status, "In Progress")
        self.assertEqual(self.backend.issues[39].status, "In Progress")

        # 2. ready_for_review -> In Review
        pr_payload["draft"] = False
        self.service.handle_kanban_event(
            "pull_request",
            {"action": "ready_for_review", "pull_request": pr_payload},
            today=self.today,
        )
        self.assertEqual(self.backend.prs[51].status, "In Review")
        self.assertEqual(self.backend.issues[39].status, "In Review")

        # 3. changes_requested -> In Progress
        self.service.handle_kanban_event(
            "pull_request_review",
            {
                "action": "submitted",
                "review": {"state": "changes_requested"},
                "pull_request": pr_payload,
            },
            today=self.today,
        )
        self.assertEqual(self.backend.prs[51].status, "In Progress")
        self.assertEqual(self.backend.issues[39].status, "In Progress")

        # 4. synchronize no-draft -> In Review
        self.service.handle_kanban_event(
            "pull_request",
            {"action": "synchronize", "pull_request": pr_payload},
            today=self.today,
        )
        self.assertEqual(self.backend.prs[51].status, "In Review")
        self.assertEqual(self.backend.issues[39].status, "In Review")

        # 5. closed merged=True -> Done + auto-close + comment
        pr_payload["state"] = "closed"
        pr_payload["merged"] = True
        self.service.handle_kanban_event(
            "pull_request",
            {"action": "closed", "pull_request": pr_payload},
            today=self.today,
        )
        self.assertEqual(self.backend.prs[51].status, "Done")
        self.assertEqual(self.backend.issues[39].status, "Done")
        self.assertEqual(self.backend.issues[39].state, "CLOSED")
        self.assertEqual(self.backend.issues[39].state_reason, "completed")
        self.assertIn((39, "Cerrado automáticamente al fusionar PR #51."), self.backend.comments)

    def test_pull_request_closed_unmerged_returns_issue(self) -> None:
        self.backend.add_issue(
            ka.IssueRecord(number=40, node_id="I_40", title="[T-18] Cifras", status="In Review", assignees=[])
        )
        self.backend.add_issue(
            ka.IssueRecord(number=41, node_id="I_41", title="[T-19] Cierre", status="In Review", assignees=["dev1"])
        )
        pr_payload = {
            "number": 52,
            "node_id": "PR_52",
            "title": "[T-18] [T-19] WIP",
            "body": "Closes #40, #41",
            "state": "closed",
            "draft": False,
            "merged": False,
            "head": {"ref": "chore/t-18"},
            "base": {"ref": "main"},
        }
        self.service.handle_kanban_event(
            "pull_request",
            {"action": "closed", "pull_request": pr_payload},
            today=self.today,
        )
        self.assertEqual(self.backend.issues[40].status, "Ready")
        self.assertEqual(self.backend.issues[41].status, "In Progress")


class TestDailyAndExport(unittest.TestCase):
    """Pruebas del flujo Daily (`daily-rollover`, `daily-activity`, `daily` issues) y `export-state`."""

    PROJECT_URL = "https://github.com/orgs/IA-P1-BCN/projects/70"
    REPO = "IA-P1-BCN/IA-project-data-automation-Levi"

    def setUp(self) -> None:
        self.backend = FakeGitHubBackend()
        self.service = ka.KanbanAutomationService(self.backend, self.PROJECT_URL, self.REPO)
        self.today = date(2026, 12, 3)

    def test_daily_rollover_creates_today_and_transitions_all_dates(self) -> None:
        # Ayer normal (se cerrará y pasará a Done)
        self.backend.add_issue(
            ka.IssueRecord(
                number=49,
                node_id="I_49",
                title="[Daily] 2026-12-02 — Día 2/8",
                labels=["daily", "daily:today"],
                status="In Progress",
            )
        )
        # Anteayer bloqueado (queda en In Review y sin cerrar)
        self.backend.add_issue(
            ka.IssueRecord(
                number=48,
                node_id="I_48",
                title="[Daily] 2026-12-01 — Día 1/8",
                labels=["daily", "daily:blocked"],
                status="In Progress",
            )
        )
        # Mañana -> Ready
        self.backend.add_issue(
            ka.IssueRecord(
                number=51,
                node_id="I_51",
                title="[Daily] 2026-12-04 — Día 4/8",
                labels=["daily"],
                status="Backlog",
            )
        )
        # Futuro -> Backlog
        self.backend.add_issue(
            ka.IssueRecord(
                number=52,
                node_id="I_52",
                title="[Daily] 2026-12-08 — Día 8/8",
                labels=["daily"],
                status="Ready",
            )
        )

        self.service.daily_rollover(today=self.today)

        # Se creó el Daily de hoy (2026-12-03) con número 100
        today_issue = self.backend.issues[100]
        self.assertEqual(today_issue.title, "[Daily] 2026-12-03 — Día 3/8")
        self.assertEqual(today_issue.status, "In Progress")
        self.assertEqual(today_issue.tipo, "Daily")
        self.assertEqual(today_issue.start_date, "2026-12-03")
        self.assertIn("daily:today", today_issue.labels)

        # Ayer: Done, daily:done, sin daily:today, cerrada como completed
        d2 = self.backend.issues[49]
        self.assertEqual(d2.status, "Done")
        self.assertEqual(d2.state, "CLOSED")
        self.assertEqual(d2.state_reason, "completed")
        self.assertIn("daily:done", d2.labels)
        self.assertNotIn("daily:today", d2.labels)

        # Anteayer bloqueado: In Review y sigue OPEN
        d1 = self.backend.issues[48]
        self.assertEqual(d1.status, "In Review")
        self.assertEqual(d1.state, "OPEN")

        # Mañana y futuro
        self.assertEqual(self.backend.issues[51].status, "Ready")
        self.assertEqual(self.backend.issues[52].status, "Backlog")

    def test_daily_issue_events_blocked_and_closed(self) -> None:
        self.backend.add_issue(
            ka.IssueRecord(
                number=50,
                node_id="I_50",
                title="[Daily] 2026-12-03 — Día 3/8",
                labels=["daily", "daily:today"],
                status="In Progress",
            )
        )
        # labeled daily:blocked -> In Review
        self.service.handle_kanban_event(
            "issues",
            {
                "action": "labeled",
                "label": {"name": "daily:blocked"},
                "issue": {
                    "number": 50,
                    "node_id": "I_50",
                    "title": "[Daily] 2026-12-03 — Día 3/8",
                    "state": "open",
                    "labels": [{"name": "daily"}, {"name": "daily:today"}, {"name": "daily:blocked"}],
                    "assignees": [],
                },
            },
            today=self.today,
        )
        self.assertEqual(self.backend.issues[50].status, "In Review")

        # unlabeled daily:blocked -> In Progress
        self.service.handle_kanban_event(
            "issues",
            {
                "action": "unlabeled",
                "label": {"name": "daily:blocked"},
                "issue": {
                    "number": 50,
                    "node_id": "I_50",
                    "title": "[Daily] 2026-12-03 — Día 3/8",
                    "state": "open",
                    "labels": [{"name": "daily"}, {"name": "daily:today"}],
                    "assignees": [],
                },
            },
            today=self.today,
        )
        self.assertEqual(self.backend.issues[50].status, "In Progress")

        # closed -> Done + daily:done - daily:today
        self.service.handle_kanban_event(
            "issues",
            {
                "action": "closed",
                "issue": {
                    "number": 50,
                    "node_id": "I_50",
                    "title": "[Daily] 2026-12-03 — Día 3/8",
                    "state": "closed",
                    "labels": [{"name": "daily"}, {"name": "daily:today"}],
                    "assignees": [],
                },
            },
            today=self.today,
        )
        self.assertEqual(self.backend.issues[50].status, "Done")
        self.assertIn("daily:done", self.backend.issues[50].labels)
        self.assertNotIn("daily:today", self.backend.issues[50].labels)

    def test_daily_activity_and_export_state_contract(self) -> None:
        self.backend.add_issue(
            ka.IssueRecord(
                number=27,
                node_id="I_27",
                title="[T-01] Grano y KPIs",
                state="CLOSED",
                status="Done",
            )
        )
        self.backend.add_issue(
            ka.IssueRecord(
                number=50,
                node_id="I_50",
                title="[Daily] 2026-12-03 — Día 3/8",
                body=ka.build_daily_issue_body(self.today),
                labels=["daily", "daily:today"],
                status="In Progress",
            )
        )

        pr_event = {
            "action": "closed",
            "pull_request": {
                "number": 47,
                "title": "feat(etl): grano validado",
                "merged": True,
                "draft": False,
                "head": {"ref": "feat/T-09-grain"},
                "base": {"ref": "main"},
            },
        }
        changed_first = self.service.daily_activity("pull_request", pr_event, today=self.today)
        changed_second = self.service.daily_activity("pull_request", pr_event, today=self.today)
        self.assertTrue(changed_first)
        self.assertFalse(changed_second)

        # Ignora el cierre de un issue daily
        changed_daily_close = self.service.daily_activity(
            "issues",
            {
                "action": "closed",
                "issue": {"number": 50, "title": "[Daily] 2026-12-03", "labels": [{"name": "daily"}]},
            },
            today=self.today,
        )
        self.assertFalse(changed_daily_close)

        exported = self.service.export_state(today=self.today)
        self.assertEqual(exported["today"], "2026-12-03")
        self.assertEqual(
            exported["tasks"]["T-01"],
            {"status": "done", "github_issue": 27, "title": "[T-01] Grano y KPIs"},
        )
        self.assertEqual(exported["dailies"]["2026-12-03"]["status"], "in-progress")
        self.assertEqual(exported["dailies"]["2026-12-03"]["github_issue"], 50)
        self.assertEqual(
            exported["dailies"]["2026-12-03"]["activities"],
            ["PR #47 fusionado en `main`: feat(etl): grano validado"],
        )


class TestCliSafeDegradation(unittest.TestCase):
    """Verifica salida limpia (exit 0 + aviso en GITHUB_STEP_SUMMARY) si faltan secret/vars."""

    def test_missing_token_or_project_url_exits_zero_with_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            summary_file = Path(tmp) / "summary.md"
            event_file = Path(tmp) / "event.json"
            event_file.write_text(json.dumps({"action": "opened"}), encoding="utf-8")

            env_missing = {"GITHUB_STEP_SUMMARY": str(summary_file), "GH_TOKEN": ""}
            with patch.dict(os.environ, env_missing, clear=False):
                code1 = ka.main(
                    [
                        "handle-kanban-event",
                        "--event-name",
                        "issues",
                        "--event-path",
                        str(event_file),
                        "--project-url",
                        "",
                        "--repo",
                        "IA-P1-BCN/IA-project-data-automation-Levi",
                    ]
                )
                code2 = ka.main(
                    [
                        "daily-rollover",
                        "--project-url",
                        "https://github.com/orgs/IA-P1-BCN/projects/70",
                        "--repo",
                        "IA-P1-BCN/IA-project-data-automation-Levi",
                    ]
                )
                code3 = ka.main(
                    [
                        "export-state",
                        "--project-url",
                        "",
                        "--repo",
                        "IA-P1-BCN/IA-project-data-automation-Levi",
                        "--out",
                        str(Path(tmp) / "out.json"),
                    ]
                )

            self.assertEqual(code1, 0)
            self.assertEqual(code2, 0)
            self.assertEqual(code3, 0)
            summary_text = summary_file.read_text(encoding="utf-8")
            self.assertIn("ADD_TO_PROJECT_PAT", summary_text)
            self.assertIn("PROJECT_URL", summary_text)


if __name__ == "__main__":
    unittest.main()
