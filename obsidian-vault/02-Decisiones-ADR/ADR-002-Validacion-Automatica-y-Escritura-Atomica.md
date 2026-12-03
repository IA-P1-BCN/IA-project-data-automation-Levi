---
titulo: "ADR-002: Validación Automática de Grano y Escritura Atómica en ETL"
id: ADR-002
tipo: adr
estado: aceptada
fecha: "2026-12-02"
entrega_limite: "2026-12-08T23:59"
tags:
  - adr
  - etl
  - atomicidad
  - validacion
---

# ADR-002: Validación Automática de Grano y Escritura Atómica en ETL

> [!INFO] Estado: Aceptada (`2026-12-02`)
> **Ámbito:** `src/olist_ETL.py`, `main.py`

## Contexto

En un pipeline automatizado (`python main.py`), una regresión en SQL, un cambio de esquema o una escritura parcial en disco podrían sobrescribir `output/*.csv` con datos inflados o inconsistentes entre los 4 datasets mientras el dashboard los lee. Además, si las consultas se ejecutaran fuera de una transacción aislada, una carga concurrente en MySQL provocaría falsos descuadres entre `fetch_control_totals` y los DataFrames resultantes.

## Alternativas consideradas

1. **Escribir directamente con `df.to_csv("output/...")` tras cada consulta:** un fallo en el 3.er dataset deja `output/` con archivos de distintas ejecuciones; un archivo a medio escribir rompe `pd.read_csv()` en Streamlit.
2. **Validar únicamente conteo de filas:** insuficiente, porque errores de atribución o sumas infladas pueden mantener el número de filas o pasar inadvertidos sin comparar contra `order_payments` y `order_items`.

## Decisión

Implementar en `src/olist_ETL.py` un ciclo transaccional y atómico en tres capas:
1. **Lectura consistente (`run_etl`):** leer los `.sql` antes de conectar y ejecutar `fetch_control_totals(connection)` más las 4 consultas SQL dentro de una **única transacción `REPEATABLE READ`** (snapshot InnoDB).
2. **Validación estricta previa a disco (`GrainValidationError`):**
   - `transform_dataset()`: fechas con `pd.to_datetime`, enteros en `Int64` nullable (conservando `NULL` con warning en log) y floats en `float64`.
   - `validate_dataset_grain()`: dataset no vacío, columnas completas según `DATASET_SPECS`, `0` nulos y `0` duplicados en `pk_col`.
   - `validate_financial_reconciliation(..., tolerance=0.01)`: cuadre de cardinalidad, unidades/pedidos y sumas financieras (`total_pagado`, `gasto_total`, `ingresos_productos`) con tolerancia máxima `0.01` R$.
3. **Promoción atómica conjunta (`export_datasets_atomically`):** escribir primero todos los `.{file}.tmp`, respaldar previos en `.{file}.bak`, promover mediante `os.replace` y realizar **rollback completo** si cualquier paso falla.

## Consecuencias

- **Positivas:** garantiza consistencia todo-o-nada en `output/*.csv`, protege al dashboard ante fallos de grano (código de salida `3` en `main.py`) y está cubierto por `TestGrainAndReconciliation` (`test_export_rolls_back_all_csvs_when_a_promotion_fails`, `test_run_etl_reads_controls_and_queries_in_a_single_transaction`).
- **Negativas / Trade-offs:** requiere espacio temporal en disco para los `.tmp` y `.bak` durante la promoción y mantiene los 4 DataFrames en memoria simultáneamente (asumible para ~100k filas).

## Referencias

- [[Arquitectura-Pipeline]] · [[Grano-y-Trampa-del-Grano]]
- Decisión previa: [[ADR-001-CTEs-Preagregadas-Anti-Trampa-Grano]]
- Tareas: [[T-08]], [[T-09]], [[T-11]] · Índice: [[MOC-Decisiones]]
