---
titulo: "MOC — Arquitectura y Conocimiento Técnico"
tipo: moc
area: arquitectura
estado: activo
fecha_creacion: "2026-12-02"
fecha_actualizacion: "2026-12-03"
entrega_limite: "2026-12-08T23:59"
tags:
  - moc
  - arquitectura
  - olist
  - conocimiento
---

# MOC — Arquitectura y Conocimiento Técnico

> [!INFO] Mapa técnico del sistema
> Este índice reúne toda la documentación técnica viva del proyecto **Olist Data Automation**, contrastada directamente con el código fuente, las consultas SQL y los workflows de CI/CD del repositorio.

## Mapa general de componentes

```mermaid
flowchart LR
    K["CSV Kaggle (9 archivos)"] --> L["scripts/load_olist_mysql.py"]
    L --> DB[("MySQL 8.0 (olist)")]
    ENV[".env / src/config.py"] --> ETL["src/olist_ETL.py + main.py"]
    SQL["queries/*.sql (4 CTEs)"] --> ETL
    DB -->|REPEATABLE READ| ETL
    ETL -->|Escritura atómica .tmp/.bak| CSV["output/*.csv (4 datasets)"]
    CSV -->|"@st.cache_data + mtime fingerprint"| APP["dashboard/app.py"]
```

## Índice de notas técnicas

| Nota | Foco principal | Archivos de código cubiertos | Tareas relacionadas |
| :--- | :--- | :--- | :--- |
| [[Arquitectura-Pipeline]] | Flujo completo MySQL → ETL → CSV → Streamlit y escritura atómica | `main.py`, `src/config.py`, `src/olist_ETL.py` | [[T-04]], [[T-08]], [[T-11]] |
| [[Grano-y-Trampa-del-Grano]] | Trampa del ~26% de inflación, grano de 4 datasets y tolerancia `0.01` R$ | `src/olist_ETL.py`, `queries/*.sql` | [[T-01]], [[T-09]], [[T-10]] |
| [[Modelo-Datos-Olist]] | 9 tablas MySQL, volúmenes reales, índices y diagrama `erDiagram` | `scripts/load_olist_mysql.py`, `docs/briefing.md` | [[T-03]] |
| [[Consultas-SQL-y-CTEs]] | Diseño de CTEs pre-agregadas y aislamiento de `order_payments` | `queries/entregas_retrasos.sql`, `clientes_actividad.sql`, `catalogo_productos.sql`, `vendedores.sql` | [[T-06]], [[T-07]], [[T-10]] |
| [[KPIs-y-Formulas]] | 5 KPIs principales + tasa de recurrencia y definiciones exactas | `dashboard/app.py`, `queries/*.sql` | [[T-01]], [[T-13]], [[T-18]] |
| [[Dashboard-Streamlit]] | `@st.cache_data`, 4 filtros globales, 4 ejes Plotly y extras P2 | `dashboard/app.py`, `dashboard/README.md` | [[T-12]], [[T-13]], [[T-14]], [[T-15]], [[T-20]], [[T-21]], [[T-22]] |
| [[CI-CD-y-Calidad]] | Ruff, `ci_audit.py`, `unittest` + `AppTest`, MySQL 8 E2E y CD | `.github/workflows/ci.yml`, `cd.yml`, `scripts/ci_audit.py`, `tests/test_pipeline.py` | [[T-05]], [[T-16]] |
| [[Seguridad-y-GitHub-Flow]] | Protección `.env`, `.gitignore`, higiene Git, PRs y Kanban | `.gitignore`, `.env.example`, `.github/workflows/project-kanban.yml` | [[T-02]], [[T-16]], [[T-19]] |

## Navegación del Segundo Cerebro

- **Inicio:** [[MOC-Proyecto-Olist]] · [[Roadmap-Entrega-2026-12-08]] · [[Guia-Uso-Obsidian]] · [[Mapa-Mental-Arquitectura.canvas]]
- **Decisiones (ADRs):** [[MOC-Decisiones]] · [[ADR-001-CTEs-Preagregadas-Anti-Trampa-Grano]] · [[ADR-002-Validacion-Automatica-y-Escritura-Atomica]] · [[ADR-003-Streamlit-Cache-y-Filtros-por-Grano]] · [[ADR-004-GitHub-Flow-y-CI-CD-MySQL8]] · [[ADR-005-Ajuste-Calendario-Entrega-08-12-2026]] · [[ADR-006-Integracion-Agentes-Branch-Protection-y-Obsidian-Vivo]]
- **Gestión y Seguimiento:** [[MOC-Tareas-y-Kanban]] · [[MOC-Dailies-y-Checkpoints]]
