# 📋 Configuración de Vistas Kanban — GitHub Projects (Olist Data Automation)

> **Plan de referencia:** [`docs/plan-trabajo.md`](../docs/plan-trabajo.md)  
> **Metodología:** GitHub Flow sobre `main` + Tablero Kanban en **GitHub Projects v2**  
> **Nombre sugerido del Project:** `Olist Data Automation — Kanban`

---

## 1. Estructura base del tablero Kanban

### 1.1 Columnas (`Status` — Single select)
| Columna | Significado | Límite WIP recomendado |
| :--- | :--- | :--- |
| **Backlog** | Tareas planificadas (`T-01`..`T-22`) pendientes de priorización inmediata | Sin límite |
| **Ready** | Tareas con dependencias resueltas y listas para tomarse | Máx. 4 en total |
| **In Progress** | Tareas actualmente en desarrollo en rama corta (`feat/...`, `chore/...`, `docs/...`) | **1–2 por Dev** |
| **In Review** | Pull Request abierto hacia `main`, esperando revisión cruzada y CI verde | Máx. 4 en total |
| **Done** | PR fusionado en `main` y criterio de aceptación verificado | Sin límite |

### 1.2 Campos personalizados (`Custom Fields`)
Crear estos campos en **Project Settings → Custom fields**:

| Campo | Tipo | Valores / Configuración |
| :--- | :--- | :--- |
| `Prioridad` | Single select | `P0` (Rojo), `P1` (Naranja), `P2` (Gris/Azul) |
| `Fase` | Single select | `Fase 1`, `Fase 2`, `Fase 3`, `Fase 4`, `Fase 5` |
| `Rol` | Single select | `Dev 1`, `Dev 2`, `Dev 3`, `Dev 4` |
| `Esfuerzo (h)` | Number | Horas estimadas (ej. `3`, `4`, `1.5`) |
| `Fecha inicio` | Date | Rango del sprint (`2026-12-01` – `2026-12-08`) |
| `Fecha fin` | Date | Fecha objetivo de cierre (`2026-12-01` – `2026-12-08`, entrega límite martes `08/12/2026 23:59`) |

---

## 2. Las 5 Vistas Kanban a configurar en GitHub Projects

*(Nota: la API de GitHub Projects v2 permite crear el proyecto, campos e ítems por CLI/script, pero las vistas visuales se guardan desde la interfaz web de GitHub Projects en **+ New view**).*

### Vista 1: `Tablero Kanban` *(Vista principal)*
- **Layout:** `Board`
- **Column by (`Group by`):** `Status` (`Backlog`, `Ready`, `In Progress`, `In Review`, `Done`)
- **Sort by:** `Prioridad` (ascendente: `P0` arriba)
- **Fields visible on cards:** `Title`, `Assignees`, `Labels`, `Prioridad`, `Fase`, `Rol`, `Esfuerzo (h)`

### Vista 2: `Backlog Priorizado`
- **Layout:** `Table`
- **Group by:** `Fase`
- **Sort by:** `Prioridad` (ascendente)
- **Sum / Aggregation:** activar suma de `Esfuerzo (h)` por grupo
- **Visible columns:** `Title`, `Status`, `Prioridad`, `Rol`, `Esfuerzo (h)`, `Fecha inicio`, `Fecha fin`, `Linked pull requests`

### Vista 3: `Carga por Desarrollador`
- **Layout:** `Board` *(o `Table` agrupada por `Rol`)*
- **Group by:** `Rol` (`Dev 1`, `Dev 2`, `Dev 3`, `Dev 4`)
- **Filter:** `-prioridad:P2` *(para auditar que cada Dev tiene exactamente **15 h Core P0+P1**)*
- **Sum / Aggregation:** suma de `Esfuerzo (h)` por columna (`15 h` cada uno)

### Vista 4: `Daily Stand-up`
- **Layout:** `Board`
- **Column by:** `Status`
- **Filter:** `status:"Ready","In Progress","In Review"`
- **Uso:** vista proyectada durante la Daily de 10–15 min para revisar qué pasó a `Done`, qué sigue `In Progress` y qué está bloqueado en `In Review`.

### Vista 5: `Roadmap Semanal (01/12 – 08/12)`
- **Layout:** `Roadmap`
- **Date fields:** `Fecha inicio` → `Fecha fin`
- **Group by:** `Fase`
- **Zoom:** `Week` / `Month` centrado en `01/12` – `08/12` para controlar los checkpoints del Día 1 al Día 8 (entrega límite martes `08/12/2026 23:59`).

---

## 3. Automatizaciones nativas y GitHub Actions

### 3.1 Built-in Workflows (en GitHub Projects → `...` → Workflows)
Activar estos flujos integrados del Project:
1. **Item added to project:** asignar `Status = Backlog`.
2. **Item reopened:** mover a `Ready`.
3. **Pull request linked / opened:** mover ítem enlazado a `In Review`.
4. **Pull request merged / Item closed:** mover a `Done`.
5. **Auto-add to project:** añadir automáticamente cualquier `issue` o `pull_request` del repositorio `IA-P1-BCN/IA-project-data-automation-Levi`.

### 3.2 Automatización en el repositorio (`.github/workflows/`)
- **[`ci.yml`](./workflows/ci.yml):** ejecuta automáticamente la suite QA (`unittest`) y la verificación de seguridad (`.env` y `output/` sin trackear) en cada PR hacia `main` y push a `main`.
- **[`project-kanban.yml`](./workflows/project-kanban.yml):** añade automáticamente nuevos Issues y PRs al Project usando `actions/add-to-project` en cuanto configures la variable `PROJECT_URL` y el secret `ADD_TO_PROJECT_PAT` en **Settings → Secrets and variables → Actions**.

---

## 4. Política de uso diario (GitHub Flow + Kanban)
1. **Al empezar una tarea:** muévela de `Ready` a `In Progress`, asígnate el Issue y crea una rama corta desde `main` (`feat/...`, `chore/...`, `docs/...`, `fix/...`).
2. **Al abrir el PR hacia `main`:** usa la plantilla [`.github/PULL_REQUEST_TEMPLATE.md`](./PULL_REQUEST_TEMPLATE.md) incluyendo `Closes #<numero_issue>` para enlazar la tarjeta Kanban y moverla automáticamente a `In Review`.
3. **Al aprobarse CI (`ci.yml`) y 1 revisión cruzada:** fusiona el PR en `main`; la tarjeta pasará automáticamente a `Done`.

---

## 5. Aprovisionamiento rápido por CLI (`gh`)
Desde la raíz del repositorio en PowerShell:

```powershell
# 1. Conceder permiso de Projects al token de GitHub CLI (una sola vez)
gh auth refresh -s project

# 2. Crear etiquetas, los 22 issues del backlog (T-01..T-22), el GitHub Project v2,
#    sus campos personalizados y vincular todas las tarjetas automáticamente
.\scripts\setup_github_kanban.ps1
```

Si quieres crear primero solo las etiquetas y los 22 issues sin modificar Projects:

```powershell
.\scripts\setup_github_kanban.ps1 -LabelsAndIssuesOnly
```
