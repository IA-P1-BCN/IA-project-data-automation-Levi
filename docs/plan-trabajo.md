# 📋 Plan de Trabajo — Automatización MySQL → Python → Dashboard (Olist)

> **Fuente de verdad:** [`docs/briefing.md`](./briefing.md)  
> **Ventana de ejecución:** 8 días (`01/12` – `08/12/2026 23:59`, entrega límite martes 08/12/2026 23:59)  
> **Rama de planificación:** `docs/work-plan` (basada en `main`)

---

## 1. Resumen del proyecto y reglas de gobierno

### 1.1 Flujo técnico objetivo
```text
MySQL (Olist, 99.441 pedidos)
   └──► ETL en Python (main.py + src/olist_ETL.py + src/config.py + queries/*.sql)
           └──► CSV procesados (output/*.csv)
                   └──► Dashboard interactivo en Streamlit (dashboard/app.py)
```

Un único comando (`python main.py`) extrae, valida el grano, transforma y exporta los datasets a `output/`, y `streamlit run dashboard/app.py` renderiza el dashboard sin pasos manuales externos.

### 1.2 Estado inicial del repositorio (`01/12`)
- **Rama base:** `main` sincronizada con `origin/main` y árbol de trabajo limpio.
- **Documentación existente:** `docs/briefing.md` completo (especificación única de verdad); `README.md` existe pero está vacío (`0` bytes).
- **Control de ignores:** `.gitignore` solo contiene `.idea/` — **debe ampliarse en Fase 1 (T-02)** para ignorar `.env`, `output/`, `kaggle/`, `__pycache__/`, `.venv/` y archivos locales temporales.
- **Entorno local detectado:** carpeta `Query-Uv/` en la raíz (contiene su propio `.gitignore` con `*`).
- **Pendiente de crear tras aprobación del plan:** `main.py`, `src/`, `queries/`, `output/`, `dashboard/`, `requirements.txt` y `.env.example`.

### 1.3 Equipo y reparto de responsabilidades (4 personas)
| Rol | Ámbito principal | Entregables clave |
| :--- | :--- | :--- |
| **Dev 1** | Infraestructura / MySQL / Orquestación | `.gitignore`, `.env.example`, `requirements.txt`, carga MySQL `olist`, `src/config.py`, `main.py`, `README.md`, cierre de entrega |
| **Dev 2** | SQL / Grano / Auditoría | Definición de grano y KPIs (T-01), las 4 consultas en `queries/*.sql`, auditoría SQL independiente contra MySQL, validación final de cifras |
| **Dev 3** | ETL / Validación / QA | Generador mock inicial (T-05), `src/olist_ETL.py`, validadores automáticos de grano y cuadre financiero, pruebas E2E y auditoría de seguridad |
| **Dev 4** | Dashboard Streamlit / Plotly | `dashboard/app.py`, carga con `@st.cache_data`, barra lateral con filtros, panel de KPIs (`st.metric`), ≥ 4 gráficos Plotly, `dashboard/README.md` |

### 1.4 Metodología Git: GitHub Flow sobre `main`
- **Sin rama `develop`:** `main` es la única rama permanente y debe mantenerse siempre estable y ejecutable.
- **Ramas cortas desde `main`:** todo trabajo se desarrolla en ramas temáticas (`feat/...`, `docs/...`, `chore/...`, `fix/...`), por ejemplo `chore/repo-setup`, `feat/sql-queries`, `feat/etl-grain-validation`, `feat/streamlit-dashboard`.
- **Pull Requests pequeños y revisión cruzada:** cada PR debe tener al menos **1 aprobación** de otro miembro del equipo antes de fusionarse a `main` (squash o merge limpio, borrando la rama tras el merge).
- **Prohibido hacer commits directos a `main`.**

### 1.5 Regla crítica de datos (Anti-trampa del grano)
Un pedido en Olist (`orders`, `99.441` filas) puede tener múltiples artículos (`order_items`, `112.650`), múltiples pagos (`order_payments`, `103.886`) y múltiples reseñas (`order_reviews`, `99.224`).
- **Prohibición expresa:** nunca hacer `JOIN` directo entre `orders` y tablas de detalle (`order_items`, `order_payments`, `order_reviews`) sin pre-agregar antes en CTEs por la clave adecuada. Hacerlo multiplica filas (`artículos × pagos`) e infla la facturación alrededor de un **26%**.
- **Validación automática obligatoria en cada ejecución del ETL (`src/olist_ETL.py`):**
  1. **0 duplicados** en la clave primaria del grano de cada uno de los 4 datasets.
  2. **Cuadre exacto de facturación** en los datasets de grano pedido/cliente contra `SELECT SUM(payment_value) FROM order_payments` (tolerancia máxima `0.01` R$ por redondeos flotantes).
  3. **Cuadre exacto de unidades e ingresos de producto** en los datasets de grano producto/vendedor contra `SELECT COUNT(*), SUM(price) FROM order_items`.
  4. Si cualquier validación falla, el ETL **aborta con error explícito** y no sobrescribe `output/*.csv` con datos corruptos.

