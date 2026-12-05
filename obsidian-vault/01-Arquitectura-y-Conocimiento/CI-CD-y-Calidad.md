---
titulo: "CI/CD, Auditoría y Suite de Calidad"
tipo: quality
area: arquitectura
estado: activo
fecha_creacion: "2026-12-02"
fecha_actualizacion: "2026-12-05"
entrega_limite: "2026-12-08T23:59"
tags:
  - ci-cd
  - github-actions
  - ruff
  - unittest
  - apptest
  - mysql8
---

# CI/CD, Auditoría y Suite de Calidad

> [!INFO] Gates automatizados en cada PR y push a `main`
> El repositorio implementa validación continua en `.github/workflows/ci.yml` y empaquetado de entrega en `.github/workflows/cd.yml`, respaldados por el linter Ruff (`pyproject.toml`), el auditor `scripts/ci_audit.py` y las pruebas QA en `tests/test_pipeline.py`.

## 1. Workflow de Integración Continua (`.github/workflows/ci.yml`)

Se dispara en `push` a `main`, `pull_request` hacia `main` y `workflow_dispatch`, con `concurrency` para cancelar ejecuciones obsoletas en la misma rama. Ejecuta **3 jobs paralelos**:

| Job | Entorno | Comandos ejecutados | Qué garantiza |
| :--- | :--- | :--- | :--- |
| `lint-and-audit` | Python 3.12 | `ruff check .`, `ruff format --check .`, `python scripts/ci_audit.py --summary-file audit_summary.md` | Estilo PEP 8/Ruff (`line-length = 120`, reglas `E, F, I, W, UP, B`), estructura, higiene Git y contratos SQL |
| `unit-and-dashboard-tests` | Python 3.12 | `python -m unittest discover -s tests -v` | Contratos SQL, seguridad de `DatabaseConfig`, grano/reconciliación, rollback atómico y `AppTest` de Streamlit |
| `mysql8-e2e-grain-check` | Python 3.12 + servicio `mysql:8.0` | `python scripts/ci_seed_mysql.py`, `python main.py`, script `AppTest` sobre `dashboard/app.py` | Ejecución real de las 4 queries SQL contra MySQL 8.0, generación de 4 CSV en `output/` y renderizado completo del dashboard |

## 2. Auditoría automatizada (`scripts/ci_audit.py`)

Verifica **6 controles deterministas** (y opcionalmente escribe la tabla Markdown con `--summary-file`), cubiertos por `tests/test_ci_audit.py`:
1. **Estructura obligatoria (`REQUIRED_FILES`):** comprueba la presencia de los 17 archivos esenciales del proyecto (`main.py`, `src/*`, `queries/*.sql`, `dashboard/*`, `README.md`, `.env.example`, `requirements.txt`, `.gitignore`, `docs/*`, `tests/test_pipeline.py`).
2. **Reglas `.gitignore`:** verifica que `.env` y `output/` estén explícitamente excluidos.
3. **Higiene Git (`git ls-files`):** falla si hay archivos rastreados como `.env`, `.env.*` (salvo `.env.example`), `output/`, `kaggle/`, `.venv/` o `dist/`.
4. **Escaneo de credenciales (`scan_tracked_secrets`):** invocado desde `run_audit()`, inspecciona archivos rastreados con extensión en `TEXT_SCAN_EXTENSIONS` (`.py`, `.sql`, `.md`, `.yml`, `.yaml`, `.toml`, `.txt`, `.example`, `.ps1`, `.json`) y `.env.example` en busca de `SECRET_PATTERNS` (tokens de GitHub `gho_`, `ghp_` y Fine-Grained PAT `github_pat_`, claves AWS `AKIA...` y bloques de clave privada). Además, mediante `_has_real_db_password_assignment` y `_is_ignored_db_password_value`, detecta asignaciones reales `DB_PASSWORD=` fuera de `.env.example`, ignorando líneas vacías o comentadas (`#`, `//`, `--`), referencias/plantillas (`<...>`, `${...}`, `{{...}}`, `$VAR`) y placeholders conocidos (`KNOWN_DB_PASSWORD_PLACEHOLDERS`).
5. **Contratos SQL anti-trampa:** tras eliminar comentarios `--`, exige `WITH` en los 4 `.sql` y prohíbe cualquier referencia a `order_payments` en `catalogo_productos.sql` y `vendedores.sql`.
6. **Segundo Cerebro Obsidian y reglas de agentes (`audit_obsidian_vault`):** exige `AGENTS.md`, `CLAUDE.md` y los 5 MOCs del vault; valida frontmatter YAML en español (`tipo` obligatorio y prohibición de claves inglesas `title`/`type`/`status`/`created`/`updated`/`date`); exige `0` wikilinks rotos y coherencia de `estado` en tareas `T-XX.md`, ADRs y dailies.

