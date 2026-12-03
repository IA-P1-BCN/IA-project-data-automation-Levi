"""Pruebas unitarias para scripts/sync_vault_kanban.py."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.sync_vault_kanban import (
    AUTO_ACTIVITY_END,
    AUTO_ACTIVITY_START,
    main,
    parse_frontmatter,
    parse_github_items_payload,
    sync_vault,
)

SAMPLE_TASK_MD = """---
id: T-06
titulo: "Consultas SQL"
fase: Fase-2-SQL-ETL
prioridad: P0
responsable: Dev 2
esfuerzo_h: 4
fecha_inicio: 2026-12-02
fecha_fin: 2026-12-03
entrega_limite: "2026-12-08T23:59"
estado: in-review
dependencias:
  - T-01
tags:
  - tarea
  - fase-2
  - p0
  - in-review
---

# T-06 — Consultas SQL

> **Estado:** `in-review` · **Fase:** Fase 2

Cuerpo manual que debe permanecer intacto.
"""

SAMPLE_TASKS_MOC = """---
titulo: "MOC — Tareas y Kanban (T-01 a T-22)"
tipo: moc
area: gestion
fecha_creacion: 2026-12-02
fecha_actualizacion: 2026-12-02
entrega_limite: "2026-12-08T23:59"
tags:
  - moc
---

> - **Estado sincronizado al:** Miércoles `2026-12-02` (rama actual `fix/delay-revenue-metrics`).

- 🏠 [[MOC-Proyecto-Olist]] · 🕒 Hoy: [[2026-12-02]]

## 📊 Resumen del tablero Kanban (corte `2026-12-02`)

| Estado Kanban | Tareas | Horas | Descripción de situación actual |
| :--- | :--- | ---: | :--- |
| **`in-review`** | [[T-06]] | 4,0 h | En revisión |
| **Total** | **1 tareas** | **4,0 h** | **4,0 h Core + 0,0 h Extras** |

## 📋 Tabla maestra completa (`T-01` .. `T-22`)

| ID | Fase | Tarea | Prioridad | Responsable | Esfuerzo | Inicio → Fin | Dependencias | Estado |
| :--- | :--- | :--- | :---: | :--- | ---: | :--- | :--- | :---: |
| [[T-06]] | Fase-2-SQL-ETL | SQL | `P0` | Dev 2 | 4,0 h | `2026-12-02` → `2026-12-03` | [[T-01]] | `in-review` |
"""

SAMPLE_DAILY_02 = """---
titulo: "Daily 2026-12-02 — Miércoles (Día 2/8 — HOY)"
tipo: daily
fecha: 2026-12-02
dia_semana: Miércoles
dia_sprint: "Día 2 de 8"
dias_restantes: 6
entrega_limite: "2026-12-08T23:59"
tags:
  - daily
  - hoy
  - fase-1
---

# 📅 Daily — 2026-12-02

Contenido manual del día 2.
"""

SAMPLE_DAILY_03 = """---
title: "Daily 2026-12-03 — Jueves (Día 3/8)"
type: daily
fecha: 2026-12-03
dia_semana: Jueves
dia_sprint: "Día 3 de 8"
dias_restantes: 5
entrega_limite: "2026-12-08T23:59"
tags:
  - daily
  - fase-2
---

# 📅 Daily — 2026-12-03

Contenido manual del día 3.

## 🔗 Referencias del día
- Tareas planificadas: [[T-06]]
"""

SAMPLE_DAILIES_MOC = """---
titulo: "MOC — Dailies y Checkpoints (01/12 – 08/12)"
tipo: moc
area: seguimiento
fecha_creacion: 2026-12-02
entrega_limite: "2026-12-08T23:59"
tags:
  - moc
---

> - **HOY:** Miércoles `2026-12-02` → [[2026-12-02]] (**6 días restantes** hasta la entrega).

## 🗓️ Índice cronológico del sprint (Día 1 al Día 8)