### 1.6 Seguridad y credenciales
- **Nunca subir `.env` ni credenciales** en código, commits, logs o capturas.
- Mantener `.env` y `output/` en `.gitignore` desde T-02 y proveer `.env.example` con variables plantilla (`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`).
- Auditoría explícita en Fase 4 (T-16) sobre `git status` y el historial de commits para confirmar ausencia de secretos.

---

## 2. Backlog priorizado (P0, P1, P2)

### Criterios de prioridad
- **P0 (Imprescindible):** Requisitos obligatorios del briefing y criterios de evaluación (pipeline funcional, grano definido/respetado/validado, ≥ 4 KPIs, ≥ 4 gráficos de los 4 ejes, ≥ 2 filtros, documentación y seguridad).
- **P1 (Calidad y cierre):** Paralelización temprana con mocks, refinamiento UX/UI, guía del dashboard, auditoría final de cifras y ensayo de demo.
- **P2 (Extras opcionales):** Funcionalidades extra del briefing; **solo se ejecutan tras cerrar el 100% de P0 y P1** sin poner en riesgo la estabilidad de `main`.

### Desglose por fases

#### Fase 1: Diseño y Setup (`01/12 – 02/12`)
- **T-01 (P0):** Definir el grano exacto de los 4 datasets, los KPIs con fórmula matemática exacta y el contrato de columnas de cada CSV en `output/`. *(Ver Anexo A).*
- **T-02 (P0):** Configurar estructura del proyecto (`src/`, `queries/`, `output/`, `dashboard/`), completar `.gitignore` (`.env`, `output/`, `kaggle/`, `__pycache__/`, `.venv/`), crear `.env.example` y `requirements.txt` (`pandas`, `sqlalchemy`, `mysql-connector-python`, `python-dotenv`, `streamlit`, `plotly`).
- **T-03 (P0):** Instalar/configurar MySQL, crear BD `olist` (`utf8mb4`), cargar los 9 CSV de Kaggle con los nombres exactos del briefing y verificar `SELECT COUNT(*) FROM orders;` = `99.441`.
- **T-04 (P0):** Implementar `src/config.py` (carga de `.env` con `python-dotenv`, validación de variables obligatorias y creación del `Engine` de SQLAlchemy).
- **T-05 (P1):** Definir la especificación de pruebas de QA y crear un generador temporal de CSV mock (respetando el contrato de T-01) para desbloquear el desarrollo del Dashboard en paralelo desde el Día 2.

#### Fase 2: SQL y ETL con validación de grano (`02/12 – 06/12`)
- **T-06 (P0):** Escribir `queries/entregas_retrasos.sql` y `queries/clientes_actividad.sql` usando CTEs pre-agregadas por `order_id` antes de unir con `orders` y `customers`.
- **T-07 (P0):** Escribir `queries/catalogo_productos.sql` y `queries/vendedores.sql` usando CTEs pre-agregadas sin cruzar `order_items` con `order_payments`, e incluyendo `LEFT JOIN categoria_traduccion`.
- **T-08 (P0):** Implementar el motor ETL en `src/olist_ETL.py`: lectura parametrizada de `queries/*.sql`, ejecución contra MySQL, tipado consistente de fechas/numéricos y escritura atómica en `output/*.csv`.
- **T-09 (P0):** Implementar la suite de validación automática de grano y cuadre financiero dentro de `src/olist_ETL.py` (0 duplicados en PK + cuadre contra `order_payments` y `order_items`).
- **T-10 (P0):** Ejecutar auditoría SQL independiente directamente en MySQL (totales, nulos, duplicados, % retrasos) y contrastar 1:1 contra los CSV generados.
- **T-11 (P0):** Implementar `main.py` como punto de entrada único (`python main.py`) con logs legibles por etapa, resumen de filas/cuadres y manejo claro de errores (conexión BD, SQL faltante, fallo de grano).

