---
tipo: tarea
id: "{{title}}"
titulo: "Título descriptivo de la tarea"
fase: "Fase-X"
prioridad: "P0"
responsable: "Dev X"
esfuerzo_h: 0
fecha_inicio: "{{date}}"
fecha_fin: "{{date}}"
entrega_limite: "2026-12-08T23:59"
estado: "ready"
dependencias: []
tags:
  - tarea
---

# {{title}} — Título de la Tarea

> [!INFO] Metadatos de Planificación
> - **Responsable:** Dev X
> - **Prioridad / Esfuerzo:** P0 · X h
> - **Ventana:** `{{date}}` → `{{date}}` (Entrega límite proyecto: `2026-12-08 23:59`)
> - **Rama Git sugerida:** `feat/{{title}}-descripcion`

---

## 🎯 Objetivo y Contexto

Describe qué problema resuelve esta tarea dentro del pipeline Olist (`MySQL → Python ETL → CSV → Streamlit`).

---

## ✅ Criterios de Aceptación

- [ ] Criterio técnico 1 (cumple contrato de grano / esquema).
- [ ] Criterio técnico 2 (sin secretos ni archivos ignorados en Git).
- [ ] Tests (`unittest`) y linter (`ruff`) en verde en PR hacia `main`.

---

## 📦 Entregables Técnicos

- Archivo(s) afectado(s): `ruta/al/archivo`
- Verificación manual o automatizada ejecutada: `comando`

---

## 🔗 Enlaces Relacionados

- Tablero principal: [[MOC-Tareas-y-Kanban]]
- Hub del proyecto: [[MOC-Proyecto-Olist]]
