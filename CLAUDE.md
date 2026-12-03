# Instrucciones del Proyecto para Claude Code

Lee y cumple íntegramente [`AGENTS.md`](AGENTS.md) antes de investigar, modificar código o abrir Pull Requests.

- **Segundo Cerebro activo:** consulta [`obsidian-vault/`](obsidian-vault/) (`00-Home/MOC-Proyecto-Olist.md`, `03-Tareas/MOC-Tareas-y-Kanban.md`, ADRs en `02-Decisiones-ADR/` y notas técnicas en `01-Arquitectura-y-Conocimiento/`) antes de actuar, y actualiza fichas `T-XX.md`, daily del día y ADRs al cerrar cambios relevantes.
- **Esquema YAML y CI:** respeta las claves YAML en español en `obsidian-vault/` y verifica `0` wikilinks rotos con `.venv\Scripts\python.exe scripts/ci_audit.py`.
- **Rama y memoria operativa:** trabaja siempre en rama temática + PR hacia `main` (`enforce_admins: true`), registra cada sesión al final de [`agent-logs/registro-acciones.md`](agent-logs/registro-acciones.md) y valida con `ruff check .`, `ruff format --check .`, `scripts/ci_audit.py` y `unittest`.