#### Fase 3: Dashboard Streamlit (`02/12 – 07/12`)
- **T-12 (P0):** Construir la base de `dashboard/app.py`: carga de los 4 CSV con `@st.cache_data`, aviso claro si falta `output/*.csv` y barra lateral con **≥ 2 filtros interactivos** (implementaremos 4: `Año de compra`, `Estado / UF`, `Estado del pedido` y `Categoría`).
- **T-13 (P0):** Implementar la fila superior de **KPIs con `st.metric`** (5 KPIs: Facturación total, Total pedidos, Ticket medio, % entregas con retraso y Puntuación media de reseñas) recalculados dinámicamente según los filtros.
- **T-14 (P0):** Implementar **≥ 4 gráficos Plotly** cubriendo los 4 ejes obligatorios del análisis y conectarlos a los CSV reales de `output/`:
  1. **Eje Clientes:** Distribución de clientes únicos vs recurrentes y distribución de gasto / recurrencia (`clientes_actividad.csv`).
  2. **Eje Geografía:** Facturación y volumen de pedidos por estado (`UF`) y top ciudades (`entregas_retrasos.csv`).
  3. **Eje Tiempo:** Evolución mensual de pedidos, facturación y % de entregas con retraso (`entregas_retrasos.csv`).
  4. **Eje Vendedores / Categorías:** Top categorías por ingresos y puntuación media (`catalogo_productos.csv`) + Top vendedores por volumen/ingresos y tasa de retraso (`vendedores.csv`).
- **T-15 (P1):** Pulido UX/UI del dashboard (manejo de filtros sin resultados, formato monetario `R$`, títulos y tooltips claros) y redacción de `dashboard/README.md`.

#### Fase 4: Auditoría end-to-end, QA y Documentación (`06/12 – 08/12 23:59`)
- **T-16 (P0):** Pruebas end-to-end completas (`python main.py` → `streamlit run dashboard/app.py`), pruebas de casos borde (filtros combinados vacíos, falta de `.env`, fallo simulado de duplicado) y auditoría de seguridad (`.env` y `output/` fuera de Git).
- **T-17 (P0):** Redactar `README.md` completo: descripción, grano exacto, KPIs y fórmulas, requisitos, carga de MySQL, uso de `.env.example`, explicación de la automatización y comandos de ejecución.
- **T-18 (P1):** Validación final cruzada de cifras (MySQL = CSV `output/` = KPIs del Dashboard sin filtros) y firma de verificación del grano.
- **T-19 (P1):** Cierre de todos los PRs en `main`, verificación final del checklist de `docs/briefing.md` y ensayo de demo de 5 minutos.

#### Fase 5: Extras opcionales (`07/12 – 08/12`) — *Solo tras completar P0 y P1*
- **T-20 (P2):** Tabla resumen interactiva ordenable y descargable en CSV (`st.dataframe` + `st.download_button`).
- **T-21 (P2):** Mapa de Brasil por estado (`UF`, `px.scatter_geo`) con la facturación por estado en Plotly.
- **T-22 (P2):** Botón en el dashboard para volver a ejecutar el ETL desde la interfaz con limpieza de `@st.cache_data` y feedback de estado.

### Trazabilidad contra el checklist de `docs/briefing.md`
| Sección del Briefing | Requisito del Checklist | Tareas vinculadas |
| :--- | :--- | :--- |
| Configuración inicial | Instalar y configurar MySQL con la base Olist | T-03 |
| Configuración inicial | Crear entorno virtual e instalar dependencias | T-02 |
| Configuración inicial | Configurar variables de entorno para la conexión | T-02, T-04 |
| Pipeline de datos | Implementar la conexión a la base de datos | T-04 |
| Pipeline de datos | Documentar el grano y los KPIs en el README | T-01, T-17 |
| Pipeline de datos | Una consulta SQL por dataset en `queries/` | T-06, T-07 |
| Pipeline de datos | Validar el grano en cada ejecución (0 duplicados + cuadre pagos) | T-09, T-10 |
| Pipeline de datos | Exportar los CSV a `output/` | T-08 |
| Pipeline de datos | Script principal `main.py` con manejo de errores y mensajes claros | T-11 |
| Dashboard | Cargar los CSV con pandas (con `@st.cache_data`) | T-12 |
| Dashboard | KPIs principales con `st.metric` (≥ 4) | T-13 |
| Dashboard | Los 4 gráficos con Plotly (4 ejes del análisis) | T-14 |
| Dashboard | Los filtros en la barra lateral (≥ 2) | T-12 |
| Dashboard | Documentar cómo ejecutarlo | T-15, T-17 |
| Extras (opcionales) | Tabla resumen ordenable/descargable, mapa de Brasil, botón re-ejecutar ETL | T-20, T-21, T-22 |

---

## 3. Tabla de distribución equitativa de cargas (`01/12` – `08/12/2026 23:59`)

