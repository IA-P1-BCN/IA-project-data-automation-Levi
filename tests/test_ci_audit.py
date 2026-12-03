"""Pruebas unitarias para la auditoría del Segundo Cerebro Obsidian en scripts/ci_audit.py."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.ci_audit import PROJECT_ROOT, audit_obsidian_vault


class TestObsidianVaultAudit(unittest.TestCase):
    """Verifica las reglas de integridad YAML, wikilinks y coherencia de estado."""

    def _create_valid_vault_repo(self, root: Path) -> Path:
        (root / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
        (root / "CLAUDE.md").write_text("# Claude\n", encoding="utf-8")

        vault = root / "obsidian-vault"
        (vault / "00-Home").mkdir(parents=True)
        (vault / "01-Arquitectura-y-Conocimiento").mkdir(parents=True)
        (vault / "02-Decisiones-ADR").mkdir(parents=True)
        (vault / "03-Tareas" / "Fase-1-Setup").mkdir(parents=True)
        (vault / "04-Dailies").mkdir(parents=True)

        (vault / "00-Home" / "MOC-Proyecto-Olist.md").write_text(
            "---\ntipo: moc\ntitulo: Hub\n---\n\n[[T-01]] · [[ADR-001]] · [[2026-12-03]]\n",
            encoding="utf-8",
        )
        (vault / "01-Arquitectura-y-Conocimiento" / "MOC-Arquitectura.md").write_text(
            "---\ntipo: moc\ntitulo: Arq\n---\n\n[[MOC-Proyecto-Olist]]\n",
            encoding="utf-8",
        )
        (vault / "02-Decisiones-ADR" / "MOC-Decisiones.md").write_text(
            "---\ntipo: moc\ntitulo: ADR MOC\n---\n\n[[ADR-001]]\n",
            encoding="utf-8",
        )
        (vault / "02-Decisiones-ADR" / "ADR-001.md").write_text(
            "---\nid: ADR-001\ntipo: adr\nestado: aceptada\nfecha: 2026-12-01\n---\n\nOK\n",
            encoding="utf-8",
        )
        (vault / "03-Tareas" / "MOC-Tareas-y-Kanban.md").write_text(
            "---\ntipo: moc\ntitulo: Kanban\n---\n\n[[T-01]]\n",
            encoding="utf-8",
        )
        (vault / "03-Tareas" / "Fase-1-Setup" / "T-01.md").write_text(
            "---\nid: T-01\ntipo: tarea\nestado: done\n---\n\n> **Estado:** `done` · OK\n",
            encoding="utf-8",
        )
        (vault / "04-Dailies" / "MOC-Dailies-y-Checkpoints.md").write_text(
            "---\ntipo: moc\ntitulo: Dailies\n---\n\n[[2026-12-03]]\n",
            encoding="utf-8",
        )
        (vault / "04-Dailies" / "2026-12-03.md").write_text(
            "---\ntipo: daily\nfecha: 2026-12-03\nestado: in-progress\n---\n\nHoy\n",
            encoding="utf-8",
        )
        return root

    def test_valid_vault_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self._create_valid_vault_repo(Path(tmp))
            self.assertEqual(audit_obsidian_vault(repo), [])

    def test_broken_wikilink_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self._create_valid_vault_repo(Path(tmp))
            moc = repo / "obsidian-vault" / "00-Home" / "MOC-Proyecto-Olist.md"
            moc.write_text(moc.read_text(encoding="utf-8") + "\n[[Nota-Inexistente]]\n", encoding="utf-8")
            issues = audit_obsidian_vault(repo)
            self.assertTrue(any("wikilink roto [[Nota-Inexistente]]" in item for item in issues))

    def test_english_yaml_keys_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self._create_valid_vault_repo(Path(tmp))
            adr = repo / "obsidian-vault" / "02-Decisiones-ADR" / "ADR-001.md"
            adr.write_text(
                "---\nid: ADR-001\ntype: adr\nstatus: accepted\ndate: 2026-12-01\n---\n",
                encoding="utf-8",
            )
            issues = audit_obsidian_vault(repo)
            self.assertTrue(any("claves YAML en inglés prohibidas" in item for item in issues))

    def test_task_status_mismatch_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self._create_valid_vault_repo(Path(tmp))
            t01 = repo / "obsidian-vault" / "03-Tareas" / "Fase-1-Setup" / "T-01.md"
            t01.write_text(
                "---\nid: T-01\ntipo: tarea\nestado: done\n---\n\n> **Estado:** `in-progress` · Desfasado\n",
                encoding="utf-8",
            )
            issues = audit_obsidian_vault(repo)
            self.assertTrue(any("desajuste de estado" in item for item in issues))

    def test_real_repository_vault_audit_passes(self) -> None:
        self.assertEqual(audit_obsidian_vault(PROJECT_ROOT), [])


if __name__ == "__main__":
    unittest.main()