## 3. Suite de pruebas (`tests/test_pipeline.py`)

Agrupa 5 clases `unittest.TestCase`:
- **`TestSqlContracts`:** verifica bloques `WITH`, columnas contractuales de `DATASET_SPECS`, prohibición de `order_payments` en productos/vendedores, comparación `DATE(...) > DATE(...)` en retrasos, uso de `DATEDIFF` y exclusión de `('canceled', 'unavailable')` en recurrencia.
- **`TestConfigSecurity`:** comprueba error claro mencionando `.env.example` ante variables faltantes y ocultación de contraseña en `repr(DatabaseConfig)`.
- **`TestGrainAndReconciliation`:** valida cuadre a `0.0`, rechazo de PK duplicada, rechazo por inflación simulada (~26%) sin crear CSV en `output/`, conservación de `Int64` nullable con log warning, rollback completo de `.tmp`/`.bak` al fallar la promoción del segundo CSV y uso de una única transacción `REPEATABLE READ`.
- **`TestStreamlitDashboard` (`AppTest`):** verifica renderizado con filtros y estado vacío, denominador correcto de `% retraso` por estado (solo entregados), exclusión de cancelados en facturación/AOV, invalidación automática por `csv_fingerprint`, botón `btn_rerun_etl`, opciones de `filter_states` incluyendo estados exclusivos de vendedores y aviso controlado cuando faltan CSVs.
- **`TestKaggleLoader`:** valida que `scripts/load_olist_mysql.py` asigne `VARCHAR(64)` a IDs y cree los `CREATE INDEX` esperados.

## 4. Workflow de Entrega Continua (`.github/workflows/cd.yml`)

Se dispara en `push` a `main`, tags `v*` o `workflow_dispatch`:
1. **`verify-and-package`:** levanta `mysql:8.0`, ejecuta el gate completo (`ruff check`, `ruff format --check`, `ci_audit.py --summary-file EVALUATION_REPORT.md`, `unittest`, `ci_seed_mysql.py` y `main.py`), limpia `output/`, empaqueta el código rastreado con `git archive --format=tar.gz` en `dist/`, genera `SHA256SUMS.txt` y sube el artefacto `olist-delivery-bundle` (30 días de retención).
2. **`publish-release`:** cuando el ref es un tag `refs/tags/v*`, descarga el artefacto y publica la **GitHub Release** oficial con `gh release create` adjuntando `.tar.gz`, `EVALUATION_REPORT.md` y `SHA256SUMS.txt`.

## Notas relacionadas

- Decisiones arquitectónicas: [[ADR-004-GitHub-Flow-y-CI-CD-MySQL8]] · [[ADR-006-Integracion-Agentes-Branch-Protection-y-Obsidian-Vivo]]
- Seguridad y flujo Git: [[Seguridad-y-GitHub-Flow]]
- Arquitectura del ETL validado: [[Arquitectura-Pipeline]] · [[Grano-y-Trampa-del-Grano]]
- Tareas vinculadas: [[T-05]], [[T-16]], [[T-18]], [[T-19]]
- Volver al índice: [[MOC-Arquitectura]]
