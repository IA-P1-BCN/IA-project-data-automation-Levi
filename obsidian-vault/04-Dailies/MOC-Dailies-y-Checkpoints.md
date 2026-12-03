---
titulo: "MOC — Dailies y Checkpoints (01/12 – 08/12)"
tipo: moc
area: seguimiento
fecha_creacion: 2026-12-02
entrega_limite: "2026-12-08T23:59"
tags:
  - moc
  - daily
  - checkpoints
  - entrega
---
# 📅 MOC — Dailies y Checkpoints (`2026-12-01` – `2026-12-08 23:59`)

> [!IMPORTANT] Seguimiento diario del sprint (8 días)
> - **HOY:** Jueves `2026-12-03` → [[2026-12-03]] (**5 días restantes** hasta la entrega).
> - **DÍA DE ENTREGA:** Martes `2026-12-08` a las **`23:59`** → [[2026-12-08]].
> - **Formato Stand-up:** 10–15 min diarios con agenda fija de 3 puntos (**Ayer / Hoy / Bloqueos**) para **Dev 1..Dev 4**.

- 🏠 [[MOC-Proyecto-Olist]] · 📋 [[MOC-Tareas-y-Kanban]] · 🗓️ [[Roadmap-Entrega-2026-12-08]] · 📐 [[ADR-005-Ajuste-Calendario-Entrega-08-12-2026]]

---

## 🗓️ Índice cronológico del sprint (Día 1 al Día 8)

| Día | Fecha | Día semana | Cuenta regresiva | Nota Daily | Estado | Foco y Checkpoint de cierre | Tareas clave |
| :---: | :---: | :--- | :---: | :--- | :---: | :--- | :--- |
| **Día 1** | `2026-12-01` | Martes | `-7 días` | [[2026-12-01]] | `done` | Grano/KPIs/contrato CSV, setup repo y arranque carga MySQL | [[T-01]], [[T-02]], [[T-03]] |
| **Día 2** | `2026-12-02` | Miércoles | `-6 días` | [[2026-12-02]] | `done` | Implantación **Segundo Cerebro Obsidian**, ajuste entrega `08/12 23:59`, `src/config.py`, mocks QA y arranque paralelo SQL/Dashboard | [[T-03]], [[T-04]], [[T-05]], [[T-06]], [[T-12]] |
| **Día 3** | `2026-12-03` | **Jueves (HOY)** | **`-5 días`** | [[2026-12-03]] | `in-progress` | Cierre SQL pedidos/clientes, avance SQL productos/vendedores, cierre base Dashboard y arranque KPIs | [[T-06]], [[T-07]], [[T-12]], [[T-13]] |
| **Día 4** | `2026-12-04` | Viernes | `-4 días` | [[2026-12-04]] | `ready` | Cierre 4 SQL en PR, arranque motor ETL `src/olist_ETL.py` y cierre KPIs sobre mocks | [[T-07]], [[T-08]], [[T-13]] |
| **Día 5** | `2026-12-05` | Sábado | `-3 días` | [[2026-12-05]] | `backlog` | Cierre ETL + validación automática grano/cuadre, arranque auditoría SQL, `main.py` y 4 gráficos Plotly | [[T-08]], [[T-09]], [[T-10]], [[T-11]], [[T-14]] |
| **Día 6** | `2026-12-06` | Domingo | `-2 días` | [[2026-12-06]] | `backlog` | Cierre auditoría SQL, `main.py` y 4 gráficos reales; arranque UX/guía Dashboard y QA E2E | [[T-10]], [[T-11]], [[T-14]], [[T-15]], [[T-16]] |
| **Día 7** | `2026-12-07` | Lunes | `-1 día` | [[2026-12-07]] | `backlog` | Cierre UX, QA E2E/seguridad en verde, `README.md` integral, Go/No-Go y extras P2 | [[T-15]], [[T-16]], [[T-17]], [[T-20]], [[T-21]], [[T-22]] |
| **Día 8** | `2026-12-08` | **Martes (ENTREGA)** | **`0 días (23:59)`** | [[2026-12-08]] | `backlog` | Freeze extras P2, validación cruzada 1:1 MySQL/CSV/Dashboard, cierre PRs en `main`, checklist y demo final (`23:59`) | [[T-18]], [[T-19]], [[T-20]], [[T-21]], [[T-22]] |

---

## 🔌 Consulta opcional (Dataview)

```dataview
TABLE fecha AS "Fecha", dia_semana AS "Día", dia_sprint AS "Sprint", dias_restantes AS "Cuenta atrás", estado AS "Estado", github_issue AS "Issue"
FROM "04-Dailies"
WHERE tipo = "daily"
SORT fecha ASC
```
