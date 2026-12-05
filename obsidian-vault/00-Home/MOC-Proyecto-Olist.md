---
tipo: moc
proyecto: IA-project-data-automation
fecha_creacion: 2026-12-02
fecha_actualizacion: 2026-12-05
entrega_limite: 2026-12-08T23:59
estado: activo
tags:
  - moc
  - entrega
  - olist
  - segundo-cerebro
aliases:
  - Home Olist
  - Hub Proyecto Olist
---

# 🏠 MOC — Proyecto Olist (`MySQL → Python ETL → CSV → Streamlit`)

> [!IMPORTANT] Fecha límite oficial de entrega
> **Martes 8 de diciembre de 2026 a las 23:59** (`2026-12-08 23:59`).
> Hoy es **sábado 05/12/2026** ([[2026-12-05]]): consulta la hoja de ruta en [[Roadmap-Entrega-2026-12-08]] y el registro de decisión [[ADR-005-Ajuste-Calendario-Entrega-08-12-2026]].

---

## 🎯 Resumen Ejecutivo del Sistema

Pipeline analítico automatizado de extremo a extremo sobre el dataset público brasileño de e-commerce **Olist** (**99.441 pedidos** entre 2016 y 2018, distribuidos en **9 tablas MySQL**):

```text
MySQL (9 tablas Olist)
   └──► 4 SQL CTEs pre-agregadas (queries/*.sql)
           └──► python main.py + src/olist_ETL.py (validación de grano + escritura atómica .tmp)
                   └──► 4 CSVs en output/*.csv
                           └──► streamlit run dashboard/app.py (5 KPIs, 4 ejes Plotly, 4 filtros + extras P2)
```

- **Regla de oro de datos:** evitar la **trampa del grano** (~**26%** de inflación en facturación al cruzar `orders` con `order_items`, `order_payments` y `order_reviews` sin pre-agregar). Ver [[Grano-y-Trampa-del-Grano]] y [[ADR-001-CTEs-Preagregadas-Anti-Trampa-Grano]].
- **Calidad automatizada:** `ci.yml` (Ruff, `scripts/ci_audit.py`, `tests/test_pipeline.py` con `AppTest`, E2E contra `mysql:8.0`) y `cd.yml` (paquete de entrega y releases `v*`). Ver [[CI-CD-y-Calidad]].

---

## 🧭 Navegación Principal (MOCs y Guías)

| Área | Documento Principal | Contenido |
| :--- | :--- | :--- |
| **🏠 Home & Plan** | [[Roadmap-Entrega-2026-12-08]] | Cronograma Gantt `01/12 → 08/12 23:59`, hitos Día 1–Día 8, balance 15h/Dev y checklist de freeze |
| **🗺️ Mapa Visual** | [[Mapa-Mental-Arquitectura.canvas]] | Diagrama interactivo Canvas: MySQL → SQL CTEs → ETL → CSV → Streamlit + CI/CD + Equipo |
| **📘 Guía del Vault** | [[Guia-Uso-Obsidian]] | Cómo abrir `obsidian-vault/`, estructura PARA/MOC, YAML, Graph View y plugins |
| **🏗️ Arquitectura** | [[MOC-Arquitectura]] | Índice técnico del pipeline, grano, modelo Olist, SQL, KPIs, Streamlit, CI/CD y seguridad |
| **⚖️ Decisiones (ADR)** | [[MOC-Decisiones]] | Registro de decisiones de arquitectura (`ADR-001` a `ADR-006`) |
| **📋 Tareas & Kanban** | [[MOC-Tareas-y-Kanban]] | Seguimiento de las 22 tareas (`T-01`..`T-22`) repartidas en 5 fases |
| **📅 Dailies** | [[MOC-Dailies-y-Checkpoints]] | Checkpoints diarios del `01/12` al `08/12` (Hoy: [[2026-12-05]] · Entrega: [[2026-12-08]]) |

---

## 🏗️ Conocimiento Técnico y Decisiones Clave

