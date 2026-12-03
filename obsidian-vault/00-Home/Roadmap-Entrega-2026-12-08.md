---
tipo: roadmap
proyecto: IA-project-data-automation
fecha_inicio: 2026-12-01
fecha_entrega_limite: 2026-12-08T23:59
fecha_actualizacion: 2026-12-03
tags:
  - moc
  - entrega
  - roadmap
aliases:
  - Roadmap Entrega 2026-12-08
  - Cronograma Olist
---

# 🗓️ Roadmap de Entrega — Martes `08/12/2026 23:59`

> [!IMPORTANT] Ventana Oficial del Sprint (8 días)
> - **Inicio:** Martes `01/12/2026`
> - **Hoy:** Jueves `03/12/2026` ([[2026-12-03]])
> - **Entrega límite oficial:** **Martes `08/12/2026` a las `23:59`** ([[2026-12-08]])
> - **Justificación del ajuste:** Ver [[ADR-005-Ajuste-Calendario-Entrega-08-12-2026]] y [[MOC-Proyecto-Olist]].

---

## 📊 Diagrama Gantt Canónico (`01/12` – `08/12/2026`)

```mermaid
gantt
    title Roadmap Proyecto Olist (Entrega límite: Mar 08/12/2026 23:59)
    dateFormat  YYYY-MM-DD
    axisFormat  %d/%m

    section Fase 1 - Setup
    T-01 Grano KPIs y contrato CSV (Dev 2)        :t01, 2026-12-01, 1d
    T-02 Repo gitignore env reqs (Dev 1)          :t02, 2026-12-01, 1d
    T-03 MySQL olist 99.441 pedidos (Dev 1)       :t03, 2026-12-01, 2d
    T-04 Modulo src/config.py (Dev 1)             :t04, 2026-12-02, 1d
    T-05 Reglas QA y CSVs mock (Dev 3)            :t05, 2026-12-02, 1d

    section Fase 2 - SQL y ETL
    T-06 SQL entregas y clientes (Dev 2)          :t06, 2026-12-02, 2d
    T-07 SQL productos y vendedores (Dev 2)       :t07, 2026-12-03, 2d
    T-08 Motor ETL olist_ETL.py (Dev 3)           :t08, 2026-12-04, 2d
    T-09 Validacion automatica grano (Dev 3)      :t09, 2026-12-05, 1d
    T-10 Auditoria SQL vs MySQL (Dev 2)           :t10, 2026-12-05, 2d
    T-11 Orquestador main.py (Dev 1)              :t11, 2026-12-05, 2d

    section Fase 3 - Dashboard
    T-12 Base app.py cache y filtros (Dev 4)      :t12, 2026-12-02, 2d
    T-13 Panel 5 KPIs st.metric (Dev 4)           :t13, 2026-12-03, 2d
    T-14 4 graficos Plotly reales (Dev 4)         :t14, 2026-12-05, 2d
    T-15 UX UI y dashboard README (Dev 4)         :t15, 2026-12-06, 2d

    section Fase 4 - QA y Entrega
    T-16 QA E2E y seguridad (Dev 3)               :t16, 2026-12-06, 2d
    T-17 README integral raiz (Dev 1)             :t17, 2026-12-07, 1d
    T-18 Validacion 1a1 MySQL CSV Dash (Dev 2)    :t18, 2026-12-08, 1d
    T-19 Cierre PRs demo y Entrega 2359 (Dev 1)   :milestone, t19, 2026-12-08, 1d

    section Fase 5 - Extras P2
    T-20 Tabla ordenable descargable (Dev 4)      :t20, 2026-12-07, 2d
    T-21 Mapa de Brasil por estado UF (Dev 4)       :t21, 2026-12-07, 2d
    T-22 Boton re-ejecutar ETL (Dev 3)            :t22, 2026-12-07, 2d
```

---

## 📋 Tabla Maestra de Fases y Tareas (`T-01`..`T-22`)