### 3.1 Planificación detallada de tareas
| ID | Fase | Tarea | Prioridad | Responsable | Dependencias | Esfuerzo (h) | Fecha prevista |
| :--- | :--- | :--- | :---: | :--- | :--- | ---: | :--- |
| T-01 | Fase 1 | Definición de grano (4 datasets), KPIs con fórmulas exactas y contrato de columnas CSV | P0 | Dev 2 | Ninguna | 3 | 01/12 |
| T-02 | Fase 1 | Setup repo, `.gitignore` (`.env`, `output/`, `kaggle/`, `__pycache__/`), `.env.example`, `requirements.txt` y estructura de carpetas | P0 | Dev 1 | Ninguna | 2 | 01/12 |
| T-03 | Fase 1 | Instalación MySQL, creación BD `olist` y carga reproducible de los 9 CSV de Kaggle (verificación `99.441` pedidos) | P0 | Dev 1 | T-02 | 4 | 01/12 – 02/12 |
| T-04 | Fase 1 | Módulo `src/config.py` (lectura `.env` con `python-dotenv` y motor SQLAlchemy/MySQL) | P0 | Dev 1 | T-02, T-03 | 2 | 02/12 |
| T-05 | Fase 1 | Especificación de reglas de QA y generador temporal de CSV mock (según contrato T-01) para desbloquear Dashboard en paralelo | P1 | Dev 3 | T-01, T-02 | 2 | 02/12 |
| T-06 | Fase 2 | Consultas `queries/entregas_retrasos.sql` y `queries/clientes_actividad.sql` (CTEs pre-agregadas sin trampa del grano) | P0 | Dev 2 | T-01, T-03 | 4 | 02/12 – 03/12 |
| T-07 | Fase 2 | Consultas `queries/catalogo_productos.sql` y `queries/vendedores.sql` (CTEs pre-agregadas + traducción de categorías) | P0 | Dev 2 | T-01, T-03 | 4 | 03/12 – 04/12 |
| T-08 | Fase 2 | Desarrollo del motor ETL en `src/olist_ETL.py` (lectura `queries/*.sql`, extracción MySQL, tipado y exportación `output/*.csv`) | P0 | Dev 3 | T-04, T-06, T-07 | 5 | 04/12 – 05/12 |
| T-09 | Fase 2 | Validación automática de grano y cuadre financiero en `src/olist_ETL.py` (0 duplicados PK + cuadre `order_payments` y `order_items`) | P0 | Dev 3 | T-08 | 4 | 05/12 |
| T-10 | Fase 2 | Auditoría SQL independiente del grano y cifras baseline contra MySQL (verificación cruzada con CSV generados) | P0 | Dev 2 | T-06, T-07, T-09 | 3 | 05/12 – 06/12 |
| T-11 | Fase 2 | Script orquestador `main.py` (ejecución con un comando, logging claro, manejo de errores y códigos de salida) | P0 | Dev 1 | T-08, T-09 | 3 | 05/12 – 06/12 |
| T-12 | Fase 3 | Base de `dashboard/app.py`: carga CSV con `@st.cache_data`, control de errores y barra lateral con ≥ 2 filtros (Año, Estado, Estado pedido, Categoría) | P0 | Dev 4 | T-01, T-05 | 3 | 02/12 – 03/12 |
| T-13 | Fase 3 | Panel superior de KPIs con `st.metric` (≥ 4 KPIs definidos) vinculados dinámicamente a los filtros | P0 | Dev 4 | T-12 | 3 | 03/12 – 04/12 |
| T-14 | Fase 3 | Implementación de ≥ 4 gráficos Plotly cubriendo los 4 ejes (clientes, geografía, tiempo, vendedores/categorías) integrados con CSV reales | P0 | Dev 4 | T-11, T-13 | 6 | 05/12 – 06/12 |
| T-15 | Fase 3 | Refinamiento visual UX/UI (estados vacíos, formato R$, tooltips) y guía `dashboard/README.md` | P1 | Dev 4 | T-14 | 3 | 06/12 – 07/12 |
| T-16 | Fase 4 | Pruebas end-to-end (`python main.py` → `streamlit run dashboard/app.py`), casos borde, auditoría de seguridad (`.env`/`output/`) y QA final | P0 | Dev 3 | T-11, T-14 | 4 | 06/12 – 07/12 |
| T-17 | Fase 4 | Documentación integral en `README.md` (grano, KPIs, instalación MySQL/Python, automatización y ejecución) | P0 | Dev 1 | T-10, T-15, T-16 | 3 | 07/12 |
| T-18 | Fase 4 | Validación final de cifras (MySQL vs CSV vs Dashboard) y firma de auditoría de grano | P1 | Dev 2 | T-16, T-17 | 1 | 08/12 |
| T-19 | Fase 4 | Cierre de PRs en `main`, verificación final del checklist de `docs/briefing.md` y ensayo de demo | P1 | Dev 1 | T-17, T-18 | 1 | 08/12 *(límite 23:59)* |
| T-20 | Fase 5 | **Extra:** Tabla resumen ordenable y descargable en CSV (`st.dataframe` + `st.download_button`) | P2 | Dev 4 | T-16 | 1,5 | 07/12 – 08/12 |
| T-21 | Fase 5 | **Extra:** Mapa de Brasil por estado (`UF`, `px.scatter_geo`) con facturación por estado | P2 | Dev 4 | T-16 | 2,5 | 07/12 – 08/12 |
| T-22 | Fase 5 | **Extra:** Botón en dashboard para relanzar el ETL con limpieza de `@st.cache_data` | P2 | Dev 3 | T-16 | 2 | 07/12 – 08/12 |