### Notas de Arquitectura (`01-Arquitectura-y-Conocimiento`)
- [[Arquitectura-Pipeline]] — Flujo completo: MySQL → `src/config.py` → `src/olist_ETL.py` → `main.py` → `output/*.csv` → `dashboard/app.py`.
- [[Grano-y-Trampa-del-Grano]] — Explicación del error del ~26%, PK de cada CSV, aserciones y tolerancia `0.01` R$.
- [[Modelo-Datos-Olist]] — Las 9 tablas en MySQL, volúmenes reales (`99.441` pedidos, `112.650` items, `103.886` pagos) y diagrama ER.
- [[Consultas-SQL-y-CTEs]] — Diseño de `entregas_retrasos.sql`, `clientes_actividad.sql`, `catalogo_productos.sql` y `vendedores.sql`.
- [[KPIs-y-Formulas]] — Los 5 KPIs superiores (`st.metric`) + tasa de clientes recurrentes, retraso por fecha de calendario y exclusión de `canceled`/`unavailable`.
- [[Dashboard-Streamlit]] — Caché `@st.cache_data` con huella `mtime_ns`, 4 filtros globales, 4 ejes Plotly y extras P2.
- [[CI-CD-y-Calidad]] — Ruff, `scripts/ci_audit.py`, `tests/test_pipeline.py`, servicio `mysql:8.0` en `ci.yml` y release bundle en `cd.yml`.
- [[Seguridad-y-GitHub-Flow]] — Gestión de `.env`, `.gitignore`, ramas temáticas, PRs con revisión y tablero Kanban.

### Architecture Decision Records (`02-Decisiones-ADR`)
- [[ADR-001-CTEs-Preagregadas-Anti-Trampa-Grano]]
- [[ADR-002-Validacion-Automatica-y-Escritura-Atomica]]
- [[ADR-003-Streamlit-Cache-y-Filtros-por-Grano]]
- [[ADR-004-GitHub-Flow-y-CI-CD-MySQL8]]
- [[ADR-005-Ajuste-Calendario-Entrega-08-12-2026]]
- [[ADR-006-Integracion-Agentes-Branch-Protection-y-Obsidian-Vivo]]

---

## 📦 Contrato de Datasets y Grano (Vista Estática)

| CSV en `output/` | Consulta SQL | Grano (1 fila = …) | Clave Primaria | Regla de Cuadre Automático |
| :--- | :--- | :--- | :--- | :--- |
| `entregas_retrasos.csv` | `queries/entregas_retrasos.sql` | 1 pedido | `order_id` | `COUNT(*) = orders` (`99.441`) y `SUM(total_pagado) = SUM(order_payments.payment_value)` |
| `clientes_actividad.csv` | `queries/clientes_actividad.sql` | 1 cliente único | `customer_unique_id` | `SUM(num_pedidos) = orders` y `SUM(gasto_total) = SUM(order_payments.payment_value)` |
| `catalogo_productos.csv` | `queries/catalogo_productos.sql` | 1 producto | `product_id` | Sin `order_payments`; `SUM(unidades_vendidas) = order_items` y `SUM(ingresos_productos) = SUM(price)` |
| `vendedores.csv` | `queries/vendedores.sql` | 1 vendedor | `seller_id` | Sin `order_payments`; `SUM(unidades_vendidas) = order_items` y `SUM(ingresos_productos) = SUM(price)` |

---

## 👥 Equipo (4 Devs) y Resumen de Fases (`01/12` – `08/12 23:59`)