| ID | Fase | Responsable | Prio | Esfuerzo | Inicio | Fin | Dependencias |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| [[T-01]] | Fase 1 — Setup | Dev 2 | P0 | 3 h | `2026-12-01` | `2026-12-01` | Ninguna |
| [[T-02]] | Fase 1 — Setup | Dev 1 | P0 | 2 h | `2026-12-01` | `2026-12-01` | Ninguna |
| [[T-03]] | Fase 1 — Setup | Dev 1 | P0 | 4 h | `2026-12-01` | `2026-12-02` | [[T-02]] |
| [[T-04]] | Fase 1 — Setup | Dev 1 | P0 | 2 h | `2026-12-02` | `2026-12-02` | [[T-02]], [[T-03]] |
| [[T-05]] | Fase 1 — Setup | Dev 3 | P1 | 2 h | `2026-12-02` | `2026-12-02` | [[T-01]], [[T-02]] |
| [[T-06]] | Fase 2 — SQL y ETL | Dev 2 | P0 | 4 h | `2026-12-02` | `2026-12-03` | [[T-01]], [[T-03]] |
| [[T-07]] | Fase 2 — SQL y ETL | Dev 2 | P0 | 4 h | `2026-12-03` | `2026-12-04` | [[T-01]], [[T-03]] |
| [[T-08]] | Fase 2 — SQL y ETL | Dev 3 | P0 | 5 h | `2026-12-04` | `2026-12-05` | [[T-04]], [[T-06]], [[T-07]] |
| [[T-09]] | Fase 2 — SQL y ETL | Dev 3 | P0 | 4 h | `2026-12-05` | `2026-12-05` | [[T-08]] |
| [[T-10]] | Fase 2 — SQL y ETL | Dev 2 | P0 | 3 h | `2026-12-05` | `2026-12-06` | [[T-06]], [[T-07]], [[T-09]] |
| [[T-11]] | Fase 2 — SQL y ETL | Dev 1 | P0 | 3 h | `2026-12-05` | `2026-12-06` | [[T-08]], [[T-09]] |
| [[T-12]] | Fase 3 — Dashboard | Dev 4 | P0 | 3 h | `2026-12-02` | `2026-12-03` | [[T-01]], [[T-05]] |
| [[T-13]] | Fase 3 — Dashboard | Dev 4 | P0 | 3 h | `2026-12-03` | `2026-12-04` | [[T-12]] |
| [[T-14]] | Fase 3 — Dashboard | Dev 4 | P0 | 6 h | `2026-12-05` | `2026-12-06` | [[T-11]], [[T-13]] |
| [[T-15]] | Fase 3 — Dashboard | Dev 4 | P1 | 3 h | `2026-12-06` | `2026-12-07` | [[T-14]] |
| [[T-16]] | Fase 4 — QA y Entrega | Dev 3 | P0 | 4 h | `2026-12-06` | `2026-12-07` | [[T-11]], [[T-14]] |
| [[T-17]] | Fase 4 — QA y Entrega | Dev 1 | P0 | 3 h | `2026-12-07` | `2026-12-07` | [[T-10]], [[T-15]], [[T-16]] |
| [[T-18]] | Fase 4 — QA y Entrega | Dev 2 | P1 | 1 h | `2026-12-08` | `2026-12-08` | [[T-16]], [[T-17]] |
| [[T-19]] | Fase 4 — QA y Entrega | Dev 1 | P1 | 1 h | `2026-12-08` | `2026-12-08` | [[T-17]], [[T-18]] |
| [[T-20]] | Fase 5 — Extras P2 | Dev 4 | P2 | 1.5 h | `2026-12-07` | `2026-12-08` | [[T-16]] |
| [[T-21]] | Fase 5 — Extras P2 | Dev 4 | P2 | 2.5 h | `2026-12-07` | `2026-12-08` | [[T-16]] |
| [[T-22]] | Fase 5 — Extras P2 | Dev 3 | P2 | 2 h | `2026-12-07` | `2026-12-08` | [[T-16]] |

---

## ⚖️ Balance de Carga (`15 h Core / Dev`)

| Integrante | Rol Principal | Horas P0 | Horas P1 | Total Core (P0+P1) | Horas P2 (Opcional) | Total Máximo |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Dev 1** | Infraestructura / MySQL / Orquestación | 14 h | 1 h | **15 h** | 0 h *(apoyo revisión/infra)* | 15 h |
| **Dev 2** | SQL / Grano / Auditoría | 14 h | 1 h | **15 h** | 0 h *(apoyo validación)* | 15 h |
| **Dev 3** | ETL / Validación / QA | 13 h | 2 h | **15 h** | 2 h | 17 h |
| **Dev 4** | Dashboard Streamlit / Plotly | 12 h | 3 h | **15 h** | 4 h | 19 h |
| **Equipo Total** | — | **53 h** | **7 h** | **60 h** | **6 h** | **66 h** |

---

## 📆 Hitos Diarios (Día 1 al Día 8)