### 3.2 Balance de horas por integrante
| Integrante | Rol | Horas P0 | Horas P1 | Total Core (P0+P1) | Horas P2 (opcionales) | Total Máximo |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **Dev 1** | Infra / MySQL / Orquestación | 14 h | 1 h | **15 h** | 0 h *(apoyo revisión/infra)* | 15 h |
| **Dev 2** | SQL / Grano / Auditoría | 14 h | 1 h | **15 h** | 0 h *(apoyo validación T-21)* | 15 h |
| **Dev 3** | ETL / Validación / QA | 13 h | 2 h | **15 h** | 2 h | 17 h |
| **Dev 4** | Dashboard Streamlit / Plotly | 12 h | 3 h | **15 h** | 4 h | 19 h |
| **Total Equipo** | | **53 h** | **7 h** | **60 h** | **6 h** | **66 h** |

---

## 4. Esquema de Dailies y Checkpoints Diarios

### 4.1 Formato de Daily Stand-up
- **Duración:** 10–15 minutos máximo (hora fija diaria, sin debates largos de diseño; cualquier bloqueo técnico se resuelve después en pareja).
- **Agenda fija de 3 puntos por persona (2–3 min/persona):**
  1. **Ayer:** ¿Qué tarea o PR cerré y quedó fusionado en `main`?
  2. **Hoy:** ¿Qué tarea exacta voy a entregar hoy y en qué rama trabajo?
  3. **Bloqueos / Dependencias:** ¿Qué me frena (acceso MySQL, contrato CSV, revisión de PR, duda de grano)?

### 4.2 Checkpoints diarios (Día 1 al Día 8)
| Día | Fecha | Checkpoint de cierre del día | Responsables clave |
| :---: | :---: | :--- | :--- |
| **Día 1** | Mar 01/12 | Plan de trabajo, grano de los 4 datasets, KPIs y columnas CSV aprobados (T-01). Estructura base, `.gitignore` y `.env.example` listos en PR (T-02). Inicio carga de MySQL (T-03). | Dev 2, Dev 1 |
| **Día 2** | Mié 02/12 | BD `olist` verificada con `99.441` pedidos en `orders` (T-03). `src/config.py` funcional (T-04). CSVs mock QA generados (T-05). Arranque paralelo SQL (T-06) y base Dashboard (T-12), y puesta en marcha del Segundo Cerebro en Obsidian (`obsidian-vault/`). | Dev 1, Dev 3, Dev 2, Dev 4 |
| **Día 3** | Jue 03/12 | Cierre T-06 (`entregas_retrasos.sql`, `clientes_actividad.sql`) y avance T-07. Cierre base del Dashboard (T-12) y arranque de KPIs `st.metric` sobre mocks (T-13). | Dev 2, Dev 4 |
| **Día 4** | Vie 04/12 | Cierre T-07 (las 4 consultas `queries/*.sql` listas y revisadas en PR). Arranque del motor ETL `src/olist_ETL.py` (T-08). Cierre de KPIs `st.metric` sobre mocks (T-13). | Dev 2, Dev 3, Dev 4 |
| **Día 5** | Sáb 05/12 | Cierre `src/olist_ETL.py` y validación automática de grano/cuadre exacto contra `order_payments` y `order_items` (T-08, T-09). Arranque auditoría SQL (T-10), `main.py` (T-11) e integración de los 4 gráficos Plotly con CSV reales (T-14). | Dev 3, Dev 2, Dev 1, Dev 4 |
| **Día 6** | Dom 06/12 | Cierre auditoría SQL (T-10), `main.py` (T-11) y los 4 gráficos Plotly reales (T-14). Arranque pulido UX/UI, `dashboard/README.md` (T-15) y QA end-to-end/seguridad (T-16). | Dev 2, Dev 1, Dev 4, Dev 3 |
| **Día 7** | Lun 07/12 | Cierre T-15 y T-16 (QA E2E y auditoría de seguridad en verde). `README.md` raíz integral (T-17). Decisión Go/No-Go y arranque de extras P2 (T-20, T-21, T-22). | Dev 4, Dev 3, Dev 1 |
| **Día 8** | Mar 08/12 *(23:59)* | Cierre de extras P2 aprobados antes del freeze (T-20..T-22). Validación cruzada 1:1 MySQL vs CSV vs Dashboard (T-18). Cierre de todos los PRs en `main`, verificación 100% del checklist `docs/briefing.md`, ensayo de demo de 5 min y entrega oficial antes del martes `08/12/2026 23:59` (T-19). | Todo el equipo |

