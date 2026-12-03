---
titulo: "ADR-005: Ajuste de Calendario de Entrega al 08/12/2026 23:59 y Adopción de Obsidian"
id: ADR-005
tipo: adr
estado: aceptada
fecha: "2026-12-02"
entrega_limite: "2026-12-08T23:59"
tags:
  - adr
  - planificacion
  - calendario
  - obsidian
  - entrega
---

# ADR-005: Ajuste de Calendario de Entrega al 08/12/2026 23:59 y Adopción de Obsidian

> [!IMPORTANT] Decisión vigente del cronograma
> La fecha límite oficial de entrega se fija en el **martes 8 de diciembre de 2026 a las 23:59** (ventana de **8 días**: `01/12/2026` – `08/12/2026 23:59`), sustituyendo el cierre previo del `07/12/2026` e incorporando el **Segundo Cerebro en Obsidian** (`obsidian-vault/`) desde el Día 2 (`2026-12-02`).

## Contexto

El plan inicial (`docs/plan-trabajo.md`) contemplaba una ventana de 7 días (`01/12` – `07/12`), comprimiendo en los últimos dos días la auditoría SQL (`T-10`), `main.py` (`T-11`), el dashboard real (`T-14`), las pruebas E2E (`T-16`), el `README.md` (`T-17`), los extras P2 (`T-20`..`T-22`), la validación cruzada (`T-18`) y el ensayo de demo (`T-19`). Además, la documentación técnica, tareas y dailies necesitaban un grafo navegable centralizado para coordinar al equipo y preservar la trazabilidad hasta la entrega.

## Alternativas consideradas

1. **Mantener el cierre el `07/12/2026`:** obligaba a solapar QA E2E, documentación integral, freeze de P2 y ensayo de demo sin margen para incidencias en MySQL o CI.
2. **Extender solo el esfuerzo en horas aumentando la carga por desarrollador:** rompería la regla de reparto equitativo de **15 h Core (P0+P1)** por integrante.

## Decisión

1. **Ampliar la ventana de entrega al martes `08/12/2026 23:59` (Día 1 al Día 8)** preservando intactos:
   - El orden estricto de dependencias entre tareas (`T-01`..`T-22`).
   - El **balance equitativo de 15 h Core por desarrollador** (`53 h P0 + 7 h P1 = 60 h Core` + `6 h P2 opcionales = 66 h máx`):
     - **Dev 1:** `14 h P0 + 1 h P1 = 15 h`
     - **Dev 2:** `14 h P0 + 1 h P1 = 15 h`
     - **Dev 3:** `13 h P0 + 2 h P1 = 15 h` (`+ 2 h P2 = 17 h`)
     - **Dev 4:** `12 h P0 + 3 h P1 = 15 h` (`+ 4 h P2 = 19 h`)
2. **Distribuir el margen adicional en los hitos críticos de cierre:**
   - **Fase 1 (Diseño y Setup):** `01/12 – 02/12` (`T-01`..`T-05`).
   - **Fase 2 (SQL y ETL con validación de grano):** `02/12 – 06/12` (`T-06`..`T-11`).
   - **Fase 3 (Dashboard Streamlit):** `02/12 – 07/12` (`T-12`..`T-15`).
   - **Fase 4 (Auditoría E2E, QA, Documentación y Entrega):** `06/12 – 08/12 23:59` (`T-16` el `06/12–07/12`, `T-17` el `07/12`, `T-18` y `T-19` el `08/12`).
   - **Fase 5 (Extras opcionales P2):** `07/12 – 08/12` (`T-20`..`T-22`, solo tras completar P0/P1 y antes del freeze del Día 8).
3. **Adoptar el Segundo Cerebro en Obsidian (`obsidian-vault/`)** desde el Día 2 (`[[2026-12-02]]`), unificando arquitectura, ADRs, las 22 fichas `[[T-01]]`..`[[T-22]]`, Kanban y dailies `[[2026-12-01]]`..`[[2026-12-08]]`.

## Consecuencias

- **Positivas:** añade margen real para QA E2E (`T-16`), freeze de cambios antes del cierre, validación cruzada 1:1 MySQL vs CSV vs Dashboard (`T-18`) y ensayo de demo (`T-19`) antes de las `23:59` del martes `08/12/2026`, sin sobrecargar las 15 h Core de ningún desarrollador.
- **Negativas / Trade-offs:** requiere mantener sincronizadas las fechas entre `docs/plan-trabajo.md`, `.github/KANBAN_VIEWS.md`, `scripts/setup_github_kanban.ps1`, [[Roadmap-Entrega-2026-12-08]], [[MOC-Tareas-y-Kanban]] y las notas diarias.

## Referencias

- [[Roadmap-Entrega-2026-12-08]] · [[MOC-Tareas-y-Kanban]] · [[MOC-Dailies-y-Checkpoints]]
- Dailies clave: [[2026-12-02]] (implantación Obsidian) · [[2026-12-08]] (día oficial de entrega)
- Tareas de cierre: [[T-16]], [[T-17]], [[T-18]], [[T-19]] · Índice: [[MOC-Decisiones]]
