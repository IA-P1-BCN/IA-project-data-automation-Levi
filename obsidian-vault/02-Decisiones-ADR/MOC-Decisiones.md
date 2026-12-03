---
titulo: "MOC — Registro de Decisiones de Arquitectura (ADRs)"
tipo: moc
area: decisiones
estado: activo
fecha_creacion: "2026-12-02"
fecha_actualizacion: "2026-12-03"
entrega_limite: "2026-12-08T23:59"
tags:
  - moc
  - adr
  - decisiones
  - arquitectura
---

# MOC — Registro de Decisiones de Arquitectura (ADRs)

> [!INFO] Propósito del registro ADR
> Este índice documenta las decisiones técnicas y organizativas clave del proyecto **Olist Data Automation**, incluyendo el contexto del problema, las alternativas evaluadas, la decisión adoptada y sus consecuencias verificables en código y planificación.

## Catálogo de Decisiones

| ID | Decisión | Estado | Fecha | Impacto principal | Tareas asociadas |
| :--- | :--- | :---: | :---: | :--- | :--- |
| [[ADR-001-CTEs-Preagregadas-Anti-Trampa-Grano]] | CTEs pre-agregadas y aislamiento de `order_payments` | Aceptada | `2026-12-01` | Elimina la inflación ~26% por `JOIN` múltiple | [[T-01]], [[T-06]], [[T-07]] |
| [[ADR-002-Validacion-Automatica-y-Escritura-Atomica]] | Validación automática de grano/cuadre y promoción `.tmp`/`.bak` | Aceptada | `2026-12-02` | Impide CSVs corruptos y descuadres en `output/` | [[T-08]], [[T-09]], [[T-11]] |
| [[ADR-003-Streamlit-Cache-y-Filtros-por-Grano]] | `@st.cache_data` con huella `mtime` y filtrado por grano | Aceptada | `2026-12-02` | Recarga automática tras ETL y coherencia por dataset | [[T-12]], [[T-13]], [[T-14]], [[T-22]] |
| [[ADR-004-GitHub-Flow-y-CI-CD-MySQL8]] | GitHub Flow sobre `main` + CI/CD con MySQL 8.0 real y Ruff | Aceptada | `2026-12-02` | Gates automáticos E2E, seguridad y bundle reproducible | [[T-02]], [[T-05]], [[T-16]], [[T-19]] |
| [[ADR-005-Ajuste-Calendario-Entrega-08-12-2026]] | Ajuste de entrega al martes `08/12/2026 23:59` y Segundo Cerebro Obsidian | Aceptada | `2026-12-02` | Conserva 15h Core/Dev y añade margen real de QA/freeze | [[T-16]], [[T-17]], [[T-18]], [[T-19]] |
| [[ADR-006-Integracion-Agentes-Branch-Protection-y-Obsidian-Vivo]] | Integración de agentes, Branch Protection en `main` y Obsidian vivo | Aceptada | `2026-12-03` | Conecta `AGENTS.md`/`CLAUDE.md`, PR automático del vault y control CI #6 | [[T-16]], [[T-19]] |

## Navegación relacionada

- **Inicio del Vault:** [[MOC-Proyecto-Olist]] · [[Roadmap-Entrega-2026-12-08]] · [[Guia-Uso-Obsidian]] · [[Mapa-Mental-Arquitectura.canvas]]
- **Arquitectura Técnica:** [[MOC-Arquitectura]]
- **Ejecución y Seguimiento:** [[MOC-Tareas-y-Kanban]] · [[MOC-Dailies-y-Checkpoints]] · [[2026-12-03]]
