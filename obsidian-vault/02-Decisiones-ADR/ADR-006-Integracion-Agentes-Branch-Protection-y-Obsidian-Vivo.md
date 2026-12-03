---
titulo: "ADR-006: Integración de Agentes, Branch Protection y Obsidian Vivo"
id: ADR-006
tipo: adr
estado: aceptada
fecha: "2026-12-03"
entrega_limite: "2026-12-08T23:59"
tags:
  - adr
  - obsidian
  - agentes
  - github-flow
  - ci-cd
---

# ADR-006: Integración de Agentes, Branch Protection y Obsidian Vivo

> [!IMPORTANT] Decisión vigente de gobernanza y automatización
> `obsidian-vault/` pasa de documentación pasiva a **Segundo Cerebro operativo único**, conectado explícitamente a los agentes mediante `AGENTS.md` / `CLAUDE.md`, adaptado a la **Branch Protection** estricta de `main` mediante PR automático en `daily-automation.yml`, unificado con esquema YAML en español y auditado automáticamente en `scripts/ci_audit.py`.

## Contexto

Tras implantar `obsidian-vault/` el `2026-12-02` ([[ADR-005-Ajuste-Calendario-Entrega-08-12-2026]]) y hacer público el repositorio el `2026-12-03` para activar **Branch Protection** sobre `main` (`enforce_admins: true`, `0` aprobaciones requeridas para colaborador único, `required_conversation_resolution: true` y los 3 checks obligatorios de CI con `strict: true`), una auditoría del uso real de Obsidian detectó 4 brechas:

1. No existían reglas raíz (`AGENTS.md`, `CLAUDE.md`) que obligaran a los agentes de IA a consultar y actualizar `obsidian-vault/`, quedando el historial vivo desconectado en `agent-logs/registro-acciones.md`.
2. `.github/workflows/daily-automation.yml` hacía `git push origin HEAD:main` directo con `[skip ci]`, incompatible con `enforce_admins: true` y los 3 checks requeridos en `main`.
3. Convivían claves YAML en español (`tipo`, `estado`, `fecha_creacion`) e inglés (`type`, `status`, `created`, `date`), rompiendo la consulta Dataview de ADRs en [[MOC-Proyecto-Olist]] y permitiendo desajustes silenciosos entre frontmatter y cuerpo (como en [[T-16]]).
4. Los dailies futuros conservaban stand-ups prefabricados obsoletos y `scripts/ci_audit.py` no validaba la integridad del vault.

## Alternativas consideradas

1. **Mantener `obsidian-vault/` como documentación manual opcional y desactivar `enforce_admins` en `main`:** degradaría la seguridad del flujo GitHub Flow y perpetuaría la desincronización entre código, agentes y bóveda.
2. **Migrar todo a archivos sueltos fuera del vault o usar inglés en todas las notas:** rompería las 22 fichas `T-01`..`T-22` ya sincronizadas en español y obligaría a reescribir el contrato existente de `scripts/sync_vault_kanban.py`.

## Decisión

1. **Conexión explícita de agentes con el Segundo Cerebro:**
   - Crear `AGENTS.md` y `CLAUDE.md` en la raíz del repositorio definiendo `obsidian-vault/` como fuente de verdad de entrada y cierre, enlazado bidireccionalmente con `agent-logs/registro-acciones.md`.
2. **Automatización del vault compatible con Branch Protection sobre `main`:**
   - Sustituir el push directo a `main` en `.github/workflows/daily-automation.yml` por creación/actualización de PR automático desde la rama `chore/sync-obsidian-vault` (sin `[skip ci]` para disparar los 3 checks obligatorios de `ci.yml` y con intento seguro de `gh pr merge --auto --squash --delete-branch`).
   - Hacer que `scripts/sync_vault_kanban.py` sincronice también el badge `> **Estado:** \`...\`` del cuerpo de las fichas `T-XX.md` y normalice `tipo: daily`.
3. **Esquema YAML único en español y validación automática en CI:**
   - Estandarizar todas las notas de `obsidian-vault/` con claves en español (`titulo`, `tipo`, `estado`, `fecha` / `fecha_creacion` / `fecha_actualizacion`, `entrega_limite`), reparando todas las consultas Dataview.
   - Incorporar el Control #6 (`audit_obsidian_vault`) en `scripts/ci_audit.py` para exigir `AGENTS.md`, `CLAUDE.md`, frontmatter en español válido, `0` wikilinks rotos y coherencia `estado` en tareas, ADRs y dailies.

## Consecuencias

- **Positivas:** cualquier desarrollador o agente de IA parte siempre del mismo contexto verificado; CI garantiza en cada PR que el vault no acumule enlaces rotos, claves YAML incompatibles ni fichas inconsistentes; `daily-automation.yml` respeta las reglas de protección de `main`.
- **Negativas / Trade-offs:** todo cambio en notas del vault debe respetar el esquema YAML en español y mantener los wikilinks válidos para pasar `lint-and-audit` en CI.

## Referencias

- [[MOC-Proyecto-Olist]] · [[MOC-Decisiones]] · [[Guia-Uso-Obsidian]]
- [[Seguridad-y-GitHub-Flow]] · [[CI-CD-y-Calidad]] · [[2026-12-03]]
- Archivos en repositorio: `AGENTS.md`, `CLAUDE.md`, `.github/workflows/daily-automation.yml`, `scripts/sync_vault_kanban.py`, `scripts/ci_audit.py`, `agent-logs/registro-acciones.md`.
