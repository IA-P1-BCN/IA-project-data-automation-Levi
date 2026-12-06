# 📊 Olist Data Automation (`MySQL → Python ETL → CSV → Streamlit`)

[![CI — Quality, Security & MySQL E2E](https://github.com/IA-P1-BCN/IA-project-data-automation-Levi/actions/workflows/ci.yml/badge.svg)](https://github.com/IA-P1-BCN/IA-project-data-automation-Levi/actions/workflows/ci.yml)
[![CD — Delivery Bundle & Release](https://github.com/IA-P1-BCN/IA-project-data-automation-Levi/actions/workflows/cd.yml/badge.svg)](https://github.com/IA-P1-BCN/IA-project-data-automation-Levi/actions/workflows/cd.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![MySQL 8.0](https://img.shields.io/badge/MySQL-8.0-4479A1?logo=mysql&logoColor=white)
![Streamlit + Plotly](https://img.shields.io/badge/Dashboard-Streamlit%20%2B%20Plotly-FF4B4B?logo=streamlit&logoColor=white)
![Ruff](https://img.shields.io/badge/Linter-Ruff-D7FF64?logo=ruff&logoColor=black)
![Dataset Olist CC BY-NC-SA 4.0](https://img.shields.io/badge/Dataset-Olist%20CC%20BY--NC--SA%204.0-10B981)

Pipeline analítico automatizado de extremo a extremo sobre el dataset público brasileño de e-commerce **Olist** (**99.441 pedidos**, **96.096 clientes únicos**, `2016-09-04` a `2018-10-17`).  
Un único comando extrae los datos desde **MySQL**, previene la **trampa del grano** mediante CTEs SQL pre-agregadas, valida automáticamente cardinalidad y cuadre financiero al céntimo en **Python**, promueve atómicamente **4 datasets CSV** en `output/` y alimenta un **dashboard ejecutivo Dark Mode en Streamlit + Plotly** junto con una **presentación HTML interactiva**.

```text
MySQL (9 tablas Olist) ──► 4 SQL CTEs ──► python main.py (REPEATABLE READ + validación + .tmp/.bak) ──► output/*.csv ──► streamlit run dashboard/app.py
```

---

## 🧭 Tabla de Contenidos

1. [Arquitectura del Pipeline y Flujo de Automatización](#1-arquitectura-del-pipeline-y-flujo-de-automatización)
2. [Control del Grano y Prevención de la «Trampa del Grano» (~26 %)](#2-control-del-grano-y-prevención-de-la-trampa-del-grano-26-)
3. [KPIs, Fórmulas y Resultados Verificados 1:1](#3-kpis-fórmulas-y-resultados-verificados-11)
4. [Dashboard Ejecutivo (Streamlit + Plotly) y Presentación HTML](#4-dashboard-ejecutivo-streamlit--plotly-y-presentación-html)
5. [Estructura del Proyecto](#5-estructura-del-proyecto)
6. [Instalación, Configuración y Puesta en Marcha](#6-instalación-configuración-y-puesta-en-marcha)
7. [Calidad, Seguridad y CI/CD (GitHub Actions)](#7-calidad-seguridad-y-cicd-github-actions)
8. [Gobernanza, Segundo Cerebro (Obsidian) y Licencia](#8-gobernanza-segundo-cerebro-obsidian-y-licencia)

---

## 1. Arquitectura del Pipeline y Flujo de Automatización

El sistema está diseñado como un pipeline determinista sin pasos manuales intermedios. Si los datos en MySQL cambian, basta con ejecutar `python main.py` (o pulsar **Re-ejecutar ETL** en el dashboard) para recalcular, validar y publicar los resultados.

```mermaid
flowchart LR
    DB[("MySQL 8.0\n9 tablas Olist")] -->|"REPEATABLE READ\n4 CTEs (queries/*.sql)"| ETL["Motor ETL\nsrc/olist_ETL.py"]
    CFG["Configuración segura\n.env -> src/config.py"] -->|"URL.create + SELECT 1"| ETL
    ETL -->|"0 dup PK y cuadre <= 0,01 R$"| ATOM["Escritura atómica\n.tmp -> .bak -> os.replace"]
    ATOM -->|"4 CSV limpios"| OUT["output/*.csv"]
    OUT -->|"Huella mtime_ns\n@st.cache_data"| UI["Dashboard Streamlit\ndashboard/app.py"]
```

### Ciclo interno de ejecución (`main.py` + `src/olist_ETL.py`)

1. **Configuración segura (`src/config.py`):** `get_config()` lee `.env` mediante `load_dotenv(..., override=False)`, exige `DB_HOST`, `DB_USER`, `DB_PASSWORD` y `DB_NAME`, y oculta la contraseña en memoria (`DatabaseConfig.password` con `field(repr=False)`). `get_engine()` construye la conexión `mysql+mysqlconnector` con `charset=utf8mb4` y `pool_pre_ping=True`, verificada con `SELECT 1`.
2. **Pre-lectura de contratos SQL:** `load_sql_query()` verifica que los 4 archivos en `queries/*.sql` existan y no estén vacíos antes de abrir transacción en MySQL.
3. **Snapshot consistente (`REPEATABLE READ`):** `run_etl()` abre una única transacción `REPEATABLE READ` en InnoDB para extraer los totales reales de control (`fetch_control_totals`) y ejecutar las 4 consultas analíticas sobre la misma foto instantánea.
4. **Transformación y validación estricta:** `transform_dataset()` tipa fechas, normaliza flotantes y usa enteros **`Int64` nullable** (preservando `NULL` con warning en log en lugar de ocultarlos con `0`). Luego, `validate_dataset_grain()` y `validate_financial_reconciliation(tolerance=0.01)` verifican `0` nulos/duplicados en PK, cardinalidad y cuadre financiero. Si algo falla, lanza `GrainValidationError` y **`output/` permanece intacto**.
5. **Promoción atómica conjunta (`export_datasets_atomically`):** escribe los 4 CSV en temporales `.tmp`, respalda los previos en `.bak` y los promueve con `os.replace` (con **rollback completo** si falla cualquier promoción).

### Códigos de salida de `python main.py`

| Código | Significado | Estado de `output/` |
| :---: | :--- | :--- |
| **`0`** | Extracción, validación de grano y reconciliación completadas | 4 CSV actualizados atómicamente |
| **`1`** | `ValueError` de configuración (`.env` incompleto o `DB_PORT` inválido) | Sin cambios |
| **`2`** | `SQLAlchemyError` o fallo de conexión/consulta en MySQL | Sin cambios |
| **`3`** | `GrainValidationError` (duplicados PK, esquema incompleto o descuadre `> 0,01 R$`) | Sin cambios |
| **`4`** | `FileNotFoundError` (archivo `.sql` faltante) o excepción inesperada | Sin cambios |

---

## 2. Control del Grano y Prevención de la «Trampa del Grano» (~26 %)

### ¿Por qué es crítico controlar el grano?

En Olist, un mismo pedido (`orders`, `99.441` filas) puede tener múltiples artículos (`order_items`, `112.650`), múltiples pagos (`order_payments`, `103.886`) y múltiples reseñas (`order_reviews`, `99.224`).  
Si se cruzan estas tablas directamente con `JOIN` sin pre-agregar antes, cada pedido se multiplica por su producto cartesiano (`artículos × pagos × reseñas`), **inflando la facturación en torno a un 26 %** y sesgando promedios de reseñas y conteos de retrasos.

Además, un pago en `order_payments` pertenece al **pedido completo**, nunca a una línea de artículo individual. Por ello, `catalogo_productos.sql` y `vendedores.sql` **tienen prohibido cruzar `order_payments`** (regla auditada automáticamente en CI por `scripts/ci_audit.py` y `tests/test_pipeline.py`).

### Contrato de datasets y reglas de reconciliación automática

| Dataset (`output/*.csv`) | Consulta SQL | Grano (1 fila = …) | Clave Primaria (PK) | Filas reales | Regla de reconciliación automática (`tolerance = 0,01 R$`) |
| :--- | :--- | :--- | :--- | ---: | :--- |
| `entregas_retrasos.csv` | [entregas_retrasos.sql](queries/entregas_retrasos.sql) | **1 pedido** | `order_id` | `99.441` | `COUNT(*) == orders` y `SUM(total_pagado) == SUM(order_payments.payment_value)` |
| `clientes_actividad.csv` | [clientes_actividad.sql](queries/clientes_actividad.sql) | **1 persona cliente única** | `customer_unique_id` | `96.096` | `COUNT(*) == COUNT(DISTINCT customer_unique_id)`, `SUM(num_pedidos) == orders` y `SUM(gasto_total) == SUM(order_payments.payment_value)` |
| `catalogo_productos.csv` | [catalogo_productos.sql](queries/catalogo_productos.sql) | **1 producto** | `product_id` | `32.951` | Sin `order_payments`; `COUNT(*) == products`, `SUM(unidades_vendidas) == order_items` y `SUM(ingresos_productos) == SUM(order_items.price)` |
| `vendedores.csv` | [vendedores.sql](queries/vendedores.sql) | **1 vendedor** | `seller_id` | `3.095` | Sin `order_payments`; `COUNT(*) == sellers`, `SUM(unidades_vendidas) == order_items` y `SUM(ingresos_productos) == SUM(order_items.price)` |

---

## 3. KPIs, Fórmulas y Resultados Verificados 1:1

### Fórmulas implementadas en SQL y `dashboard/app.py`

| KPI | Dataset fuente | Fórmula exacta |
| :--- | :--- | :--- |
| **Facturación total (`R$`)** | `entregas_retrasos.csv` | `SUM(total_pagado)` de pedidos con `order_status NOT IN ('canceled', 'unavailable')` |
| **Total de pedidos** | `entregas_retrasos.csv` | `COUNT(order_id)` tras aplicar los filtros activos |
| **Ticket medio / AOV (`R$`)** | `entregas_retrasos.csv` | Facturación total / `COUNT(order_id)` de esos mismos pedidos facturables |
| **% Entregas con retraso** | `entregas_retrasos.csv` | `(COUNT(es_retraso = 1) / COUNT(order_status = 'delivered' con fechas válidas)) * 100`, con `es_retraso = 1` si `DATE(entrega real) > DATE(entrega estimada)` |
| **Reseña media (`X,XX / 5,0`)** | `entregas_retrasos.csv` | Media ponderada de `review_score_medio` por `num_reviews` (`SUM(review_score_medio * num_reviews) / SUM(num_reviews)` sobre pedidos evaluados, con respaldo a media simple si falta conteo) |
| **Tasa de clientes recurrentes (%)** | `clientes_actividad.csv` | `(COUNT(es_cliente_recurrente = 1) / COUNT(customer_unique_id)) * 100`, contando como válidos únicamente pedidos no `canceled` ni `unavailable` |

> **Nota sobre ETL vs. Dashboard:** `entregas_retrasos.csv` y `clientes_actividad.csv` conservan el universo completo de `99.441` pedidos (`R$ 16.008.872,12`) para garantizar la auditoría contable 1:1 contra `order_payments`. En el dashboard, `with_billable_revenue()` y `compute_order_kpis()` excluyen `canceled` y `unavailable` (`R$ 269.735,11`) para reflejar la facturación comercial neta real.

### Matriz de reconciliación verificada (`MySQL = output/*.csv = Dashboard`)

| Control / Indicador | Valor real verificado (sin filtros) | Diferencia vs. MySQL |
| :--- | :--- | :---: |
| **Pedidos totales (`orders`)** | `99.441` (`98.207` facturables; `96.470` entregados con fechas) | `0` |
| **Pagos brutos (`order_payments`)** | `R$ 16.008.872,12` | `0,00 R$` |
| **Facturación neta comercial** | **`R$ 15.739.137,01`** | `0,00 R$` |
| **Ticket medio / AOV** | **`R$ 160,26`** | `0,00 R$` |
| **% Entregas con retraso** | **`6,77 %`** (`6.534 / 96.470`; media `12,56` días reales vs. `23,74` estimados) | `0,00 %` |
| **Reseña media ponderada** | **`4,09 / 5,0`** (`4.086420` sobre `99.224` reseñas en `98.673` pedidos) | `0,00` |
| **Clientes únicos y recurrencia** | **`96.096`** clientes · **`2.888` recurrentes (`3,01 %`)** · gasto medio **`R$ 166,59`** | `0` |
| **Catálogo y vendedores** | `32.951` productos (`74` categorías) · `3.095` vendedores (`23` UFs) | `0` |
| **Unidades e ingresos de ítems** | `112.650` unidades · `R$ 13.591.643,70` producto + `R$ 2.251.909,54` flete | `0,00 R$` |

---

## 4. Dashboard Ejecutivo (Streamlit + Plotly) y Presentación HTML

El dashboard vive en [`dashboard/app.py`](dashboard/app.py) (documentado en [`dashboard/README.md`](dashboard/README.md)) y utiliza una estética **Executive Dark Mode** (`.streamlit/config.toml` con paleta `#0B0F19` / `#111827` / `#3B82F6`, tipografía `Inter` y cifras `tabular-nums`) junto con cuadrículas responsivas **`st.grid(...)`** calibradas para visualizar cada pestaña completa sin scroll vertical en escritorio.

### Caché y filtros globales por grano

- **Caché con huella `mtime_ns` (`csv_fingerprint`):** `load_csv_datasets()` usa `@st.cache_data` indexado por la marca temporal en nanosegundos de los 4 CSV. Si `python main.py` regenera `output/` con la app abierta, los datos se recargan automáticamente.
- **4 filtros globales en la barra lateral (`render_sidebar_controls`):**

| Filtro | Dataset(s) afectados | Criterio de grano |
| :--- | :--- | :--- |
| `Año de compra` | `entregas_retrasos.csv`, `clientes_actividad.csv` | `anio_compra` en pedidos; `anio_primera_compra` en clientes |
| `Estado (UF)` | `entregas_retrasos.csv`, `clientes_actividad.csv`, `vendedores.csv` | Unión de `customer_state` y `seller_state` (filtra cliente o vendedor según el dataset) |
| `Estado del pedido` | `entregas_retrasos.csv` | `order_status` directo del pedido |
| `Categoría de producto` | `catalogo_productos.csv` | `categoria_en` del producto (sin recortar pedidos ni clientes multi-categoría) |

### Las 5 pestañas y funcionalidades extra (`P2`)

1. **Clientes:** 3 sub-KPIs (`Clientes únicos`, `Tasa de recurrencia`, `Gasto medio acumulado`), gráfico donut con `%` central e histograma P99 con líneas de **Media** y **Mediana**.
2. **Geografía:** Top 15 estados (`UF`), **mapa interactivo de Brasil 100 % offline** (`px.scatter_geo` con coordenadas embebidas `BRAZIL_UF_COORDS` y tooltip en `R$`) y Top 15 ciudades en Title Case.
3. **Tiempo y Logística:** 2 gráficos combinados de doble eje (`spline`) con facturación vs. volumen de pedidos y `%` de retraso vs. días reales de entrega.
4. **Vendedores y Categorías:** Top 15 categorías, Top 15 vendedores con tooltip enriquecido y dispersión (`>= 5` pedidos) volumen vs. `%` de retraso con línea de promedio.
5. **Tabla Resumen (Extra P2):** selector con 4 vistas (`Resumen por Estado (UF)`, `Resumen por Categoría`, `Top Vendedores`, `Detalle de Pedidos`), formateo ejecutivo (`st.column_config` con `R$` y `ProgressColumn`) y descarga directa en CSV UTF-8.
- **Botón `Re-ejecutar ETL` (`btn_rerun_etl`, Extra P2):** ejecuta `run_etl()` desde la barra lateral, limpia `@st.cache_data` y recarga el panel con `st.rerun()`.

### Presentación web ejecutiva (`docs/presentacion.html`)

El repositorio incluye además [`docs/presentacion.html`](docs/presentacion.html), una presentación HTML5/CSS3/JS autocontenida de **12 diapositivas** con estética Dark Mode, gráficos **SVG nativos sin dependencias externas** (funcionan sin conexión y al exportar a PDF), simulador interactivo de la Trampa del Grano (~26 %), visor de código (`queries/entregas_retrasos.sql`, `src/olist_ETL.py`, salida CLI), vista general (`G`), notas del ponente (`N`), pantalla completa (`F`) y exportación PDF.

---

## 5. Estructura del Proyecto

```text
IA-project-data-automation/
├── main.py                         # Orquestador único del ETL (códigos de salida 0..4)
├── src/
│   ├── __init__.py
│   ├── config.py                   # Carga de .env, DatabaseConfig segura y motor SQLAlchemy
│   └── olist_ETL.py                # DATASET_SPECS, snapshot REPEATABLE READ, validación y escritura atómica
├── queries/
│   ├── entregas_retrasos.sql       # Grano pedido (order_id)
│   ├── clientes_actividad.sql      # Grano cliente único (customer_unique_id)
│   ├── catalogo_productos.sql      # Grano producto (product_id) — sin order_payments
│   └── vendedores.sql              # Grano vendedor (seller_id) — sin order_payments
├── dashboard/
│   ├── app.py                      # Dashboard Streamlit + Plotly Dark Mode responsive (st.grid)
│   └── README.md                   # Guía específica del dashboard
├── .streamlit/
│   └── config.toml                 # Tema Dark Mode nativo (#0B0F19 / #111827 / #3B82F6) e Inter
├── scripts/
│   ├── load_olist_mysql.py         # Cargador reproducible de los 9 CSV de Kaggle + 13 índices MySQL
│   ├── ci_seed_mysql.py            # Semilla sintética para el E2E de MySQL 8.0 en CI/CD
│   ├── ci_audit.py                 # Auditoría de 6 controles (estructura, Git, secretos, SQL, Obsidian)
│   ├── sync_vault_kanban.py        # Sincroniza GitHub Projects v2 -> obsidian-vault/
│   └── setup_github_kanban.ps1     # Aprovisiona etiquetas, 22 issues y tablero Kanban en GitHub
├── tests/
│   ├── test_pipeline.py            # 24 tests: SQL, seguridad, grano, rollback, AppTest y UI Dark Mode
│   ├── test_ci_audit.py            # 9 tests: auditoría del vault y escaneo de secretos
│   ├── test_kanban_automation.py   # 13 tests: eventos GitHub Kanban y rollover de Dailies
│   └── test_sync_vault_kanban.py   # 2 tests: sincronización de fichas T-XX y Dailies
├── docs/
│   ├── briefing.md                 # Especificación original del proyecto
│   ├── plan-trabajo.md             # Plan de trabajo, balance 15 h/Dev y cronograma
│   └── presentacion.html           # Presentación ejecutiva interactiva de 12 diapositivas
├── obsidian-vault/                 # Segundo Cerebro vivo (MOCs, ADRs, T-01..T-22, Dailies, Canvas)
├── agent-logs/
│   └── registro-acciones.md        # Registro cronológico obligatorio de sesiones de agentes
├── output/                         # CSV generados por el ETL (ignorado por Git)
├── .github/                        # Workflows CI/CD/Kanban/Daily, plantillas de issues/PR y guías
├── AGENTS.md / CLAUDE.md           # Protocolo obligatorio para agentes de IA
├── pyproject.toml                  # Configuración de Ruff (Python 3.12, line-length=120)
├── requirements.txt                # Dependencias reproducibles
├── .env.example                    # Plantilla de variables de entorno
└── .gitignore                      # Excluye .env, output/, kaggle/, .venv/, plugins Obsidian, etc.
```

---

## 6. Instalación, Configuración y Puesta en Marcha

### 1. Entorno Python y dependencias

```powershell
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configurar variables de entorno (`.env`)

Copia `.env.example` a `.env` y completa tus credenciales locales de MySQL:

```powershell
Copy-Item .env.example .env    # En Linux/macOS: cp .env.example .env
```

Variables esperadas en `.env`:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=tu_password_mysql
DB_NAME=olist
OUTPUT_DIR=output
QUERIES_DIR=queries
```

> 🔒 **Seguridad:** `.env`, `kaggle/` y `output/` están excluidos en `.gitignore`. Nunca subas credenciales ni artefactos generados al historial de Git.

### 3. Arrancar y apagar MySQL

El proyecto usa un **MySQL `8.0.46` local y portable** (ZIP descomprimido en `%LOCALAPPDATA%\olist-mysql`): no es un servicio de Windows ni está en el `PATH`, así que **hay que arrancarlo a mano antes de `python main.py` o del botón «Re-ejecutar ETL»** y apagarlo al terminar. Su configuración está en `%LOCALAPPDATA%\olist-mysql\my.ini` (`port=3306`, `bind-address=127.0.0.1`, `utf8mb4` / `utf8mb4_unicode_ci`), coherente con `DB_HOST`/`DB_PORT` del `.env`.

**Encender** (en una terminal propia, que debe quedar abierta mientras se use la base de datos):

```powershell
& "$env:LOCALAPPDATA\olist-mysql\mysql-8.0.46-winx64\bin\mysqld.exe" --defaults-file="$env:LOCALAPPDATA\olist-mysql\my.ini" --console
```

Está listo cuando la consola muestra `ready for connections ... port: 3306`.

**Comprobar** (desde otra terminal; pide la contraseña de `DB_USER`):

```powershell
& "$env:LOCALAPPDATA\olist-mysql\mysql-8.0.46-winx64\bin\mysql.exe" -u root -p -e "SELECT COUNT(*) FROM olist.orders;"
```

Debe devolver `99441`. La opción `-e` ejecuta la consulta y sale; para una sesión interactiva (prompt `mysql>`) omite `-e` y escribe las sentencias SQL ahí, no en PowerShell.

**Apagar** de forma ordenada al terminar:

```powershell
& "$env:LOCALAPPDATA\olist-mysql\mysql-8.0.46-winx64\bin\mysqladmin.exe" -u root -p shutdown
```

La terminal de `mysqld.exe` se cierra sola al completar el apagado. Evita cerrarla a mano: un cierre brusco obliga a InnoDB a recuperarse en el siguiente arranque.

> 💡 Si `mysql` «no se reconoce como cmdlet», es lo esperado: no está en el `PATH`; usa las rutas completas de arriba. Con MySQL instalado como servicio (MySQL Installer) se usaría `net start MySQL80` / `net stop MySQL80` desde una terminal de administrador.

### 4. Crear la base de datos y cargar Olist desde Kaggle

1. Descarga el dataset [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) y descomprímelo dentro de `kaggle/`.
2. Crea la base de datos en MySQL:
   ```sql
   CREATE DATABASE olist CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
3. Carga las 9 tablas (`VARCHAR` indexables + 13 índices no únicos) y verifica automáticamente los `99.441` pedidos:
   ```powershell
   python scripts/load_olist_mysql.py --kaggle-dir kaggle
   ```

### 5. Ejecutar el pipeline y abrir el dashboard

```powershell
# 1. Con MySQL arrancado (paso 3): extraer, validar grano/reconciliación y generar output/*.csv
python main.py

# 2. Abrir el dashboard interactivo en Streamlit
streamlit run dashboard/app.py
```

---

## 7. Calidad, Seguridad y CI/CD (GitHub Actions)

### Batería local obligatoria (QA Gate)

```powershell
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\python.exe scripts/ci_audit.py
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

- **Auditoría determinista (`scripts/ci_audit.py`, 6 controles):** valida los `17` archivos obligatorios, reglas `.gitignore`, higiene de `git ls-files`, escaneo de credenciales (`gho_`, `ghp_`, `github_pat_`, claves AWS/privadas y `DB_PASSWORD=` real en texto/JSON), contratos `WITH`/anti-`order_payments` en SQL e integridad YAML/wikilinks de `obsidian-vault/` + `AGENTS.md`/`CLAUDE.md`.
- **Suite QA (`tests/`, 50 pruebas):** cubre contratos SQL, seguridad de `DatabaseConfig`, detección de inflación ~26 %, rollback atómico `.tmp`/`.bak`, `REPEATABLE READ`, `AppTest` de Streamlit, auditoría del vault y automatización Kanban.

### Workflows en `.github/workflows/` y GitHub Flow

La rama `main` está protegida con **Branch Protection** (`enforce_admins: true`, `required_status_checks` estricto y borrado automático de ramas fusionadas):

| Workflow | Disparadores | Función principal |
| :--- | :--- | :--- |
| [`ci.yml`](.github/workflows/ci.yml) | `push` / `pull_request` → `main` | 3 jobs paralelos: `lint-and-audit` (Ruff + `ci_audit.py`), `unit-and-dashboard-tests` (`48` tests) y `mysql8-e2e-grain-check` (E2E real con servicio `mysql:8.0`, `ci_seed_mysql.py`, `main.py` y `AppTest`). |
| [`cd.yml`](.github/workflows/cd.yml) | `push` → `main`, tags `v*` | Ejecuta el gate completo + MySQL 8.0, empaqueta el código limpio con `git archive` (`olist-delivery-bundle` + `EVALUATION_REPORT.md` + `SHA256SUMS.txt`) y publica **GitHub Releases** en tags `v*`. |
| [`project-kanban.yml`](.github/workflows/project-kanban.yml) | `issues`, `pull_request`, `pull_request_review`, `create` | Transiciona tarjetas en GitHub Projects v2 y registra actividad en los Dailies. |
| [`daily-automation.yml`](.github/workflows/daily-automation.yml) | Cron diario (`07:30 UTC`), `push` → `main` | Rollover de Dailies, exportación del estado Kanban a `obsidian-vault/` vía `scripts/sync_vault_kanban.py` y apertura de PR automático desde `chore/sync-obsidian-vault`. |

Consulta los detalles técnicos en [`.github/CI_CD.md`](.github/CI_CD.md) y las 5 vistas Kanban en [`.github/KANBAN_VIEWS.md`](.github/KANBAN_VIEWS.md) (aprovisionables con [`scripts/setup_github_kanban.ps1`](scripts/setup_github_kanban.ps1)).

---

## 8. Gobernanza, Segundo Cerebro (Obsidian) y Licencia

La documentación técnica, el backlog de 22 tareas (`T-01`..`T-22`, `60 h Core` + `6 h P2`), las decisiones de arquitectura y el seguimiento diario viven en [`obsidian-vault/`](obsidian-vault/), conectados al protocolo obligatorio de agentes en [`AGENTS.md`](AGENTS.md), [`CLAUDE.md`](CLAUDE.md) y [`agent-logs/registro-acciones.md`](agent-logs/registro-acciones.md).

- **Cómo abrirlo en Obsidian:** elige **Open folder as vault** y selecciona `obsidian-vault/` (plugins, temas, snippets y `workspace*.json` locales quedan excluidos en `.gitignore`).
- **Puntos de entrada clave:**
  - [`00-Home/MOC-Proyecto-Olist.md`](obsidian-vault/00-Home/MOC-Proyecto-Olist.md) — Índice maestro del proyecto.
  - [`00-Home/Roadmap-Entrega-2026-12-08.md`](obsidian-vault/00-Home/Roadmap-Entrega-2026-12-08.md) — Cronograma hacia la entrega límite (`2026-12-08 23:59`).
  - [`00-Home/Mapa-Mental-Arquitectura.canvas`](obsidian-vault/00-Home/Mapa-Mental-Arquitectura.canvas) — Mapa visual interactivo del pipeline.
  - [`02-Decisiones-ADR/MOC-Decisiones.md`](obsidian-vault/02-Decisiones-ADR/MOC-Decisiones.md) — Registro de decisiones (`ADR-001` a `ADR-006`).
  - [`03-Tareas/MOC-Tareas-y-Kanban.md`](obsidian-vault/03-Tareas/MOC-Tareas-y-Kanban.md) — Tablero Kanban y dependencias.

### Licencia y atribución de datos

El dataset *Brazilian E-Commerce Public Dataset by Olist* se utiliza con fines académicos y analíticos bajo licencia **CC BY-NC-SA 4.0** con atribución a **Olist** (uso no comercial).
