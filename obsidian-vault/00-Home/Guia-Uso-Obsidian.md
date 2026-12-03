---
tipo: guia
proyecto: IA-project-data-automation
fecha_creacion: 2026-12-02
entrega_limite: 2026-12-08T23:59
tags:
  - moc
  - guia
  - segundo-cerebro
aliases:
  - Guía de Uso Obsidian
  - Manual del Vault
---

# 📘 Guía de Uso — Segundo Cerebro en Obsidian (`obsidian-vault/`)

Esta guía explica cómo abrir y aprovechar `obsidian-vault/` como base de conocimiento viva del proyecto **Olist Data Automation** hasta la entrega límite del **martes 08/12/2026 a las 23:59**.

---

## 1. Cómo abrir el Vault en Obsidian

1. Abre la aplicación de escritorio **Obsidian**.
2. Selecciona **Open folder as vault** (*Abrir carpeta como bóveda*).
3. Elige exactamente la carpeta:
   `c:\Users\levif\PycharmProjects\IA-project-data-automation\obsidian-vault`
4. Al abrirse, puedes usar **Marcadores** (panel izquierdo) o `Ctrl+O` (Switcher rápido) para ir directo a [[MOC-Proyecto-Olist]].

> [!NOTE] Configuración lista de fábrica (`.obsidian/`)
> El vault ya incluye `.obsidian/` preconfigurado: enlaces wiki activados (`useMarkdownLinks: false`), tema oscuro limpio (`obsidian`), notas diarias apuntando a `04-Dailies/`, plantillas en `05-Templates/`, grupos de color en Graph View y marcadores clave.

---

## 2. Estructura de Carpetas (PARA / MOC)

```text
obsidian-vault/
├── .obsidian/                      # Configuración del vault (temas, grafo, daily notes, bookmarks)
├── 00-Home/                        # Punto de entrada: MOC principal, Roadmap, Guía y Canvas
├── 01-Arquitectura-y-Conocimiento/ # Notas técnicas del pipeline, grano, SQL, KPIs, Streamlit y CI/CD
├── 02-Decisiones-ADR/              # Registro de Decisiones de Arquitectura (ADR-001 .. ADR-005)
├── 03-Tareas/                      # MOC Kanban + 22 fichas T-01..T-22 en Fase-1-Setup..Fase-5-Extras
├── 04-Dailies/                     # Checkpoints y Stand-ups diarios (2026-12-01 .. 2026-12-08)
└── 05-Templates/                   # Plantillas reutilizables con YAML frontmatter
```

---

## 3. Convenciones de Metadatos YAML y Etiquetas

Todas las notas utilizan **Properties / Frontmatter YAML unificado en español** (`titulo`, `tipo`, `estado`, `fecha`/`fecha_creacion`/`fecha_actualizacion`, `entrega_limite`), validado automáticamente en CI mediante `scripts/ci_audit.py` (sin claves inglesas ni wikilinks rotos):

- **Etiquetas de color en el Grafo (`.obsidian/graph.json`):**
  - `#moc` — Índices, hubs y mapas de contenido ([[MOC-Proyecto-Olist]], [[MOC-Arquitectura]], [[MOC-Decisiones]], [[MOC-Tareas-y-Kanban]], [[MOC-Dailies-y-Checkpoints]]).
  - `#arquitectura` — Documentación técnica del sistema (`01-Arquitectura-y-Conocimiento/`).
  - `#adr` — Decisiones de arquitectura (`02-Decisiones-ADR/`).
  - `#tarea` — Fichas operativas `[[T-01]]`..`[[T-22]]` (`03-Tareas/`).
  - `#daily` — Notas diarias `[[2026-12-01]]`..`[[2026-12-08]]` (`04-Dailies/`).
  - `#entrega` — Hitos y documentos críticos vinculados al cierre del **08/12/2026 23:59**.

- **Regla de enlaces wiki (wikilinks):** usa siempre el nombre exacto de la nota sin ruta ni extensión (ej. `[[Grano-y-Trampa-del-Grano]]`, `[[T-08]]`, `[[2026-12-02]]`), o la extensión `.canvas` únicamente para `[[Mapa-Mental-Arquitectura.canvas]]`.