1. **Día 1 — Martes `01/12`** ([[2026-12-01]]): Plan de trabajo, definición del grano/KPIs/contrato CSV ([[T-01]]), estructura base del repo/`.gitignore`/`.env.example` ([[T-02]]) e inicio de carga en MySQL ([[T-03]]).
2. **Día 2 — Miércoles `02/12`** ([[2026-12-02]]): BD `olist` verificada con `99.441` pedidos ([[T-03]]), `src/config.py` ([[T-04]]), CSVs mock de QA ([[T-05]]), arranque paralelo de SQL ([[T-06]]) y base del Dashboard ([[T-12]]), e implantación del Segundo Cerebro en Obsidian (`obsidian-vault/`).
3. **Día 3 — Jueves `03/12` (HOY)** ([[2026-12-03]]): Cierre de `entregas_retrasos.sql` y `clientes_actividad.sql` ([[T-06]]), avance de `catalogo_productos.sql` y `vendedores.sql` ([[T-07]]), cierre de la base de `dashboard/app.py` ([[T-12]]) y arranque de tarjetas `st.metric` ([[T-13]]).
4. **Día 4 — Viernes `04/12`** ([[2026-12-04]]): Cierre de las 4 consultas SQL revisadas en PR ([[T-07]]), arranque del motor ETL `src/olist_ETL.py` ([[T-08]]) y cierre de los 5 KPIs sobre mocks ([[T-13]]).
5. **Día 5 — Sábado `05/12`** ([[2026-12-05]]): Cierre de `src/olist_ETL.py` con validación automática de grano y cuadre financiero ([[T-08]], [[T-09]]), arranque de auditoría SQL independiente ([[T-10]]), `main.py` ([[T-11]]) e integración de los 4 gráficos Plotly con CSV reales ([[T-14]]).
6. **Día 6 — Domingo `06/12`** ([[2026-12-06]]): Cierre de auditoría SQL ([[T-10]]), `main.py` ([[T-11]]) y los 4 gráficos Plotly reales ([[T-14]]); arranque de pulido UX/UI + `dashboard/README.md` ([[T-15]]) y pruebas QA E2E/seguridad ([[T-16]]).
7. **Día 7 — Lunes `07/12`** ([[2026-12-07]]): Cierre de UX/dashboard ([[T-15]]) y QA E2E/seguridad en verde ([[T-16]]), `README.md` integral ([[T-17]]), decisión Go/No-Go y arranque de extras P2 ([[T-20]], [[T-21]], [[T-22]]).
8. **Día 8 — Martes `08/12` — ENTREGA LÍMITE `23:59`** ([[2026-12-08]]): Cierre de extras P2 aprobados antes del freeze, validación cruzada 1:1 MySQL vs CSV vs Dashboard ([[T-18]]), cierre de todos los PRs en `main`, verificación al 100% del briefing, ensayo de demo (5 min) y entrega oficial antes de las **23:59** ([[T-19]]).

---

## 🔒 Checklist de Freeze antes del Martes `08/12/2026 23:59`

> [!WARNING] Regla de congelación de código
> Ningún cambio funcional en `src/`, `queries/` o `dashboard/` debe entrar a `main` sin superar los 3 checks de CI (`lint-and-audit`, `unit-and-dashboard-tests`, `mysql8-e2e-grain-check`).

- [ ] **Código & PRs:** Todas las ramas temáticas fusionadas mediante PR aprobado en `main` (`fix/delay-revenue-metrics` ya fusionada en `main` vía PR `#46`/`#47`/`#56`; validar ramas finales pre-entrega).
- [ ] **CI/CD en verde:** `ruff check .`, `ruff format --check .`, `python scripts/ci_audit.py`, `python -m unittest discover -s tests -v` y E2E MySQL 8.0 sin errores.
- [ ] **Validación 1:1 ([[T-18]]):** Cifras de MySQL (`99.441` pedidos, suma de `order_payments`, suma de `order_items`) idénticas a `output/*.csv` y a los 5 KPIs del Dashboard sin filtros.
- [ ] **Seguridad:** Confirmar mediante `git status` y `git ls-files` que `.env`, `kaggle/`, `output/*.csv` y `.obsidian/workspace*.json` **no** están rastreados por Git.
- [ ] **Documentación y Demo ([[T-19]]):** `README.md`, `dashboard/README.md` y el Segundo Cerebro `obsidian-vault/` actualizados, artefacto CD `olist-delivery-bundle` revisado y ensayo de demo de 5 minutos completado antes de las **23:59**.

---

## 🔗 Enlaces Relacionados
- Hub central: [[MOC-Proyecto-Olist]]
- Tablero Kanban y fichas: [[MOC-Tareas-y-Kanban]]
- Dailies: [[MOC-Dailies-y-Checkpoints]]
- Arquitectura CI/CD: [[CI-CD-y-Calidad]] · [[Seguridad-y-GitHub-Flow]]
