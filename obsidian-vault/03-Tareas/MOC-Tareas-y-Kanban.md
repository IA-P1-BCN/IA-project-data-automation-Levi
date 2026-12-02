---
title: "MOC — Tareas y Kanban (T-01 a T-22)"
type: moc
area: gestion
fecha_creacion: 2026-12-02
fecha_actualizacion: 2026-12-02
entrega_limite: "2026-12-08T23:59"
tags:
  - moc
  - tareas
  - kanban
  - olist
---

# 📋 MOC — Tareas y Kanban (`T-01` .. `T-22`)

> [!IMPORTANT] Ventana canónica y entrega límite
> - **Ventana de ejecución:** `2026-12-01` → `2026-12-08` (**8 días**).
> - **Entrega límite oficial:** **Martes `2026-12-08` a las `23:59`** (ver [[ADR-005-Ajuste-Calendario-Entrega-08-12-2026]] y [[Roadmap-Entrega-2026-12-08]]).
> - **Estado sincronizado al:** Miércoles `2026-12-02` (rama actual `fix/delay-revenue-metrics`, commit `c840e0e`).

Hub central de seguimiento de las **22 tareas** del proyecto **Olist Data Automation**. Funciona al 100% con tablas Markdown estáticas y wikilinks nativos, e incluye consultas opcionales para **Dataview**.

---

## 🧭 Navegación rápida

- 🏠 [[MOC-Proyecto-Olist]] · 🗓️ [[Roadmap-Entrega-2026-12-08]] · 📅 [[MOC-Dailies-y-Checkpoints]]
- 🏗️ [[MOC-Arquitectura]] · 📐 [[MOC-Decisiones]] · 🕒 Hoy: [[2026-12-02]]

---

## 📊 Resumen del tablero Kanban (corte `2026-12-02`)

| Estado Kanban | Tareas | Horas | Descripción de situación actual |
| :--- | :--- | ---: | :--- |
| **`done`** | [[T-01]], [[T-02]], [[T-04]], [[T-05]], [[T-08]], [[T-09]], [[T-11]], [[T-12]], [[T-15]], [[T-20]], [[T-21]], [[T-22]] | 33,0 h | Implementadas y fusionadas en `main` (incluye ETL atómico, `main.py`, base Streamlit, guía y los 3 extras P2) |
| **`in-review`** | [[T-06]], [[T-07]], [[T-13]], [[T-14]], [[T-17]] | 20,0 h | Implementadas en `main` y actualizadas en rama `fix/delay-revenue-metrics` (calendario de retrasos, exclusión cancelados y docs Obsidian) esperando merge |
| **`in-progress`** | [[T-03]], [[T-16]] | 8,0 h | [[T-03]]: script listo, falta carga local de 9 CSV Kaggle en MySQL; [[T-16]]: CI verde, falta QA E2E local completo sobre Kaggle |
| **`ready`** | [[T-10]], [[T-18]], [[T-19]] | 5,0 h | Auditoría SQL independiente sobre MySQL real (`99.441` pedidos), validación cruzada 1:1 y cierre final de entrega el `08/12` |
| **Total** | **22 tareas** | **66,0 h** | **60,0 h Core (`P0`+`P1`) + 6,0 h Extras (`P2`)** |

---

## 📋 Tabla maestra completa (`T-01` .. `T-22`)