---

## Anexo A — Propuesta Fase 1 (T-01): Grano, KPIs y Contrato de CSV

> Antes de escribir consultas SQL o código Python, esta sección fija el contrato de datos para evitar la **trampa del grano** y asegurar que ETL y Dashboard hablen exactamente el mismo esquema.

### A.1 Grano exacto de los 4 datasets (`queries/*.sql` → `output/*.csv`)

#### 1. `entregas_retrasos.csv` (`queries/entregas_retrasos.sql`)
- **Grano:** **1 fila = 1 pedido (`order_id`)** — `99.441` filas esperadas.
- **Cómo evita la trampa del grano:**
  - `order_payments` se pre-agrega por `order_id` (`SUM(payment_value)`, `COUNT(*)`, `MAX(payment_installments)`, método principal por mayor importe).
  - `order_items` se pre-agrega por `order_id` (`COUNT(*)`, `SUM(price)`, `SUM(freight_value)`).
  - `order_reviews` se pre-agrega por `order_id` (`COUNT(*)`, `AVG(review_score)`).
  - Luego se hacen `LEFT JOIN` desde `orders` + `INNER JOIN customers` (relación 1:1 con `orders`).
- **Aserciones automáticas del ETL:**
  - `0` duplicados en `order_id` y `0` nulos en `order_id`.
  - Conteo de filas = `SELECT COUNT(*) FROM orders` (`99.441`).
  - `|SUM(total_pagado) - SELECT SUM(payment_value) FROM order_payments| <= 0.01`.

#### 2. `clientes_actividad.csv` (`queries/clientes_actividad.sql`)
- **Grano:** **1 fila = 1 persona cliente única (`customer_unique_id`)** — ~`96.096` filas esperadas. *(Nota: en Olist `customer_id` es 1 por pedido; la persona real es `customer_unique_id`).*
- **Cómo evita la trampa del grano:**
  - Primero se construye una CTE a nivel `order_id` (uniendo `orders`, `customers` y las pre-agregaciones por `order_id` de `order_payments`, `order_items` y `order_reviews`).
  - Después se agrupa por `customer_unique_id`. Para `customer_city` y `customer_state` de un cliente con varios pedidos en distintas ciudades, se toma la del pedido más reciente (`ROW_NUMBER() OVER (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp DESC, order_id DESC)`).
- **Aserciones automáticas del ETL:**
  - `0` duplicados en `customer_unique_id`.
  - `SUM(num_pedidos) == SELECT COUNT(*) FROM orders` (`99.441`).
  - `|SUM(gasto_total) - SELECT SUM(payment_value) FROM order_payments| <= 0.01`.

#### 3. `catalogo_productos.csv` (`queries/catalogo_productos.sql`)
- **Grano:** **1 fila = 1 producto (`product_id`)** — `32.951` filas esperadas.
- **Cómo evita la trampa del grano:**
  - **No se cruza con `order_payments`** (un pago corresponde al pedido completo, no a cada ítem; cruzarlo inflaría o asignaría erróneamente pagos en pedidos multi-producto).
  - Se pre-agrega `order_items` por `product_id` (`unidades_vendidas`, `COUNT(DISTINCT order_id)`, `SUM(price)`, `SUM(freight_value)`).
  - Las reseñas se promedian primero por `order_id` y luego por los pedidos únicos donde aparece el producto (o ponderado por pedido único del producto) para no multiplicar reseñas por número de unidades en un mismo pedido.
  - Se usa `LEFT JOIN categoria_traduccion` con `COALESCE(..., 'sin_categoria')` para conservar productos sin categoría informada.
- **Aserciones automáticas del ETL:**
  - `0` duplicados en `product_id`.
  - `SUM(unidades_vendidas) == SELECT COUNT(*) FROM order_items` (`112.650`).
  - `|SUM(ingresos_productos) - SELECT SUM(price) FROM order_items| <= 0.01`.

#### 4. `vendedores.csv` (`queries/vendedores.sql`)
- **Grano:** **1 fila = 1 vendedor (`seller_id`)** — `3.095` filas esperadas.
- **Cómo evita la trampa del grano:**
  - **No se cruza con `order_payments`**.
  - Se separa en dos CTEs independientes por `seller_id`:
    1. **Métricas de artículo (`order_items`):** `unidades_vendidas`, `num_productos_distintos`, `ingresos_productos` (`SUM(price)`), `ingresos_flete` (`SUM(freight_value)`).
    2. **Métricas de pedido (`DISTINCT seller_id, order_id`):** unido con `orders` y `order_reviews` pre-agregada por `order_id`, para calcular `num_pedidos`, `% entregas con retraso`, `review_score_medio`, `primera_venta` y `ultima_venta` sin que un pedido con 3 artículos del mismo vendedor cuente 3 veces en el retraso o en la reseña.
