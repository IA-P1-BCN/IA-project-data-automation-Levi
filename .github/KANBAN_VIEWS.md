# 📋 Configuración de Vistas y Automatización Kanban — GitHub Projects (Olist Data Automation)

> **Plan de referencia:** [`docs/plan-trabajo.md`](../docs/plan-trabajo.md)  
> **Metodología:** GitHub Flow sobre `main` + Tablero Kanban en **GitHub Projects v2**  
> **Project v2:** [`Olist Data Automation — Kanban (#70)`](https://github.com/orgs/IA-P1-BCN/projects/70)

---

## 1. Estructura base del tablero Kanban

### 1.1 Columnas (`Status` — Single select)
| Columna | Significado en Tareas (`Tipo = Tarea`) | Significado en Dailys (`Tipo = Daily`) | Límite WIP recomendado |
| :--- | :--- | :--- | :--- |
| **Backlog** | Tareas planificadas (`T-01`..`T-22`) pendientes de priorización inmediata | Dailys futuras (`fecha > hoy + 1 día`) | Sin límite |
| **Ready** | Tareas con dependencias resueltas y listas para tomarse (etiqueta `ready`) | Daily de mañana (`fecha == hoy + 1 día`) | Máx. 4 en total |
| **In Progress** | Tareas actualmente en desarrollo (asignado, rama `T-XX` o PR Draft) | Daily activa de hoy (`fecha == hoy`, etiqueta `daily:today`) | **1–2 por Dev** |
| **In Review** | Pull Request listo para revisión hacia `main` | Daily con bloqueos (`daily:blocked`) pendiente de desbloqueo | Máx. 4 en total |
| **Done** | PR fusionado en `main` o issue cerrado | Daily completada (`fecha < hoy` sin bloqueo o cerrada, `daily:done`) | Sin límite |

### 1.2 Campos personalizados (`Custom Fields`)
Crear o mantener estos campos en **Project Settings → Custom fields**:

| Campo | Tipo | Valores / Configuración |
| :--- | :--- | :--- |
| `Tipo` | Single select | `Tarea` (Azul), `Daily` (Morado) |
| `Prioridad` | Single select | `P0` (Rojo), `P1` (Naranja), `P2` (Gris/Azul) |
| `Fase` | Single select | `Fase 1`, `Fase 2`, `Fase 3`, `Fase 4`, `Fase 5` |
| `Rol` | Single select | `Dev 1`, `Dev 2`, `Dev 3`, `Dev 4` |
| `Día` | Single select | `Día 1 (01/12)` .. `Día 8 (08/12)` |
| `Esfuerzo (h)` | Number | Horas estimadas (ej. `3`, `4`, `1.5`) |
| `Fecha inicio` | Date | Rango del sprint (`2026-12-01` – `2026-12-08`) |
| `Fecha fin` | Date | Fecha objetivo de cierre (`2026-12-01` – `2026-12-08`, entrega límite martes `08/12/2026 23:59`) |

---

## 2. Vistas recomendadas en GitHub Projects

*(Nota: la API de GitHub Projects v2 permite crear el proyecto, campos e ítems por CLI/script, pero las vistas visuales se guardan desde la interfaz web de GitHub Projects en **+ New view**).*

### Vista 1: `Tablero Kanban` *(Vista principal)*
- **Layout:** `Board`
- **Column by (`Group by`):** `Status` (`Backlog`, `Ready`, `In Progress`, `In Review`, `Done`)
- **Filter:** `tipo:Tarea` *(opcional para separar tareas del seguimiento diario)*
- **Sort by:** `Prioridad` (ascendente: `P0` arriba)
- **Fields visible on cards:** `Title`, `Assignees`, `Labels`, `Tipo`, `Prioridad`, `Fase`, `Rol`, `Esfuerzo (h)`

### Vista 2: `Backlog Priorizado`
- **Layout:** `Table`
- **Group by:** `Fase`
- **Sort by:** `Prioridad` (ascendente)
- **Sum / Aggregation:** activar suma de `Esfuerzo (h)` por grupo
- **Visible columns:** `Title`, `Status`, `Tipo`, `Prioridad`, `Rol`, `Día`, `Esfuerzo (h)`, `Fecha inicio`, `Fecha fin`, `Linked pull requests`

### Vista 3: `Carga por Desarrollador`
- **Layout:** `Board` *(o `Table` agrupada por `Rol`)*
- **Group by:** `Rol` (`Dev 1`, `Dev 2`, `Dev 3`, `Dev 4`)
- **Filter:** `tipo:Tarea -prioridad:P2` *(para auditar que cada Dev tiene exactamente **15 h Core P0+P1**)*
- **Sum / Aggregation:** suma de `Esfuerzo (h)` por columna (`15 h` cada uno)

### Vista 4: `Daily Stand-up (Hoy)` y `Seguimiento Diario (Dailies)`
- **Vista `Daily Stand-up (Hoy)`:**
  - **Layout:** `Board`
  - **Column by:** `Status`
  - **Filter:** `status:"Ready","In Progress","In Review"`
  - **Uso:** vista proyectada durante la Daily de 10–15 min para revisar el Daily de hoy, las tareas activas y cualquier bloqueo (`daily:blocked`).
- **Vista `Seguimiento Diario (Dailies)`:**
  - **Layout:** `Table` (o `Board` por `Status`)
  - **Filter:** `tipo:Daily`
  - **Sort by:** `Fecha inicio` (ascendente)
  - **Visible columns:** `Title`, `Status`, `Día`, `Fecha inicio`, `Labels`

### Vista 5: `Roadmap Semanal (01/12 – 08/12)`
- **Layout:** `Roadmap`
- **Date fields:** `Fecha inicio` → `Fecha fin`
- **Group by:** `Fase`
- **Zoom:** `Week` / `Month` centrado en `01/12` – `08/12` para controlar los checkpoints del `Día 1 (01/12)` al `Día 8 (08/12)` (entrega límite martes `08/12/2026 23:59`).

---

## 3. Automatización completa de Backlog y Dailys

### 3.1 Configuración obligatoria en GitHub Actions (`PROJECT_URL` y `ADD_TO_PROJECT_PAT`)
En **Settings → Secrets and variables → Actions**:
1. **Variable de repositorio `PROJECT_URL`:**
   `https://github.com/orgs/IA-P1-BCN/projects/70`
2. **Secret de repositorio `ADD_TO_PROJECT_PAT`:**
   Personal Access Token (classic con scopes `repo` + `project`, o Fine-grained con acceso a Issues, Pull Requests y Organization Projects `Read & write`).

> **Degradación segura:** si `PROJECT_URL` o `ADD_TO_PROJECT_PAT` no están configurados, [`.github/scripts/kanban_automation.py`](./scripts/kanban_automation.py) escribe un aviso informativo en `$GITHUB_STEP_SUMMARY` y finaliza con código `0` para no bloquear el resto del CI.

### 3.2 Flujo automático de Backlog ([`project-kanban.yml`](./workflows/project-kanban.yml))
Ejecuta `.github/scripts/kanban_automation.py handle-kanban-event` mediante la API GraphQL/REST de GitHub:

| Evento GitHub | Condición / Referencia | Transición de `Status` y acciones |
| :--- | :--- | :--- |
| `issues.opened` | Con assignees / etiqueta `ready` / sin ellos | `In Progress` / `Ready` / `Backlog` (añade tarjeta y `Tipo = Tarea`) |
| `issues.labeled` (`ready`) | Solo si estaba en `Backlog` | `Ready` |
| `issues.reopened` | Cualquier issue de tarea | `Ready` |
| `issues.assigned` | Solo si estaba en `Backlog` o `Ready` | `In Progress` |
| `issues.unassigned` | 0 assignees y sin PR abierto | `Ready` (solo desde `In Progress`) |
| `issues.closed` | Cierre del issue | `Done` |
| `create` (rama) | Rama con `T-01..T-22` o `issue-N` | Mueve el issue vinculado a `In Progress` (solo desde `Backlog`/`Ready`) |
| `pull_request` (`opened`, `reopened`, `converted_to_draft`) | `draft == true` / `draft == false` | `In Progress` (si Draft) o `In Review` (si Ready) en PR e issues vinculados |
| `pull_request` (`ready_for_review`, `synchronize` no-draft) | PR no-draft | `In Review` en PR e issues vinculados |
| `pull_request_review` (`submitted`) | `changes_requested` | Devuelve PR e issues abiertos a `In Progress` |
| `pull_request` (`closed`, `merged == true`) | PR fusionado en `main` | `Done` en PR + issues vinculados, comenta y cierra issues abiertos como `completed` |
| `pull_request` (`closed`, `merged == false`) | PR cerrado sin fusionar | Devuelve issue abierto a `In Progress` (con assignee) o `Ready` (sin otro PR abierto) |

**Patrones de vinculación automática reconocidos:**
- En cuerpo del PR: `Closes #N`, `Fixes #N`, `Resolves #N`.
- En nombre de rama, título o cuerpo del PR: `T-01`..`T-22` (case-insensitive) o `issue-N` en nombre de rama.

### 3.3 Flujo automático de Dailys y Sync con Obsidian ([`daily-automation.yml`](./workflows/daily-automation.yml))
1. **Rollover diario (`daily-rollover`):** corre cada día a las `07:30 UTC` (`08:30 Europe/Madrid`), en cada `push` a `main` (ignorando cambios en `obsidian-vault/**` y commits `[skip ci]`) o bajo demanda (`workflow_dispatch` con input opcional `today`):
   - Asegura el issue `[Daily] YYYY-MM-DD — Día X/8` del día actual con `Tipo = Daily`, `Fecha inicio = Fecha fin = YYYY-MM-DD` y `Día` correspondiente.
   - Transiciona todos los issues `daily`:
     - `fecha < hoy`: si `daily:blocked` → `In Review`; si no → `Done` (+ `daily:done`, quita `daily:today`, cierra como `completed`).
     - `fecha == hoy`: si cerrado → `Done`; si `daily:blocked` → `In Review`; si no → `In Progress` (+ `daily:today`).
     - `fecha == hoy + 1 día`: `Ready`.
     - `fecha > hoy + 1 día`: `Backlog`.
2. **Registro de actividad diaria (`daily-activity`):** en `project-kanban.yml`, al abrir/marcar listo/cerrar un PR o cerrar un issue, añade de forma idempotente (`<!-- activity:<key> -->`) un bullet resumen en el cuerpo del `[Daily] <hoy>`.
3. **Sincronización automática con Obsidian Vault (`export-state` + `scripts/sync_vault_kanban.py`):** exporta el JSON de estado del Project v2, actualiza `obsidian-vault/03-Tareas/` y `obsidian-vault/04-Dailies/`, y hace commit `[skip ci]` en `main` únicamente si hay cambios en `obsidian-vault/`.

---

## 4. Política de uso diario (GitHub Flow + Kanban)
1. **Al empezar una tarea:** crea la rama desde `main` incluyendo el ID (ej. `feat/T-06-sql-queries`) o asígnate el Issue; pasará automáticamente a `In Progress`.
2. **Al abrir el PR hacia `main`:** usa [`.github/PULL_REQUEST_TEMPLATE.md`](./PULL_REQUEST_TEMPLATE.md) incluyendo `[T-XX]` y/o `Closes #<numero_issue>` para mover la tarjeta a `In Progress` (Draft) o `In Review` (Ready).
3. **Al aprobarse CI (`ci.yml`) y revisión cruzada:** fusiona el PR en `main`; el PR y las tarjetas vinculadas pasarán a `Done`, sus issues se cerrarán automáticamente y Obsidian Vault quedará sincronizado.

---

## 5. Aprovisionamiento rápido por CLI (`gh`)
Desde la raíz del repositorio en PowerShell:

```powershell
# 1. Conceder permiso de Projects al token de GitHub CLI (una sola vez)
gh auth refresh -s project

# 2. Crear/actualizar etiquetas, issues del backlog (sin duplicados [T-XX]) y campos del Project v2
.\scripts\setup_github_kanban.ps1
```

Si quieres crear o actualizar solo las etiquetas y los 22 issues sin modificar Projects:

```powershell
.\scripts\setup_github_kanban.ps1 -LabelsAndIssuesOnly
```