| ID | Fase | Tarea | Prioridad | Responsable | Esfuerzo | Inicio → Fin | Dependencias | Estado |
| :--- | :--- | :--- | :---: | :--- | ---: | :--- | :--- | :---: |
| [[T-01]] | Fase-1-Setup | Definición de grano (4 datasets), KPIs y contrato CSV | `P0` | Dev 2 | 3,0 h | `2026-12-01` → `2026-12-01` | Ninguna | `done` |
| [[T-02]] | Fase-1-Setup | Setup repo, `.gitignore`, `.env.example` y `requirements.txt` | `P0` | Dev 1 | 2,0 h | `2026-12-01` → `2026-12-01` | Ninguna | `done` |
| [[T-03]] | Fase-1-Setup | Instalación MySQL, BD `olist` y carga de 9 CSV de Kaggle | `P0` | Dev 1 | 4,0 h | `2026-12-01` → `2026-12-02` | [[T-02]] | `in-progress` |
| [[T-04]] | Fase-1-Setup | Módulo `src/config.py` (`.env` + SQLAlchemy `Engine`) | `P0` | Dev 1 | 2,0 h | `2026-12-02` → `2026-12-02` | [[T-02]], [[T-03]] | `done` |
| [[T-05]] | Fase-1-Setup | Reglas QA y generador temporal de CSV mock | `P1` | Dev 3 | 2,0 h | `2026-12-02` → `2026-12-02` | [[T-01]], [[T-02]] | `done` |
| [[T-06]] | Fase-2-SQL-ETL | SQL `entregas_retrasos.sql` y `clientes_actividad.sql` | `P0` | Dev 2 | 4,0 h | `2026-12-02` → `2026-12-03` | [[T-01]], [[T-03]] | `in-review` |
| [[T-07]] | Fase-2-SQL-ETL | SQL `catalogo_productos.sql` y `vendedores.sql` | `P0` | Dev 2 | 4,0 h | `2026-12-03` → `2026-12-04` | [[T-01]], [[T-03]] | `in-review` |
| [[T-08]] | Fase-2-SQL-ETL | Motor ETL `src/olist_ETL.py` y escritura atómica | `P0` | Dev 3 | 5,0 h | `2026-12-04` → `2026-12-05` | [[T-04]], [[T-06]], [[T-07]] | `done` |
| [[T-09]] | Fase-2-SQL-ETL | Validación automática de grano y cuadre financiero | `P0` | Dev 3 | 4,0 h | `2026-12-05` → `2026-12-05` | [[T-08]] | `done` |
| [[T-10]] | Fase-2-SQL-ETL | Auditoría SQL independiente contra MySQL real | `P0` | Dev 2 | 3,0 h | `2026-12-05` → `2026-12-06` | [[T-06]], [[T-07]], [[T-09]] | `ready` |
| [[T-11]] | Fase-2-SQL-ETL | Script orquestador `main.py` con logs y códigos de salida | `P0` | Dev 1 | 3,0 h | `2026-12-05` → `2026-12-06` | [[T-08]], [[T-09]] | `done` |
| [[T-12]] | Fase-3-Dashboard | Base `dashboard/app.py`: `@st.cache_data` y 4 filtros | `P0` | Dev 4 | 3,0 h | `2026-12-02` → `2026-12-03` | [[T-01]], [[T-05]] | `done` |
| [[T-13]] | Fase-3-Dashboard | Fila superior de 5 KPIs con `st.metric` | `P0` | Dev 4 | 3,0 h | `2026-12-03` → `2026-12-04` | [[T-12]] | `in-review` |
| [[T-14]] | Fase-3-Dashboard | Gráficos Plotly de los 4 ejes con CSV reales | `P0` | Dev 4 | 6,0 h | `2026-12-05` → `2026-12-06` | [[T-11]], [[T-13]] | `in-review` |
| [[T-15]] | Fase-3-Dashboard | Refinamiento UX/UI y guía `dashboard/README.md` | `P1` | Dev 4 | 3,0 h | `2026-12-06` → `2026-12-07` | [[T-14]] | `done` |
| [[T-16]] | Fase-4-QA-Entrega | Pruebas E2E, casos borde y auditoría de seguridad | `P0` | Dev 3 | 4,0 h | `2026-12-06` → `2026-12-07` | [[T-11]], [[T-14]] | `in-progress` |
| [[T-17]] | Fase-4-QA-Entrega | Documentación integral en `README.md` | `P0` | Dev 1 | 3,0 h | `2026-12-07` → `2026-12-07` | [[T-10]], [[T-15]], [[T-16]] | `in-review` |
| [[T-18]] | Fase-4-QA-Entrega | Validación final cruzada 1:1 (MySQL vs CSV vs Dashboard) | `P1` | Dev 2 | 1,0 h | `2026-12-08` → `2026-12-08` | [[T-16]], [[T-17]] | `ready` |
| [[T-19]] | Fase-4-QA-Entrega | Cierre PRs en `main`, checklist briefing y demo (23:59) | `P1` | Dev 1 | 1,0 h | `2026-12-08` → `2026-12-08` | [[T-17]], [[T-18]] | `ready` |
| [[T-20]] | Fase-5-Extras | **Extra P2:** Tabla resumen ordenable y descargable CSV | `P2` | Dev 4 | 1,5 h | `2026-12-07` → `2026-12-08` | [[T-16]] | `done` |
| [[T-21]] | Fase-5-Extras | **Extra P2:** Mapa coroplético de Brasil por estado (`UF`) | `P2` | Dev 4 | 2,5 h | `2026-12-07` → `2026-12-08` | [[T-16]] | `done` |
| [[T-22]] | Fase-5-Extras | **Extra P2:** Botón en dashboard para relanzar el ETL | `P2` | Dev 3 | 2,0 h | `2026-12-07` → `2026-12-08` | [[T-16]] | `done` |