- **Aserciones automáticas del ETL:**
  - `0` duplicados en `seller_id`.
  - `SUM(unidades_vendidas) == SELECT COUNT(*) FROM order_items` (`112.650`).
  - `|SUM(ingresos_productos) - SELECT SUM(price) FROM order_items| <= 0.01`.

---

### A.2 KPIs principales y fórmulas exactas

Todos los KPIs superiores del dashboard (`st.metric`) se calculan sobre el dataset maestro de pedidos (`entregas_retrasos.csv`, grano `order_id`) tras aplicar los filtros globales activos, garantizando consistencia financiera exacta:

| # | KPI | Dataset fuente | Fórmula exacta | Formato |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Facturación total (R$)** | `entregas_retrasos.csv` | `SUM(total_pagado)` de pedidos no `canceled`/`unavailable` *(el CSV completo sí cuadra al céntimo con `SUM(order_payments.payment_value)`)* | `R$ 16.008.872,12` *(ejemplo formato)* |
| **2** | **Total de pedidos** | `entregas_retrasos.csv` | `COUNT(order_id)` *(sin filtros = `99.441`)* | Entero con separador de miles |
| **3** | **Ticket medio / AOV (R$)** | `entregas_retrasos.csv` | `SUM(total_pagado) / COUNT(order_id)` sobre los mismos pedidos no `canceled`/`unavailable` *(si `COUNT = 0`, `0,00`)* | `R$ XXX,XX` |
| **4** | **% de entregas con retraso** | `entregas_retrasos.csv` | `(COUNT(order_id WHERE es_retraso = 1) / COUNT(order_id WHERE order_status = 'delivered' AND order_delivered_customer_date IS NOT NULL AND order_estimated_delivery_date IS NOT NULL)) * 100` *(donde `es_retraso = 1` si `DATE(order_delivered_customer_date) > DATE(order_estimated_delivery_date)`)* | `XX,XX %` |
| **5** | **Puntuación media de reseñas** *(5º KPI recomendado)* | `entregas_retrasos.csv` | `AVG(review_score_medio)` sobre filas con `review_score_medio IS NOT NULL` | `X,XX / 5,0` |

> **Métrica complementaria en el eje de Clientes:** **Tasa de clientes recurrentes (%)** = `(COUNT(customer_unique_id WHERE es_cliente_recurrente = 1) / COUNT(customer_unique_id)) * 100` sobre `clientes_actividad.csv`.

---

### A.3 Contrato de columnas esperadas por CSV en `output/`

#### 1. `output/entregas_retrasos.csv` (grano: `order_id`)
| Columna | Tipo | Descripción |
| :--- | :--- | :--- |
| `order_id` | `str` (PK) | Identificador único del pedido |
| `customer_unique_id` | `str` | Identificador único de la persona cliente |
| `customer_city` | `str` | Ciudad del cliente en el pedido |
| `customer_state` | `str` | Estado brasileño (`UF`, 2 letras) |
| `order_status` | `str` | Estado del pedido (`delivered`, `shipped`, `canceled`, etc.) |
| `order_purchase_timestamp` | `datetime` | Fecha y hora de compra |
| `anio_compra` | `int` | Año extraído de `order_purchase_timestamp` (`2016`–`2018`) |
| `mes_compra` | `str` | Año-mes (`YYYY-MM`) para series temporales |
| `order_delivered_customer_date` | `datetime` | Fecha real de entrega al cliente (nullable) |
| `order_estimated_delivery_date` | `datetime` | Fecha estimada de entrega |
| `dias_entrega_real` | `float` | Días entre compra y entrega real (nullable) |
| `dias_entrega_estimada` | `float` | Días entre compra y fecha estimada |
| `dias_retraso` | `float` | Días naturales `DATEDIFF(real, estimada)` en pedidos entregados (negativo = antes de tiempo; nulo si no aplica) |
| `es_retraso` | `int` (`0`/`1`) | `1` si `order_status = 'delivered'` y la fecha de entrega real es posterior al día estimado; `0` en caso contrario |
| `num_items` | `int` | Cantidad de artículos del pedido (`COALESCE(..., 0)`) |
| `importe_productos` | `float` | Suma de `order_items.price` del pedido |
| `importe_flete` | `float` | Suma de `order_items.freight_value` del pedido |
| `num_pagos` | `int` | Número de registros de pago del pedido |
| `total_pagado` | `float` | Suma de `order_payments.payment_value` del pedido |
| `metodo_pago_principal` | `str` | `payment_type` de mayor importe en el pedido |
| `max_cuotas` | `int` | Máximo de cuotas (`payment_installments`) del pedido |
| `num_reviews` | `int` | Número de reseñas asociadas al pedido |
| `review_score_medio` | `float` | Puntuación media de reseñas del pedido (nullable si no tiene) |

