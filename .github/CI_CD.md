# ⚙️ Guía de CI/CD y Control de Calidad (GitHub Actions)

Este repositorio incluye una arquitectura completa de **Integración Continua (CI)** y **Entrega Continua (CD)** para evaluar automáticamente cada Pull Request y cada versión subida a `main`.

---

## 1. Workflows configurados en `.github/workflows/`

### 1.1 [`ci.yml`](./workflows/ci.yml) — `CI — Quality, Security & MySQL E2E`
Se ejecuta automáticamente en cada `push` a `main`, en cada `pull_request` hacia `main` y de forma manual (`workflow_dispatch`). Cancela ejecuciones obsoletas en la misma rama (`concurrency`) y valida **3 gates paralelos**:

| Job (Check obligatorio) | Qué evalúa | Herramientas / Scripts |
| :--- | :--- | :--- |
| **`lint-and-audit`** | Estilo PEP 8, imports ordenados, formato uniforme, archivos obligatorios del briefing, reglas de `.gitignore`, 0 secretos/CSV rastreados, reglas anti-trampa del grano en `queries/*.sql` e integridad de `obsidian-vault/` + `AGENTS.md`/`CLAUDE.md` | `ruff check .`, `ruff format --check .`, [`scripts/ci_audit.py`](../scripts/ci_audit.py) |
| **`unit-and-dashboard-tests`** | Contratos de los 4 SQL, seguridad de `src/config.py`, validación de PK/cuadre financiero, simulación de inflación ~26% (`GrainValidationError`) y renderizado Streamlit (`AppTest`) | `python -m unittest discover -s tests -v` |
| **`mysql8-e2e-grain-check`** | Levanta un contenedor real **`mysql:8.0`**, siembra las 9 tablas Olist, ejecuta `python main.py` real contra MySQL, comprueba los 4 CSV generados en `output/` y valida `dashboard/app.py` leyendo esos CSV | `mysql:8.0`, [`scripts/ci_seed_mysql.py`](../scripts/ci_seed_mysql.py), `main.py`, `AppTest` |

### 1.2 [`cd.yml`](./workflows/cd.yml) — `CD — Delivery Bundle & Release`
Se ejecuta en cada `push` a `main`, al publicar etiquetas `v*` (por ejemplo `v1.0.0`) o manualmente:

1. **`verify-and-package`:** re-ejecuta toda la batería de evaluación (Ruff + Auditoría + `unittest` + E2E MySQL 8.0), genera un informe [`EVALUATION_REPORT.md`], empaqueta únicamente el código fuente limpio mediante `git archive` (sin `.env`, `output/` ni `.venv/`), calcula `SHA256SUMS.txt` y sube el artefacto `olist-delivery-bundle` (retención 30 días) en GitHub Actions.
2. **`publish-release`:** cuando se publica un tag `v*`, crea automáticamente un **GitHub Release** adjuntando el `.tar.gz`, `SHA256SUMS.txt` y `EVALUATION_REPORT.md`.

### 1.3 [`project-kanban.yml`](./workflows/project-kanban.yml) — `Kanban & Daily Event Automation`
Se ejecuta ante eventos de `issues` (`opened`, `reopened`, `closed`, `assigned`, `unassigned`, `labeled`, `unlabeled`), `pull_request` (`opened`, `reopened`, `closed`, `ready_for_review`, `converted_to_draft`, `synchronize`), `pull_request_review` (`submitted`) y `create` (ramas, `ref_type == 'branch'`), **sin requerir la etiqueta `kanban`**:
- Ejecuta [`.github/scripts/kanban_automation.py`](./scripts/kanban_automation.py) `handle-kanban-event` para añadir tarjetas y transicionarlas automáticamente en GitHub Projects v2 usando la variable `PROJECT_URL` (`https://github.com/orgs/IA-P1-BCN/projects/70`) y el secret `ADD_TO_PROJECT_PAT`.
- Ejecuta [`.github/scripts/kanban_automation.py`](./scripts/kanban_automation.py) `daily-activity` cuando un PR pasa por `opened`/`ready_for_review`/`closed` o se cierra un issue (`closed`), registrando la actividad en el Daily correspondiente.

### 1.4 [`daily-automation.yml`](./workflows/daily-automation.yml) — `Daily Rollover & Obsidian Vault Sync`
Se ejecuta diariamente por `schedule` (`cron: "30 7 * * *"`, `07:30 UTC` / `08:30 Europe/Madrid` CET), manualmente vía `workflow_dispatch` (input opcional `today`) y en cada `push` a `main` (ignorando `obsidian-vault/**` y mensajes con `[skip ci]`):
- Ejecuta `.github/scripts/kanban_automation.py daily-rollover` para actualizar los Dailies y Project v2 al día vigente (`Europe/Madrid`).
- Exporta el estado del Project v2 (`kanban_automation.py export-state`), sincroniza el Segundo Cerebro mediante [`scripts/sync_vault_kanban.py`](../scripts/sync_vault_kanban.py) y, si hay cambios en `obsidian-vault/`, abre o actualiza un **Pull Request automático** desde la rama `chore/sync-obsidian-vault` hacia `main` (compatible con `enforce_admins: true`), intentando habilitar auto-merge (`squash --delete-branch`).

---

## 2. Cómo evaluar un repositorio o entrega desde GitHub
1. Abre la pestaña **Pull requests** → verifica que los **3 checks de CI** (`lint-and-audit`, `unit-and-dashboard-tests`, `mysql8-e2e-grain-check`) aparecen en verde ✅ antes de fusionar.
2. En la pestaña **Actions**, entra en la última ejecución de **CD — Delivery Bundle & Release**:
   - Revisa la tabla **Auditoría Automatizada de Calidad y Seguridad** en el resumen del run.
   - Descarga el artefacto **`olist-delivery-bundle`** con el paquete reproducible y su `EVALUATION_REPORT.md`.
3. Para emitir una versión oficial de entrega:
   ```bash
   git checkout main
   git pull origin main
   git tag -a v1.0.0 -m "Entrega final Olist Data Automation"
   git push origin v1.0.0
   ```

---

## 3. Reglas activas de Branch Protection sobre `main`
Configuradas en el repositorio `public` (`Settings → Branches → main`):
- ✅ **Require a pull request before merging** (`enforce_admins: true`, `0` aprobaciones requeridas en modo colaborador único — configurable a `>= 1` en equipo multi-dev).
- ✅ **Require status checks to pass before merging** (`strict: true`) marcando como obligatorios:
  - `Lint (Ruff) & Security/Contract Audit`
  - `Unit Tests, Grain Trap & Streamlit AppTest`
  - `MySQL 8.0 Real SQL, ETL & Dashboard E2E`
- ✅ **Require conversation resolution before merging**, bloqueo de `force_pushes` y bloqueo de eliminación de rama.
