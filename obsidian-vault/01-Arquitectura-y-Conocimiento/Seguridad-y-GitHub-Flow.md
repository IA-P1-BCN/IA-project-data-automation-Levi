---
titulo: "Seguridad, Higiene Git y GitHub Flow"
tipo: governance
area: arquitectura
estado: activo
fecha_creacion: "2026-12-02"
fecha_actualizacion: "2026-12-03"
entrega_limite: "2026-12-08T23:59"
tags:
  - seguridad
  - git
  - github-flow
  - kanban
---

# Seguridad, Higiene Git y GitHub Flow

> [!CAUTION] Regla de oro de credenciales y artefactos
> Nunca se debe subir `.env`, contraseñas de MySQL, archivos CSV de `output/` ni descargas crudas de `kaggle/` al historial de Git. Toda configuración local se apoya en `.env.example` y se verifica automáticamente en CI con `scripts/ci_audit.py`.

## 1. Gestión segura de configuración y `.gitignore`

- **Plantilla versionada (`.env.example`):** define `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` y `OUTPUT_DIR`.
- **Exclusiones en `.gitignore`:**
  - Secretos: `.env`, `.env.*` (con excepción `!.env.example`).
  - Datos y artefactos: `output/`, `kaggle/`.
  - Entornos e IDEs: `.venv/`, `venv/`, `env/`, `Query-Uv/`, `.idea/`, `.vscode/`, `.mcp.json`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.DS_Store`, `Thumbs.db`.
- **Protección en memoria:** `DatabaseConfig.password` usa `field(repr=False)` en `src/config.py`, verificado por `TestConfigSecurity`.
- **Empaquetado limpio en CD:** `cd.yml` usa `git archive` sobre `HEAD`, garantizando que ningún archivo ignorado o temporal entre en `olist-delivery-bundle`.

## 2. Metodología GitHub Flow sobre `main`

- **Única rama permanente (`main`):** no existe rama `develop`; `main` debe permanecer siempre estable, auditable y ejecutable en repositorio `public`.
- **Ramas temáticas cortas:** todo desarrollo parte de `main` usando prefijos claros (`feat/...`, `docs/...`, `chore/...`, `fix/...`).
- **Branch Protection activa sobre `main`:** `enforce_admins: true` (prohibidos los commits/pushes directos a `main`, incluso para administradores), `allow_force_pushes: false`, `allow_deletions: false`, `required_conversation_resolution: true`, **`0` aprobaciones requeridas en modo colaborador único** (configurable a `>= 1` en equipo multi-dev) y **3 checks obligatorios de CI** con `strict: true` (`Lint (Ruff) & Security/Contract Audit`, `Unit Tests, Grain Trap & Streamlit AppTest` y `MySQL 8.0 Real SQL, ETL & Dashboard E2E`).
- **Limpieza tras merge:** fusión limpia (squash o merge commit) y borrado automático de la rama temática (`delete_branch_on_merge: true`).

## 3. Automatización Kanban, Agentes y Dailys en GitHub

- **Protocolo para agentes (`AGENTS.md` / `CLAUDE.md`):** conecta `obsidian-vault/` como Segundo Cerebro con `agent-logs/registro-acciones.md` y es verificado por el control #6 de `scripts/ci_audit.py` (esquema YAML en español, `0` wikilinks rotos y coherencia de estado).
- **`.github/workflows/project-kanban.yml` (`Kanban & Daily Event Automation`):** ejecuta `.github/scripts/kanban_automation.py` cuando `vars.PROJECT_URL` y `secrets.ADD_TO_PROJECT_PAT` están configurados:
  - **`handle-kanban-event`:** responde a eventos de `issues`, `pull_request`, `pull_request_review` (`submitted`) y `create` (creación de ramas) para añadir y transicionar tarjetas en GitHub Projects v2 **sin requerir etiqueta `kanban`**.
  - **`daily-activity`:** registra en el Daily correspondiente la apertura, marcado `ready_for_review` o cierre de PRs y el cierre de issues.
- **`.github/workflows/daily-automation.yml` (`Daily Rollover & Obsidian Vault Sync`):** se ejecuta diariamente por `schedule` (`cron: "30 7 * * *"`), manualmente (`workflow_dispatch`) o en `push` a `main` (ignorando `obsidian-vault/**` y `[skip ci]`):
  - Ejecuta `kanban_automation.py daily-rollover` y `export-state`, sincroniza `obsidian-vault/` con `scripts/sync_vault_kanban.py` y abre/actualiza un **Pull Request automático** desde `chore/sync-obsidian-vault` hacia `main` (compatible con `enforce_admins: true`, con intento seguro de `gh pr merge --auto --squash --delete-branch`).
- La configuración inicial de etiquetas, 22 issues (`T-01`..`T-22`) y vistas Kanban se automatiza mediante `scripts/setup_github_kanban.ps1` y se documenta en `.github/KANBAN_VIEWS.md` y `.github/CI_CD.md`.

## Notas relacionadas

- Gates de verificación en CI/CD: [[CI-CD-y-Calidad]]
- Decisiones arquitectónicas: [[ADR-004-GitHub-Flow-y-CI-CD-MySQL8]] · [[ADR-006-Integracion-Agentes-Branch-Protection-y-Obsidian-Vivo]]
- Gestión de tareas y tablero interno: [[MOC-Tareas-y-Kanban]] · [[Roadmap-Entrega-2026-12-08]]
- Tareas vinculadas: [[T-02]], [[T-16]], [[T-19]]
- Volver al índice: [[MOC-Arquitectura]]
