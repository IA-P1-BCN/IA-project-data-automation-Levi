"""Pruebas unitarias para la auditoría de secretos y Segundo Cerebro Obsidian en scripts/ci_audit.py."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.ci_audit import PROJECT_ROOT, audit_obsidian_vault, run_audit, scan_tracked_secrets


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

    def test_done_task_with_unchecked_criteria_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self._create_valid_vault_repo(Path(tmp))
            t01 = repo / "obsidian-vault" / "03-Tareas" / "Fase-1-Setup" / "T-01.md"
            t01.write_text(
                "---\nid: T-01\ntipo: tarea\nestado: done\n---\n\n> **Estado:** `done` · OK\n\n"
                "- [x] Criterio cumplido\n- [ ] Criterio pendiente\n",
                encoding="utf-8",
            )
            issues = audit_obsidian_vault(repo)
            self.assertTrue(any("criterios de aceptación sin marcar" in item for item in issues))

            t01.write_text(
                "---\nid: T-01\ntipo: tarea\nestado: ready\n---\n\n> **Estado:** `ready` · OK\n\n"
                "- [ ] Criterio pendiente\n",
                encoding="utf-8",
            )
            self.assertEqual(audit_obsidian_vault(repo), [])

    def test_real_repository_vault_audit_passes(self) -> None:
        self.assertEqual(audit_obsidian_vault(PROJECT_ROOT), [])


class TestSecretsAudit(unittest.TestCase):
    """Verifica detección de tokens GitHub Fine-Grained PAT, DB_PASSWORD y archivos .json."""

    def test_detects_github_fine_grained_pat(self) -> None:
        token = "github_" + "pat_" + "11ABCDEFG0123456789_abcdEFGH"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "script.py").write_text(f'TOKEN = "{token}"\n', encoding="utf-8")
            hits = scan_tracked_secrets(root, ["script.py"])
            self.assertEqual(hits, ["script.py (GitHub Fine-Grained PAT)"])

    def test_detects_real_db_password_and_ignores_env_example_and_placeholders(self) -> None:
        env_key = "DB_" + "PASSWORD"
        real_secret = f"{env_key}=RealSecretValue123"
        safe_lines = "\n".join(
            [
                f"# {env_key}=CommentedSecret999",
                f"{env_key}=",
                f'{env_key}=""',
                f"{env_key}=tu_password_mysql",
                f"{env_key}=ci_olist_pass",
                f"{env_key}=pwd",
                f"{env_key}=test",
                f"{env_key}=root",
                f"{env_key}=<tu_password>",
                f"{env_key}=${{DB_PASSWORD}}",
                f"{env_key}=${{{{ secrets.DB_PASSWORD }}}}",
            ]
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env.example").write_text(f"{real_secret}\n", encoding="utf-8")
            (root / "docs.md").write_text(safe_lines + "\n", encoding="utf-8")
            (root / "leak.py").write_text(f"{real_secret}\n", encoding="utf-8")

            hits = scan_tracked_secrets(root, [".env.example", "docs.md", "leak.py"])
            self.assertEqual(hits, ["leak.py (DB_PASSWORD)"])

    def test_scans_inside_json_files(self) -> None:
        token = "github_" + "pat_" + "JSONToken0123456789_abcdefgh"
        env_key = "DB_" + "PASSWORD"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "secrets.json").write_text(
                json.dumps({"token": token, "env": f"{env_key}=RealSecretValue123"}),
                encoding="utf-8",
            )
            (root / "safe.json").write_text(
                json.dumps({"env": f"{env_key}=tu_password_mysql", "empty": f"{env_key}="}),
                encoding="utf-8",
            )

            hits = scan_tracked_secrets(root, ["secrets.json", "safe.json"])
            self.assertEqual(
                hits,
                [
                    "secrets.json (GitHub Fine-Grained PAT)",
                    "secrets.json (DB_PASSWORD)",
                ],
            )

    def test_real_repository_secrets_audit_has_no_false_positives(self) -> None:
        self.assertEqual(scan_tracked_secrets(PROJECT_ROOT), [])
        checks, failures = run_audit()
        self.assertEqual(failures, [])
        self.assertTrue(all(status == "PASS" for _, status, _ in checks))


if __name__ == "__main__":
    unittest.main()
