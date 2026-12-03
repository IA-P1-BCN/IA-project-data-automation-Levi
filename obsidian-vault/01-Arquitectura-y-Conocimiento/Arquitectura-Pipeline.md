---
titulo: "Arquitectura del Pipeline ETL"
tipo: architecture
area: arquitectura
estado: activo
fecha_creacion: "2026-12-02"
fecha_actualizacion: "2026-12-02"
entrega_limite: "2026-12-08T23:59"
tags:
  - arquitectura
  - pipeline
  - etl
  - python
  - mysql
---

# Arquitectura del Pipeline ETL

> [!SUMMARY] Flujo de extremo a extremo
> Un único comando (`python main.py`) lee la configuración de `.env`, consulta un snapshot consistente en MySQL bajo aislamiento `REPEATABLE READ`, ejecuta las 4 consultas en `queries/*.sql`, normaliza tipos, valida grano y cuadre financiero, y promueve atómicamente los 4 CSV a `output/*.csv` para que `dashboard/app.py` los consuma con `@st.cache_data`.

## Diagrama de secuencia operativa

```mermaid
sequenceDiagram
    autonumber
    participant CLI as main.py
    participant CFG as src/config.py
    participant ETL as src/olist_ETL.py
    participant SQL as queries/*.sql
    participant DB as MySQL 8.0 (olist)
    participant OUT as output/*.csv
    participant UI as dashboard/app.py

    CLI->>CFG: get_config() + get_engine() + test_connection()
    CFG->>DB: SELECT 1
    CLI->>ETL: run_etl(config, engine, tolerance=0.01)
    ETL->>SQL: load_sql_query() para los 4 datasets
    ETL->>DB: BEGIN (isolation_level="REPEATABLE READ")
    ETL->>DB: fetch_control_totals(connection)
    loop 4 datasets en DATASET_SPECS
        ETL->>DB: pd.read_sql_query(text(query), connection)
    end
    ETL->>ETL: transform_dataset() + validate_dataset_grain()
    ETL->>ETL: validate_financial_reconciliation(tolerance=0.01)
    alt Falla grano o cuadre
        ETL-->>CLI: GrainValidationError (código salida 3, output/ intacto)
    else Todo válido
        ETL->>OUT: export_datasets_atomically() (.tmp -> .bak -> os.replace)
        ETL-->>CLI: report (duration, controls, grain, reconciliation)
    end
    UI->>OUT: csv_fingerprint() + load_csv_datasets() (@st.cache_data)
```

## Responsabilidad por módulo

### 1. Configuración y conexión (`src/config.py`)
- **`PROJECT_ROOT`:** raíz del repositorio (`Path(__file__).resolve().parent.parent`).
- **`REQUIRED_ENV_VARS`:** `("DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME")`.
- **`DatabaseConfig`:** `@dataclass(frozen=True)` con `password: str = field(repr=False)` para evitar exposición accidental de credenciales en logs o trazas.
- **`get_config(env_path)`:** carga `.env` mediante `load_dotenv(..., override=False)`, valida que no falten variables obligatorias, convierte `DB_PORT` (por defecto `3306`) y resuelve `OUTPUT_DIR` (`output`) y `QUERIES_DIR` (`queries`) con `_resolve_project_path()`.
- **`get_engine(config)`:** construye la URL `mysql+mysqlconnector` con `charset=utf8mb4` mediante `sqlalchemy.engine.URL.create` y crea el motor con `pool_pre_ping=True`.
- **`test_connection(engine)`:** ejecuta `SELECT 1` antes de iniciar el ETL.

### 2. Motor ETL (`src/olist_ETL.py`)
- **`DATASET_SPECS`:** registro contractual (`dict[str, DatasetSpec]`) para los 4 datasets (`entregas_retrasos`, `clientes_actividad`, `catalogo_productos`, `vendedores`) con su archivo SQL, CSV de salida, `pk_col`, `expected_columns`, `datetime_cols`, `int_cols` y `float_cols`.
- **Lectura previa de SQL:** `load_sql_query()` valida que los 4 `.sql` existan y no estén vacíos **antes** de abrir transacción en MySQL.
- **Snapshot consistente:** `run_etl()` abre una única conexión con `isolation_level="REPEATABLE READ"` y una sola transacción `connection.begin()`. Dentro de ella ejecuta `fetch_control_totals(connection)` y las 4 consultas SQL, evitando falsos descuadres si ocurriera una carga concurrente en InnoDB.
- **Transformación (`transform_dataset`):**
  - Fechas convertidas con `pd.to_datetime(..., errors="coerce")`.
  - Enteros convertidos a `Int64` (nullable de pandas) para preservar valores `NULL` en lugar de ocultarlos con `0`, emitiendo `logger.warning` si aparecen nulos.
  - Flotantes normalizados a `float64` y columnas reordenadas según `expected_columns`.
- **Validaciones:** `validate_dataset_grain()` y `validate_financial_reconciliation()` (detalladas en [[Grano-y-Trampa-del-Grano]] y [[ADR-002-Validacion-Automatica-y-Escritura-Atomica]]).

### 3. Escritura atómica conjunta (`export_datasets_atomically`)
Para garantizar que los 4 CSV de `output/` reflejen siempre el mismo instante y nunca quede un directorio parcialmente actualizado:
1. Escribe cada DataFrame en un archivo temporal oculto `.{output_file}.tmp` con `index=False` y `encoding="utf-8"`.
2. Si existe un CSV previo, lo mueve temporalmente a `.{output_file}.bak` mediante `os.replace`.
3. Promueve cada `.tmp` a su ruta final con `os.replace`.
4. Si cualquier promoción falla, ejecuta **rollback completo**: elimina los ya promovidos, restaura todos los `.bak` a su nombre original y limpia los `.tmp`. Solo si todos tienen éxito se eliminan los `.bak`.

### 4. Orquestador CLI (`main.py`)
- `_configure_utf8_output()` reconfigura `stdout`/`stderr` a UTF-8 en Windows para preservar acentos al redirigir salida.
- `_configure_logging()` estandariza el formato `%(asctime)s | %(levelname)-7s | %(message)s`.
- `_print_summary(report)` imprime una tabla resumen con filas, `Dup PK`, métrica auditada, diferencia y nombre del CSV.
- Códigos de salida explícitos:

| Código | Causa | Comportamiento sobre `output/` |
| :---: | :--- | :--- |
| `0` | Ejecución y validaciones completadas | 4 CSV actualizados atómicamente |
| `1` | `ValueError` de configuración en `.env` | Sin cambios |
| `2` | `SQLAlchemyError` o fallo de conexión/consulta MySQL | Sin cambios |
| `3` | `GrainValidationError` (duplicados, esquema o descuadre) | Sin cambios |
| `4` | `FileNotFoundError` (SQL ausente) o excepción inesperada | Sin cambios |

## Notas relacionadas

- Índices y carga inicial en MySQL: [[Modelo-Datos-Olist]]
- Lógica SQL anti-inflación: [[Consultas-SQL-y-CTEs]] · [[Grano-y-Trampa-del-Grano]]
- Decisión técnica asociada: [[ADR-002-Validacion-Automatica-y-Escritura-Atomica]]
- Consumo en interfaz: [[Dashboard-Streamlit]]
- Tareas vinculadas: [[T-04]], [[T-08]], [[T-09]], [[T-11]]
- Volver al índice: [[MOC-Arquitectura]]
