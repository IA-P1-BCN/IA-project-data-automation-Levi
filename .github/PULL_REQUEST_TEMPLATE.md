## Resumen del cambio
<!-- Describe brevemente qué resuelve este PR y qué archivos principales toca. -->

## Tarjeta Kanban vinculada
<!-- Usa Closes #NUMERO para mover la tarjeta automáticamente a Done al fusionar. -->
Closes #

## Tipo de cambio
- [ ] `feat`: Nueva funcionalidad (SQL, ETL, Dashboard)
- [ ] `fix`: Corrección de bug o ajuste de grano/KPI
- [ ] `docs`: Documentación (`README.md`, `docs/`, `dashboard/README.md`)
- [ ] `chore`: Configuración, CI, GitHub Projects o mantenimiento

## Verificación de Calidad, Grano y Seguridad
- [ ] **GitHub Flow:** rama corta creada desde `main` (sin commits directos a `main`).
- [ ] **Anti-trampa del grano:** las consultas pre-agregan en CTEs antes de cruzar con `orders` y pasan `validate_dataset_grain` + `validate_financial_reconciliation` (0 duplicados en PK).
- [ ] **Seguridad:** verificado con `git status` que no se incluyen `.env`, credenciales, `kaggle/` ni `output/*.csv`.
- [ ] **Tests QA:** ejecutado `python -m unittest discover -s tests -v` con todos los tests en verde.
