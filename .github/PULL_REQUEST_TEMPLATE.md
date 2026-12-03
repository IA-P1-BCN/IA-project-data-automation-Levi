## Resumen del cambio
<!-- Describe brevemente qué resuelve este PR y qué archivos principales toca. -->

## Tarjeta Kanban vinculada
<!--
Automatización Kanban (GitHub Projects v2):
- Incluye `[T-XX]` en el nombre de la rama (ej. `feat/T-06-sql`), título del PR o cuerpo, y/o `Closes #NUMERO` abajo.
- Rama `T-XX` / `issue-N` o PR en borrador (Draft) -> mueve la tarjeta a `In Progress`.
- PR abierto listo para revisión (`Ready for review`) -> mueve el PR y la(s) tarjeta(s) vinculada(s) a `In Review`.
- PR con `Changes requested` -> devuelve a `In Progress`.
- PR fusionado en `main` -> mueve a `Done` y cierra automáticamente los issues vinculados.
-->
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