---

## 4. Graph View y Mapa Mental Canvas

### Graph View (`Ctrl+G`)
- Permite visualizar en tiempo real cómo se conectan las **tareas** con las **notas técnicas**, los **ADRs** y los **Dailies**.
- Los nodos se colorean automáticamente por etiqueta (`#moc`, `#tarea`, `#arquitectura`, `#adr`, `#daily`, `#entrega`).

### Canvas (`[[Mapa-Mental-Arquitectura.canvas]]`)
- Mapa visual nativo de Obsidian (sin plugins externos) que conecta:
  - Origen **MySQL (9 tablas Olist)** → **4 SQL CTEs** → **`src/olist_ETL.py`** (validación de grano + escritura atómica) → **4 CSVs (`output/`)** → **`dashboard/app.py`** (5 KPIs, 4 ejes, 4 filtros) + **CI/CD (`ci.yml` / `cd.yml`)** + **4 Devs** + **Entrega `08/12 23:59`**.

---

## 5. Flujo Diario de Trabajo del Equipo y Agentes

0. **Protocolo para agentes de IA (`AGENTS.md` / `CLAUDE.md`):** todo agente consulta `obsidian-vault/` al iniciar sesión (`[[MOC-Proyecto-Olist]]`, `[[MOC-Tareas-y-Kanban]]`, ADRs y daily del día) y sincroniza las notas + `agent-logs/registro-acciones.md` al cerrar.
1. **Al empezar el día:** abre la nota diaria desde el icono de calendario (*Open today's daily note*) o desde [[MOC-Dailies-y-Checkpoints]]. Si creas una nota nueva, Obsidian aplicará automáticamente [[Plantilla-Daily]].
2. **En el Daily Stand-up (10–15 min):** cada Dev (`Dev 1`..`Dev 4`) registra **Ayer / Hoy / Bloqueos** enlazando sus tareas (por ejemplo `[[T-08]]`, `[[T-14]]`).
3. **Durante el desarrollo:** consulta [[MOC-Arquitectura]] y [[Grano-y-Trampa-del-Grano]] ante cualquier duda de diseño, y actualiza el campo `estado` (`backlog`, `ready`, `in-progress`, `in-review`, `done`) en la ficha de tarea correspondiente (`[[T-01]]`..`[[T-22]]`).
4. **Nueva documentación o decisión:** usa la paleta de comandos (`Ctrl+P` → *Templates: Insert template*) con [[Plantilla-Tarea]], [[Plantilla-ADR]] o [[Plantilla-Nota-Tecnica]].

---

## 6. Plugins Comunitarios Recomendados (100% Opcionales)

> [!TIP] Cero dependencias obligatorias
> Este vault está diseñado para funcionar **al 100% con los Core Plugins nativos** (tablas estáticas Markdown, Mermaid, Graph View, Canvas y Bookmarks).

Si deseas superpoderes adicionales en tu instancia local de Obsidian, puedes activar *Community Plugins* e instalar:
1. **Dataview:** habilita las consultas dinámicas ya incluidas en [[MOC-Proyecto-Olist]] y [[MOC-Tareas-y-Kanban]] sobre el YAML frontmatter.
2. **Tasks:** agrega filtros de checkboxes `- [ ]` con fechas límite y prioridades.
3. **Kanban:** permite visualizar tableros arrastrables sobre listas Markdown.

---

## 7. Higiene Git del Vault

- Las configuraciones compartidas de `.obsidian/` (`app.json`, `appearance.json`, `core-plugins.json`, `daily-notes.json`, `templates.json`, `graph.json`, `bookmarks.json`) **sí** se versionan en Git para todo el equipo.
- El estado efímero y los complementos locales (`.obsidian/workspace.json`, `.obsidian/workspace-mobile.json`, `.obsidian/community-plugins.json`, `.obsidian/plugins/`, `.obsidian/themes/` y `.obsidian/snippets/`) se mantienen **ignorados en `.gitignore`** para evitar subir código externo o provocar conflictos en Pull Requests. Ver [[Seguridad-y-GitHub-Flow]].