---

## ⚖️ Balance de carga por desarrollador (15 h Core por Dev)

| Responsable | Ámbito principal | Horas `P0` | Horas `P1` | Total Core (`P0`+`P1`) | Horas `P2` (opcionales) | Total Máximo | Tareas asignadas |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| **Dev 1** | Infra / MySQL / Orquestación | 14,0 h | 1,0 h | **15,0 h** | 0,0 h | 15,0 h | [[T-02]], [[T-03]], [[T-04]], [[T-11]], [[T-17]], [[T-19]] |
| **Dev 2** | SQL / Grano / Auditoría | 14,0 h | 1,0 h | **15,0 h** | 0,0 h | 15,0 h | [[T-01]], [[T-06]], [[T-07]], [[T-10]], [[T-18]] |
| **Dev 3** | ETL / Validación / QA | 13,0 h | 2,0 h | **15,0 h** | 2,0 h | 17,0 h | [[T-05]], [[T-08]], [[T-09]], [[T-16]], [[T-22]] |
| **Dev 4** | Dashboard Streamlit / Plotly | 12,0 h | 3,0 h | **15,0 h** | 4,0 h | 19,0 h | [[T-12]], [[T-13]], [[T-14]], [[T-15]], [[T-20]], [[T-21]] |
| **Total** | **Equipo (4 personas)** | **53,0 h** | **7,0 h** | **60,0 h** | **6,0 h** | **66,0 h** | **22 tareas** |

---

## 🔌 Consultas dinámicas opcionales (Plugin Dataview)

> [!TIP] Uso sin plugins
> Si no instalas **Dataview**, las tablas estáticas anteriores contienen toda la información actualizada. Si lo activas en Obsidian, las siguientes vistas se actualizan automáticamente leyendo el frontmatter YAML de `03-Tareas/`.

### Tareas pendientes de cierre (`!= done`)

```dataview
TABLE id AS "ID", titulo AS "Título", fase AS "Fase", prioridad AS "Prio", responsable AS "Dev", fecha_fin AS "Fin", estado AS "Estado"
FROM "03-Tareas"
WHERE id != null AND estado != "done"
SORT fecha_fin ASC, prioridad ASC
```

### Carga agrupada por responsable

```dataview
TABLE length(rows) AS "Tareas", sum(rows.esfuerzo_h) AS "Horas Totales"
FROM "03-Tareas"
WHERE id != null
GROUP BY responsable
SORT responsable ASC
```
