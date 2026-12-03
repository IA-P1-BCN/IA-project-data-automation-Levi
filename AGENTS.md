# Protocolo de Proyecto para Agentes de IA — Olist Data Automation

> **Segundo Cerebro (Fuente de Verdad):** [`obsidian-vault/`](obsidian-vault/) es la memoria técnica, arquitectónica y operativa viva del proyecto. Antes de diseñar, editar código o abrir Pull Requests, consulta el vault y mantenlo sincronizado al cerrar tu sesión.

---

## 1. Inicio de sesión obligatorio (leer antes de actuar)

1. **Mapa central del proyecto:** [`obsidian-vault/00-Home/MOC-Proyecto-Olist.md`](obsidian-vault/00-Home/MOC-Proyecto-Olist.md) (arquitectura, grano, KPIs, entregas y accesos rápidos).
2. **Estado Kanban y tareas:** [`obsidian-vault/03-Tareas/MOC-Tareas-y-Kanban.md`](obsidian-vault/03-Tareas/MOC-Tareas-y-Kanban.md) y la ficha `obsidian-vault/03-Tareas/.../T-XX.md` correspondiente a tu tarea.
3. **Historial operativo de agentes:** las últimas entradas de [`agent-logs/registro-acciones.md`](agent-logs/registro-acciones.md) (estado real del entorno local, bloqueos y decisiones recientes).
4. **Daily del día:** [`obsidian-vault/04-Dailies/`](obsidian-vault/04-Dailies/) (`YYYY-MM-DD.md` de hoy).

---

## 2. Mapa rápido de consulta según el tipo de tarea

| Si vas a tocar… | Lee primero en `obsidian-vault/` |
| :--- | :--- |
| **SQL (`queries/*.sql`) o ETL (`src/olist_ETL.py`, `main.py`)** | [`Grano-y-Trampa-del-Grano.md`](obsidian-vault/01-Arquitectura-y-Conocimiento/Grano-y-Trampa-del-Grano.md), [`Consultas-SQL-y-CTEs.md`](obsidian-vault/01-Arquitectura-y-Conocimiento/Consultas-SQL-y-CTEs.md), [`Arquitectura-Pipeline.md`](obsidian-vault/01-Arquitectura-y-Conocimiento/Arquitectura-Pipeline.md), [`ADR-001`](obsidian-vault/02-Decisiones-ADR/ADR-001-CTEs-Preagregadas-Anti-Trampa-Grano.md), [`ADR-002`](obsidian-vault/02-Decisiones-ADR/ADR-002-Validacion-Automatica-y-Escritura-Atomica.md) |
| **Dashboard (`dashboard/app.py`) o métricas/KPIs** | [`Dashboard-Streamlit.md`](obsidian-vault/01-Arquitectura-y-Conocimiento/Dashboard-Streamlit.md), [`KPIs-y-Formulas.md`](obsidian-vault/01-Arquitectura-y-Conocimiento/KPIs-y-Formulas.md), [`ADR-003`](obsidian-vault/02-Decisiones-ADR/ADR-003-Streamlit-Cache-y-Filtros-por-Grano.md) |
| **GitHub Flow, CI/CD, seguridad o automatización del vault** | [`Seguridad-y-GitHub-Flow.md`](obsidian-vault/01-Arquitectura-y-Conocimiento/Seguridad-y-GitHub-Flow.md), [`CI-CD-y-Calidad.md`](obsidian-vault/01-Arquitectura-y-Conocimiento/CI-CD-y-Calidad.md), [`ADR-004`](obsidian-vault/02-Decisiones-ADR/ADR-004-GitHub-Flow-y-CI-CD-MySQL8.md), [`ADR-006`](obsidian-vault/02-Decisiones-ADR/ADR-006-Integracion-Agentes-Branch-Protection-y-Obsidian-Vivo.md) |
| **Planificación, plazos o entrega (`2026-12-08 23:59`)** | [`Roadmap-Entrega-2026-12-08.md`](obsidian-vault/00-Home/Roadmap-Entrega-2026-12-08.md), [`ADR-005`](obsidian-vault/02-Decisiones-ADR/ADR-005-Ajuste-Calendario-Entrega-08-12-2026.md) |

---

## 3. Reglas invariantes durante el desarrollo

- **Control de grano (anti-inflación ~26 %):** todas las consultas en `queries/*.sql` deben pre-agregar en CTEs (`WITH ...`) antes de hacer `JOIN`. `catalogo_productos.sql` y `vendedores.sql` **nunca** deben cruzar `order_payments`. Tolerancia de cuadre financiero en `src/olist_ETL.py`: `0,01 R$`, `0` duplicados PK y escritura atómica `.tmp` → `.bak` → `os.replace`.
- **Higiene Git y secretos:** nunca subir ni referenciar credenciales reales, `.env`, `output/` ni `kaggle/` en Git.
- **GitHub Flow estricto (`enforce_admins: true` en `main`):** **nunca** commitear ni pushear directo a `main`. Trabaja siempre en una rama temática (`feat/...`, `fix/...`, `docs/...`, `chore/...`) y abre Pull Request hacia `main`.
- **Nuevas decisiones:** si tomas una decisión técnica, de datos o de gobernanza nueva, documéntala como `ADR-00X-*.md` en `obsidian-vault/02-Decisiones-ADR/` usando el esquema YAML en español (`tipo: adr`, `id`, `titulo`, `estado`, `fecha`, `entrega_limite`, `tags`).
- **Esquema YAML único del vault:** todas las notas de `obsidian-vault/` usan claves YAML en español (`titulo`, `tipo`, `estado`, `fecha`/`fecha_creacion`/`fecha_actualizacion`). Prohibidas claves inglesas (`title`, `type`, `status`, `created`, `updated`, `date`) y prohibidos wikilinks rotos; CI los valida en `scripts/ci_audit.py`.

---

## 4. Cierre de sesión obligatorio (antes de abrir PR o entregar)

1. **Actualizar `obsidian-vault/`:**
   - En la ficha `T-XX.md` trabajada: mantener sincronizados el frontmatter (`estado`), la cabecera inline (`> **Estado:** \`...\``) y los checkboxes `- [x]`.
   - En el daily de hoy (`obsidian-vault/04-Dailies/YYYY-MM-DD.md`): anotar la evidencia real verificada (sin tocar el bloque `<!-- AUTO-ACTIVITY:START -->...<!-- AUTO-ACTIVITY:END -->`).
2. **Registrar la sesión en [`agent-logs/registro-acciones.md`](agent-logs/registro-acciones.md):** añadir una nueva entrada cronológica al final siguiendo la Sección 1, sin alterar entradas previas.
3. **Ejecutar la batería local obligatoria en verde:**
   ```powershell
   .venv\Scripts\ruff.exe check .
   .venv\Scripts\ruff.exe format --check .
   .venv\Scripts\python.exe scripts/ci_audit.py
   .venv\Scripts\python.exe -m unittest discover -s tests -v
   ```
   *(Nota: las operaciones de red contra GitHub o contra MySQL `127.0.0.1:3306` fuera del sandbox requieren autorización/ejecución fuera del aislamiento si el sandbox las bloquea).*
