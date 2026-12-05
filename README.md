# 📊 Automatización MySQL → Python → Dashboard (Dataset Olist)

[![CI — Quality, Security & MySQL E2E](https://github.com/IA-P1-BCN/IA-project-data-automation-Levi/actions/workflows/ci.yml/badge.svg)](https://github.com/IA-P1-BCN/IA-project-data-automation-Levi/actions/workflows/ci.yml)
[![CD — Delivery Bundle & Release](https://github.com/IA-P1-BCN/IA-project-data-automation-Levi/actions/workflows/cd.yml/badge.svg)](https://github.com/IA-P1-BCN/IA-project-data-automation-Levi/actions/workflows/cd.yml)

Pipeline analítico automatizado de extremo a extremo sobre el dataset público brasileño de e-commerce **Olist** (**99.441 pedidos**, 2016–2018).  
Un único comando extrae los datos desde **MySQL**, valida automáticamente el **grano** y el cuadre financiero en **Python**, exporta 4 datasets CSV limpios en `output/` y alimenta un **dashboard interactivo en Streamlit + Plotly**.

```text
MySQL (Olist) ──► python main.py (ETL + validación de grano) ──► output/*.csv ──► streamlit run dashboard/app.py
```

---

## 🧭 Grano de los datasets y control de la "trampa del grano"

### ¿Por qué es crítico el grano?
En Olist, un pedido (`orders`, 99.441 filas) puede tener múltiples artículos (`order_items`, 112.650), múltiples pagos (`order_payments`, 103.886) y múltiples reseñas (`order_reviews`, 99.224).  
Si se cruzan estas tablas directamente mediante `JOIN` sin pre-agregar antes, cada pedido se multiplica (`artículos × pagos`) e **infla la facturación alrededor de un 26%**.

### Grano exacto definido y validado automáticamente
Cada consulta en `queries/*.sql` usa CTEs pre-agregadas antes de realizar cruces, y `src/olist_ETL.py` verifica en **cada ejecución** que haya **0 duplicados** en la clave primaria del grano y cuadre exacto contra MySQL (tolerancia `0,01` R$):

| Dataset (`output/*.csv`) | Consulta SQL | Grano (1 fila = …) | Clave Primaria (PK) | Regla de reconciliación automática |
| :--- | :--- | :--- | :--- | :--- |
| `entregas_retrasos.csv` | [entregas_retrasos.sql](queries/entregas_retrasos.sql) | **1 pedido** | `order_id` | `COUNT(*) = orders` (99.441) y `SUM(total_pagado) = SUM(order_payments.payment_value)` |
| `clientes_actividad.csv` | [clientes_actividad.sql](queries/clientes_actividad.sql) | **1 persona cliente única** | `customer_unique_id` | `SUM(num_pedidos) = orders` y `SUM(gasto_total) = SUM(order_payments.payment_value)` |
| `catalogo_productos.csv` | [catalogo_productos.sql](queries/catalogo_productos.sql) | **1 producto** | `product_id` | Sin cruce con `order_payments`; `SUM(unidades_vendidas) = order_items` y `SUM(ingresos_productos) = SUM(order_items.price)` |
| `vendedores.csv` | [vendedores.sql](queries/vendedores.sql) | **1 vendedor** | `seller_id` | Sin cruce con `order_payments`; `SUM(unidades_vendidas) = order_items` y `SUM(ingresos_productos) = SUM(order_items.price)` |

> Si cualquier validación falla, el ETL lanza `GrainValidationError` y **no sobrescribe** los CSV en `output/`.

---

## 📈 KPIs principales y fórmulas

Los KPIs del panel superior (`st.metric`) se calculan dinámicamente sobre `entregas_retrasos.csv` tras aplicar los filtros activos:

| KPI | Fórmula exacta |
| :--- | :--- |
| **Facturación total (`R$`)** | `SUM(total_pagado)` de pedidos con `order_status NOT IN ('canceled', 'unavailable')` |
| **Total de pedidos** | `COUNT(order_id)` |
| **Ticket medio / AOV (`R$`)** | Facturación total / `COUNT(order_id)` de esos mismos pedidos facturables |
| **% Entregas con retraso** | `(COUNT(es_retraso = 1) / COUNT(order_status = 'delivered' con fechas válidas)) * 100`, con `es_retraso = 1` si `DATE(entrega real) > DATE(entrega estimada)` |
| **Reseña media (1–5)** | Media ponderada de `review_score_medio` por `num_reviews` (`SUM(review_score_medio * num_reviews) / SUM(num_reviews)` sobre pedidos con reseña y `num_reviews > 0`, con respaldo a media simple si no hay conteo) |

Métrica complementaria en el eje de clientes (`clientes_actividad.csv`): **Tasa de clientes recurrentes (%)** = `(COUNT(es_cliente_recurrente = 1) / COUNT(customer_unique_id)) * 100`, donde un cliente es recurrente si tiene más de 1 pedido no cancelado ni `unavailable`.

---

## 🏗️ Estructura del proyecto

```text
IA-project-data-automation/
├── main.py                        # Orquestador único del ETL (python main.py)
├── src/
│   ├── __init__.py
│   ├── config.py                  # Carga segura de .env y conexión SQLAlchemy
│   └── olist_ETL.py               # Motor ETL, validación de grano y escritura atómica
├── queries/
│   ├── entregas_retrasos.sql      # Grano pedido (order_id)
│   ├── clientes_actividad.sql     # Grano cliente único (customer_unique_id)
│   ├── catalogo_productos.sql     # Grano producto (product_id)
│   └── vendedores.sql             # Grano vendedor (seller_id)
├── scripts/
│   ├── load_olist_mysql.py        # Carga reproducible de los 9 CSV de Kaggle a MySQL (con índices)
│   ├── ci_seed_mysql.py           # Datos sintéticos para el E2E de MySQL 8.0 en CI/CD
│   ├── ci_audit.py                # Auditoría de estructura, seguridad y contratos SQL (CI/CD)
│   └── setup_github_kanban.ps1    # Aprovisiona etiquetas y tablero Kanban en GitHub
├── dashboard/
│   ├── app.py                     # Dashboard Streamlit + Plotly (5 KPIs, 4 ejes, 4 filtros + extras)
│   └── README.md                  # Guía específica del dashboard
├── tests/
│   └── test_pipeline.py           # Pruebas QA (contratos SQL, trampa del grano y AppTest)
├── docs/
│   ├── briefing.md                # Especificación original del proyecto
│   └── plan-trabajo.md            # Plan de trabajo, reparto de cargas y dailies
├── obsidian-vault/                # Segundo Cerebro en Obsidian (MOCs, ADRs, tareas y dailies)
├── output/                        # CSV generados (ignorado por Git)
├── .github/                       # Workflows CI/CD, plantillas de issues/PR y Kanban
├── requirements.txt
├── pyproject.toml                 # Configuración de Ruff
├── .env.example                   # Plantilla de variables de entorno
└── .gitignore
```

---

## ⚙️ Instalación y puesta en marcha

### 1. Entorno Python y dependencias
```bash
python -m venv .venv
# En Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# En Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configurar variables de entorno (`.env`)
Copia la plantilla `.env.example` a `.env` y completa tus credenciales locales de MySQL:

```bash
cp .env.example .env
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

> 🔒 **Seguridad:** `.env` y `output/` están incluidos en `.gitignore` para evitar subir credenciales o artefactos generados a Git.

### 3. Crear la base de datos y cargar Olist desde Kaggle
1. Descarga el dataset [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) y descomprímelo en la carpeta `kaggle/` (ignorada por Git).
2. Crea la base de datos en MySQL:
   ```sql
   CREATE DATABASE olist CHARACTER SET utf8mb4;
   ```
3. Carga las 9 tablas y verifica automáticamente los `99.441` pedidos:
   ```bash
   python scripts/load_olist_mysql.py --kaggle-dir kaggle
   ```

---

## ▶️ Ejecución del pipeline y dashboard

1. **Generar y validar los 4 CSV procesados en `output/`:**
   ```bash
   python main.py
   ```
2. **Abrir el dashboard interactivo en Streamlit:**
   ```bash
   streamlit run dashboard/app.py
   ```
3. **Ejecutar la suite de pruebas QA:**
   ```bash
   python -m unittest discover -s tests -v
   ```

---

## 🔄 Cómo funciona la automatización
1. `main.py` lee la configuración desde `.env` mediante `src/config.py` y valida la conexión a MySQL (`SELECT 1`).
2. `src/olist_ETL.py` consulta los totales de control reales en MySQL (`orders`, `order_payments`, `order_items`, `customers`, `products`, `sellers`).
3. Ejecuta las 4 consultas en `queries/*.sql`, normaliza fechas y tipos numéricos, comprueba `0` duplicados/nulos en la clave del grano y verifica que las sumas financieras y de unidades coincidan con MySQL.
4. Solo si todas las validaciones pasan, escribe los CSV en archivos temporales `.tmp` y los promueve atómicamente a `output/*.csv`.
5. `dashboard/app.py` lee los CSV con `@st.cache_data`, ofrece 4 filtros globales, 5 KPIs, gráficos Plotly para los 4 ejes analíticos (Clientes, Geografía + mapa de Brasil, Tiempo/Logística, Vendedores/Categorías), tabla descargable y un botón para relanzar el ETL desde la barra lateral.

---

## 📋 Gestión Kanban (GitHub Projects)

La gobernanza del proyecto sobre GitHub Flow y las **5 vistas Kanban** (`Tablero Kanban`, `Backlog Priorizado`, `Carga por Desarrollador`, `Daily Stand-up` y `Roadmap Semanal`) está documentada en [`.github/KANBAN_VIEWS.md`](.github/KANBAN_VIEWS.md), junto con formularios de Issues, plantilla de PR y workflows de CI/Projects en `.github/`.

Para crear automáticamente las etiquetas, los 22 issues del backlog (`T-01`..`T-22`) y el tablero en **GitHub Projects v2**:

```powershell
gh auth refresh -s project
.\scripts\setup_github_kanban.ps1
```

---

## 🧠 Segundo Cerebro en Obsidian (`obsidian-vault/`)

La documentación viva del proyecto está organizada como un **Vault de Obsidian** en [`obsidian-vault/`](obsidian-vault/) para navegar la arquitectura, las decisiones técnicas (ADRs), las 22 tareas (`T-01`..`T-22`) y los checkpoints diarios hacia la **entrega límite del martes 08/12/2026 a las 23:59**.

- **Cómo abrirlo:** en Obsidian elige **Open folder as vault** y selecciona la carpeta `obsidian-vault/` (solo los archivos locales `workspace.json` y `workspace-mobile.json` se excluyen en `.gitignore`).
- **Mapas y puntos de entrada clave:**
  - [`00-Home/MOC-Proyecto-Olist.md`](obsidian-vault/00-Home/MOC-Proyecto-Olist.md) — Índice maestro del proyecto y navegación por áreas.
  - [`00-Home/Roadmap-Entrega-2026-12-08.md`](obsidian-vault/00-Home/Roadmap-Entrega-2026-12-08.md) — Cronograma de 8 días (`01/12` – `08/12/2026 23:59`) y checkpoints diarios.
  - [`00-Home/Mapa-Mental-Arquitectura.canvas`](obsidian-vault/00-Home/Mapa-Mental-Arquitectura.canvas) — Canvas visual con flujo técnico, control de grano y pilares de entrega.
  - [`03-Tareas/MOC-Tareas-y-Kanban.md`](obsidian-vault/03-Tareas/MOC-Tareas-y-Kanban.md) — Backlog completo (`T-01`..`T-22`), dependencias y balance de 15 h Core/Dev.

---

## ⚙️ CI/CD y Calidad Automatizada (GitHub Actions)

Cada PR y push a `main` se evalúa automáticamente con [`ci.yml`](.github/workflows/ci.yml) (lint y formato con **Ruff**, auditoría de seguridad/contratos SQL en [`scripts/ci_audit.py`](scripts/ci_audit.py), suite `unittest` + `AppTest` y prueba E2E real contra un servicio **MySQL 8.0**). Además, [`cd.yml`](.github/workflows/cd.yml) genera el paquete limpio de entrega (`olist-delivery-bundle` + `EVALUATION_REPORT.md`) y publica **GitHub Releases** en tags `v*`. Consulta los detalles en [`.github/CI_CD.md`](.github/CI_CD.md).