#### 2. `output/clientes_actividad.csv` (grano: `customer_unique_id`)
| Columna | Tipo | Descripción |
| :--- | :--- | :--- |
| `customer_unique_id` | `str` (PK) | Identificador único de la persona cliente |
| `customer_city` | `str` | Ciudad del pedido más reciente del cliente |
| `customer_state` | `str` | Estado (`UF`) del pedido más reciente del cliente |
| `num_pedidos` | `int` | Total de pedidos realizados por el cliente (`>= 1`) |
| `es_cliente_recurrente` | `int` (`0`/`1`) | `1` si tiene más de 1 pedido no `canceled`/`unavailable`; `0` en caso contrario |
| `total_items` | `int` | Suma de artículos comprados en todos sus pedidos |
| `gasto_total` | `float` | Suma de `total_pagado` de todos sus pedidos |
| `ticket_medio` | `float` | `gasto_total / num_pedidos` |
| `primera_compra` | `datetime` | Fecha de su primer pedido |
| `ultima_compra` | `datetime` | Fecha de su último pedido |
| `anio_primera_compra` | `int` | Año de su primera compra |
| `dias_vida_cliente` | `int` | Días transcurridos entre `primera_compra` y `ultima_compra` |
| `review_score_medio` | `float` | Media de `review_score_medio` en sus pedidos con reseña |

#### 3. `output/catalogo_productos.csv` (grano: `product_id`)
| Columna | Tipo | Descripción |
| :--- | :--- | :--- |
| `product_id` | `str` (PK) | Identificador único del producto |
| `categoria_pt` | `str` | Nombre de categoría en portugués (`sin_categoria` si nulo) |
| `categoria_en` | `str` | Nombre traducido al inglés (`sin_categoria` si nulo) |
| `product_weight_g` | `float` | Peso del producto en gramos |
| `product_photos_qty` | `float` | Número de fotos publicadas |
| `unidades_vendidas` | `int` | Filas en `order_items` para ese producto (`0` si nunca vendido) |
| `num_pedidos` | `int` | Pedidos distintos (`COUNT(DISTINCT order_id)`) que contienen el producto |
| `ingresos_productos` | `float` | Suma de `order_items.price` |
| `ingresos_flete` | `float` | Suma de `order_items.freight_value` |
| `ingresos_brutos` | `float` | `ingresos_productos + ingresos_flete` |
| `precio_medio` | `float` | Precio unitario medio (`AVG(price)`) |
| `review_score_medio` | `float` | Media de reseñas de los pedidos únicos donde aparece el producto |

#### 4. `output/vendedores.csv` (grano: `seller_id`)
| Columna | Tipo | Descripción |
| :--- | :--- | :--- |
| `seller_id` | `str` (PK) | Identificador único del vendedor |
| `seller_city` | `str` | Ciudad del vendedor |
| `seller_state` | `str` | Estado (`UF`) del vendedor |
| `num_pedidos` | `int` | Pedidos distintos en los que ha vendido |
| `unidades_vendidas` | `int` | Total de ítems vendidos en `order_items` |
| `num_productos_distintos` | `int` | Productos únicos (`product_id`) vendidos |
| `ingresos_productos` | `float` | Suma de `order_items.price` |
| `ingresos_flete` | `float` | Suma de `order_items.freight_value` |
| `ingresos_totales` | `float` | `ingresos_productos + ingresos_flete` |
| `precio_medio_item` | `float` | `ingresos_productos / unidades_vendidas` |
| `pct_entregas_retraso` | `float` | `%` de sus pedidos entregados con retraso respecto a la fecha estimada |
| `review_score_medio` | `float` | Media de reseñas de sus pedidos únicos con reseña |
| `primera_venta` | `datetime` | Fecha de su primer pedido |
| `ultima_venta` | `datetime` | Fecha de su último pedido |

---

### A.4 Aplicación de filtros interactivos en el Dashboard
La barra lateral incluirá **4 filtros globales**:
1. `Año de compra` (`anio_compra` / `anio_primera_compra`)
2. `Estado / UF` (`customer_state` / `seller_state`)
3. `Estado del pedido` (`order_status`)
4. `Categoría de producto` (`categoria_en`)

Para respetar el grano de cada CSV:
- Los **KPIs superiores**, el **eje Geografía** y el **eje Tiempo** filtran directamente sobre `entregas_retrasos.csv` por Año, Estado (`customer_state`) y Estado del pedido.
- El **eje Clientes** filtra `clientes_actividad.csv` por `anio_primera_compra` y `customer_state`.
- El **eje Vendedores / Categorías** filtra `catalogo_productos.csv` por `categoria_en` y `vendedores.csv` por `seller_state` (indicando en subtítulos qué filtros aplican a cada tabla agregada para máxima transparencia analítica).