| Día | Fecha | Día semana | Cuenta regresiva | Nota Daily | Foco y Checkpoint de cierre | Tareas clave |
| :---: | :---: | :--- | :---: | :--- | :--- | :--- |
| **Día 2** | `2026-12-02` | **Miércoles (HOY)** | **`-6 días`** | [[2026-12-02]] | Implantación Obsidian | [[T-03]] |
| **Día 3** | `2026-12-03` | Jueves | `-5 días` | [[2026-12-03]] | Cierre SQL | [[T-06]] |

```dataview
TABLE fecha AS "Fecha", dia_semana AS "Día", dia_sprint AS "Sprint", dias_restantes AS "Cuenta atrás"
FROM "04-Dailies"
WHERE type = "daily"
SORT fecha ASC
```
"""


class TestSyncVaultKanban(unittest.TestCase):
    """Pruebas de sincronizacion idempotente del vault Obsidian."""

    def _create_sample_vault(self, root: Path) -> Path:
        vault = root / "obsidian-vault"
        task_dir = vault / "03-Tareas" / "Fase-2-SQL-ETL"
        daily_dir = vault / "04-Dailies"
        task_dir.mkdir(parents=True)
        daily_dir.mkdir(parents=True)

        (task_dir / "T-06.md").write_text(SAMPLE_TASK_MD, encoding="utf-8")
        (vault / "03-Tareas" / "MOC-Tareas-y-Kanban.md").write_text(SAMPLE_TASKS_MOC, encoding="utf-8")
        (daily_dir / "2026-12-02.md").write_text(SAMPLE_DAILY_02, encoding="utf-8")
        (daily_dir / "2026-12-03.md").write_text(SAMPLE_DAILY_03, encoding="utf-8")
        (daily_dir / "MOC-Dailies-y-Checkpoints.md").write_text(SAMPLE_DAILIES_MOC, encoding="utf-8")
        return vault

    def test_sync_tasks_and_dailies_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = self._create_sample_vault(Path(tmp))
            state = {
                "today": "2026-12-03",
                "tasks": {
                    "T-06": {"status": "done", "github_issue": 10},
                },
                "dailies": {
                    "2026-12-02": {"status": "done", "github_issue": 49, "activities": []},
                    "2026-12-03": {
                        "status": "in-progress",
                        "github_issue": 50,
                        "activities": ["PR #46 fusionado en main", "Issue #10 cerrada"],
                    },
                },
            }

            sync_vault(vault, state, "2026-12-03")
            first_task = (vault / "03-Tareas" / "Fase-2-SQL-ETL" / "T-06.md").read_text(encoding="utf-8")
            first_daily_03 = (vault / "04-Dailies" / "2026-12-03.md").read_text(encoding="utf-8")
            first_moc_tasks = (vault / "03-Tareas" / "MOC-Tareas-y-Kanban.md").read_text(encoding="utf-8")
            first_moc_dailies = (vault / "04-Dailies" / "MOC-Dailies-y-Checkpoints.md").read_text(encoding="utf-8")

            # Segunda ejecucion: debe producir exactamente el mismo resultado
            sync_vault(vault, state, "2026-12-03")
            self.assertEqual(
                first_task,
                (vault / "03-Tareas" / "Fase-2-SQL-ETL" / "T-06.md").read_text(encoding="utf-8"),
            )
            self.assertEqual(
                first_daily_03,
                (vault / "04-Dailies" / "2026-12-03.md").read_text(encoding="utf-8"),
            )
            self.assertEqual(
                first_moc_tasks,
                (vault / "03-Tareas" / "MOC-Tareas-y-Kanban.md").read_text(encoding="utf-8"),
            )
            self.assertEqual(
                first_moc_dailies,
                (vault / "04-Dailies" / "MOC-Dailies-y-Checkpoints.md").read_text(encoding="utf-8"),
            )

            # Verificar frontmatter y cuerpo manual de T-06
            entries, body = parse_frontmatter(first_task)
            meta = dict(entries)
            self.assertEqual(meta["tipo"], "tarea")
            self.assertEqual(meta["estado"], "done")
            self.assertEqual(meta["github_issue"], "10")
            self.assertIn("done", meta["tags"])
            self.assertNotIn("in-review", meta["tags"])
            self.assertIn("> **Estado:** `done` · **Fase:** Fase 2", body)
            self.assertIn("Cuerpo manual que debe permanecer intacto.", body)

            # Verificar tag `hoy` movido del 02 al 03, normalizacion type -> tipo y bloque AUTO-ACTIVITY
            daily_02_meta = dict(
                parse_frontmatter((vault / "04-Dailies" / "2026-12-02.md").read_text(encoding="utf-8"))[0]
            )
            daily_03_meta = dict(parse_frontmatter(first_daily_03)[0])
            self.assertEqual(daily_02_meta["tipo"], "daily")
            self.assertNotIn("hoy", daily_02_meta["tags"])
            self.assertEqual(daily_02_meta["estado"], "done")
            self.assertEqual(daily_03_meta["tipo"], "daily")
            self.assertNotIn("type", daily_03_meta)
            self.assertIn("hoy", daily_03_meta["tags"])
            self.assertEqual(daily_03_meta["estado"], "in-progress")
            self.assertEqual(daily_03_meta["github_issue"], "50")
            self.assertIn(AUTO_ACTIVITY_START, first_daily_03)
            self.assertIn("- PR #46 fusionado en main", first_daily_03)
            self.assertIn(AUTO_ACTIVITY_END, first_daily_03)
            self.assertIn("Contenido manual del día 3.", first_daily_03)

            # Verificar MOCs actualizados
            self.assertIn("Hoy: [[2026-12-03]]", first_moc_tasks)
            self.assertIn("| **`done`** | [[T-06]] | 4,0 h |", first_moc_tasks)
            self.assertIn("| [[T-06]] | Fase-2-SQL-ETL | SQL | `P0` | Dev 2 | 4,0 h |", first_moc_tasks)
            self.assertIn("`done` |", first_moc_tasks)
            self.assertIn("Jueves `2026-12-03` → [[2026-12-03]] (**5 días restantes**", first_moc_dailies)
            expected_row = (
                "| **Día 3** | `2026-12-03` | **Jueves (HOY)** | **`-5 días`** | [[2026-12-03]] | `in-progress` |"
            )
            self.assertIn(expected_row, first_moc_dailies)
            self.assertIn('estado AS "Estado"', first_moc_dailies)
            self.assertIn('WHERE tipo = "daily"', first_moc_dailies)

    def test_parse_github_items_payload_and_cli(self) -> None:
        gh_payload = {
            "items": [
                {
                    "title": "[T-01] Definicion de grano",
                    "status": "Done",
                    "content": {"type": "Issue", "number": 27},
                },
                {
                    "title": "[Daily] 2026-12-03 — Día 3/8",
                    "status": "In Progress",
                    "content": {"type": "Issue", "number": 50},
                },
                {
                    "title": "PR ignorado",
                    "status": "In Review",
                    "content": {"type": "PullRequest", "number": 99},
                },
            ]
        }
        parsed = parse_github_items_payload(gh_payload)
        self.assertEqual(parsed["tasks"]["T-01"], {"status": "done", "github_issue": 27})
        self.assertEqual(
            parsed["dailies"]["2026-12-03"],
            {"status": "in-progress", "github_issue": 50, "activities": []},
        )

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = self._create_sample_vault(root)
            state_path = root / "state.json"
            state_path.write_text(
                json.dumps(
                    {
                        "today": "2026-12-03",
                        "tasks": {"T-06": {"status": "in-progress", "github_issue": 10}},
                        "dailies": {"2026-12-03": {"status": "in-progress", "github_issue": 50, "activities": []}},
                    }
                ),
                encoding="utf-8",
            )
            exit_code = main(["--state-json", str(state_path), "--vault-dir", str(vault), "--today", "2026-12-03"])
            self.assertEqual(exit_code, 0)
            task_meta = dict(
                parse_frontmatter((vault / "03-Tareas" / "Fase-2-SQL-ETL" / "T-06.md").read_text(encoding="utf-8"))[0]
            )
            self.assertEqual(task_meta["estado"], "in-progress")

            with patch("scripts.sync_vault_kanban.fetch_github_project_state", return_value=parsed):
                exit_gh = main(["--from-github", "--vault-dir", str(vault), "--today", "2026-12-03"])
                self.assertEqual(exit_gh, 0)


if __name__ == "__main__":
    unittest.main()