| Fase | Ventana | Tareas Clave | Responsables | Horas Core |
| :--- | :--- | :--- | :--- | :---: |
| **Fase 1 — Setup** | `01/12 – 02/12` | [[T-01]], [[T-02]], [[T-03]], [[T-04]], [[T-05]] | Dev 1, Dev 2, Dev 3 | 13 h |
| **Fase 2 — SQL y ETL** | `02/12 – 06/12` | [[T-06]], [[T-07]], [[T-08]], [[T-09]], [[T-10]], [[T-11]] | Dev 1, Dev 2, Dev 3 | 23 h |
| **Fase 3 — Dashboard** | `02/12 – 07/12` | [[T-12]], [[T-13]], [[T-14]], [[T-15]] | Dev 4 | 15 h |
| **Fase 4 — QA y Entrega** | `06/12 – 08/12 23:59` | [[T-16]], [[T-17]], [[T-18]], [[T-19]] | Dev 1, Dev 2, Dev 3 | 9 h |
| **Fase 5 — Extras P2** | `07/12 – 08/12` | [[T-20]], [[T-21]], [[T-22]] *(opcionales tras P0+P1)* | Dev 3, Dev 4 | *(+6 h P2)* |

> **Balance equitativo Core (P0+P1):** **15 h** por desarrollador (`60 h` Core totales; hasta `66 h` con extras P2).

---

## 📅 Checkpoints Diarios (Acceso Rápido)

| Día | Fecha | Nota Diaria | Foco Principal |
| :---: | :---: | :--- | :--- |
| Día 1 | Mar `01/12` | [[2026-12-01]] | Plan de trabajo, grano/KPIs ([[T-01]]), estructura repo ([[T-02]]), carga MySQL ([[T-03]]) |
| Día 2 | Mié `02/12` | [[2026-12-02]] | Verificación MySQL ([[T-03]]), `config.py` ([[T-04]]), mocks ([[T-05]]), arranque SQL/Dashboard e implantación Obsidian |
| Día 3 | Jue `03/12` | [[2026-12-03]] | Cierre SQL pedidos/clientes ([[T-06]]), avance productos/vendedores ([[T-07]]), base Dashboard y KPIs ([[T-12]], [[T-13]]) |
| Día 4 | Vie `04/12` | [[2026-12-04]] | Cierre 4 SQL ([[T-07]]), arranque `src/olist_ETL.py` ([[T-08]]), cierre KPIs mock ([[T-13]]) |
| **Día 5 (HOY)** | **Sáb `05/12`** | **[[2026-12-05]]** | Cierre ETL + validación grano ([[T-08]], [[T-09]]), arranque auditoría SQL ([[T-10]]), `main.py` ([[T-11]]) y 4 Plotly ([[T-14]]) |
| Día 6 | Dom `06/12` | [[2026-12-06]] | Cierre auditoría ([[T-10]]), `main.py` ([[T-11]]), Plotly real ([[T-14]]); arranque UX ([[T-15]]) y QA E2E ([[T-16]]) |
| Día 7 | Lun `07/12` | [[2026-12-07]] | Cierre UX y QA E2E ([[T-15]], [[T-16]]), `README.md` ([[T-17]]), Go/No-Go y extras P2 ([[T-20]], [[T-21]], [[T-22]]) |
| **Día 8 (ENTREGA)** | **Mar `08/12 23:59`** | **[[2026-12-08]]** | Freeze P2, validación 1:1 MySQL=CSV=Dashboard ([[T-18]]), cierre PRs en `main`, demo y entrega antes `23:59` ([[T-19]]) |

---

## 🔍 Vistas Dinámicas Opcionales (Plugin Dataview)

> [!TIP] Sin dependencias obligatorias
> Las tablas superiores funcionan al **100% en Obsidian puro**. Si además instalas el plugin comunitario opcional **Dataview**, estos bloques se actualizarán automáticamente desde el frontmatter YAML de `03-Tareas/`.

### Tareas Activas o en Revisión (Dataview opcional)
```dataview
TABLE id AS "ID", titulo AS "Tarea", prioridad AS "Prio", responsable AS "Dev", fecha_fin AS "Fin", estado AS "Estado"
FROM "03-Tareas"
WHERE tipo = "tarea" AND estado != "done"
SORT prioridad ASC, id ASC
```

### Decisiones de Arquitectura (Dataview opcional)
```dataview
TABLE id AS "ADR", estado AS "Estado", fecha AS "Fecha", file.link AS "Documento"
FROM "02-Decisiones-ADR"
WHERE tipo = "adr"
SORT id ASC
```
