---
titulo: "ADR-004: GitHub Flow sobre main y CI/CD con MySQL 8.0 Real"
id: ADR-004
tipo: adr
estado: aceptada
fecha: "2026-12-02"
entrega_limite: "2026-12-08T23:59"
tags:
  - adr
  - github-flow
  - ci-cd
  - mysql8
  - ruff
---

# ADR-004: GitHub Flow sobre main y CI/CD con MySQL 8.0 Real

> [!INFO] Estado: Aceptada (`2026-12-02`)
> **Ámbito:** `.github/workflows/ci.yml`, `.github/workflows/cd.yml`, `.github/workflows/project-kanban.yml`, `scripts/ci_audit.py`, `scripts/ci_seed_mysql.py`, `pyproject.toml`, `tests/test_pipeline.py`

## Contexto

Un equipo de 4 personas trabajando en paralelo durante una ventana corta (8 días) necesita integrar cambios frecuentes sin conflictos largos ni regresiones silenciosas en SQL, seguridad de credenciales (`.env`) o compatibilidad real con MySQL 8.0.

## Alternativas consideradas

1. **Git Flow con rama `develop` y `release/*`:** añade sobrecarga innecesaria para un sprint de 1 semana con 4 desarrolladores.
2. **Solo pruebas unitarias con mocks en Python (sin MySQL en CI):** no detectaría errores de sintaxis MySQL 8.0, diferencias de `DECIMAL`/`DATEDIFF` o problemas en `load_olist_mysql` / `ci_seed_mysql`.

## Decisión

1. **GitHub Flow estricto sobre `main`:** `main` es la única rama permanente, protegida mediante PRs cortos desde ramas temáticas (`feat/...`, `docs/...`, `chore/...`, `fix/...`) con revisión cruzada y automatización Kanban (`project-kanban.yml`).
2. **Pipeline CI de 3 gates paralelos (`ci.yml`):**
   - `lint-and-audit`: Ruff (`check` + `format --check` con `pyproject.toml`) y `scripts/ci_audit.py` (17 archivos requeridos, `.gitignore`, `git ls-files`, secretos y contratos SQL).
   - `unit-and-dashboard-tests`: `unittest` + `AppTest` de Streamlit.
   - `mysql8-e2e-grain-check`: servicio real **`mysql:8.0`** sembrado con `scripts/ci_seed_mysql.py`, ejecución real de `python main.py` y validación `AppTest` sobre los 4 CSV generados.
3. **Pipeline CD (`cd.yml`):** genera el paquete limpio reproducible mediante `git archive` (`olist-delivery-bundle` + `EVALUATION_REPORT.md` + `SHA256SUMS.txt`) y publica GitHub Releases en tags `v*`.

## Consecuencias

- **Positivas:** cada PR se valida contra MySQL 8.0 real antes de entrar en `main`, impide filtraciones de `.env` o `output/` y deja un artefacto de entrega verificable con checksums SHA-256.
- **Negativas / Trade-offs:** exige mantener sincronizado `scripts/ci_seed_mysql.py` y `REQUIRED_FILES` en `scripts/ci_audit.py` ante cambios estructurales.

## Referencias

- [[CI-CD-y-Calidad]] · [[Seguridad-y-GitHub-Flow]]
- Tareas: [[T-02]], [[T-05]], [[T-16]], [[T-19]] · Índice: [[MOC-Decisiones]]
