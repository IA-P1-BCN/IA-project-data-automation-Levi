# Registro de Acciones de Agentes — Proyecto Olist

## 1. Protocolo Obligatorio para Agentes

Todo agente o swarm que trabaje en este repositorio **debe** cumplir obligatoriamente con [`AGENTS.md`](../AGENTS.md) y con los dos pasos siguientes en cada sesión:

1. **Al iniciar la sesión:**
   - Leer el Segundo Cerebro en `obsidian-vault/` ([`MOC-Proyecto-Olist.md`](../obsidian-vault/00-Home/MOC-Proyecto-Olist.md), [`MOC-Tareas-y-Kanban.md`](../obsidian-vault/03-Tareas/MOC-Tareas-y-Kanban.md), la ficha `T-XX.md` activa, los ADRs y notas técnicas aplicables y el daily del día en `obsidian-vault/04-Dailies/`).
   - Leer íntegramente `agent-logs/registro-acciones.md` para conocer el historial de acciones, el estado real verificado del proyecto, las decisiones recientes y los bloqueos vigentes antes de modificar archivos o ejecutar tareas.
2. **Al finalizar la sesión:**
   - Actualizar `obsidian-vault/` (ficha `T-XX.md` con frontmatter, cabecera `> **Estado:**` y checkboxes sincronizados; evidencia real en el daily `YYYY-MM-DD.md`; y nuevo `ADR-00X` en `02-Decisiones-ADR/` si hubo decisión técnica o de gobernanza).
   - Añadir una nueva entrada cronológica al final de este archivo (sin sobrescribir ni alterar las entradas anteriores) respetando exactamente los campos siguientes:
   - **Fecha/Hora:** fecha y hora de cierre de la sesión (formato ISO o `YYYY-MM-DD HH:MM`).
   - **Agente/Swarm:** identificador del agente o composición del swarm (coordinador y workers).
   - **Objetivo:** propósito principal asignado para la sesión.
   - **Acciones realizadas:** resumen concreto y verificable de las tareas ejecutadas.
   - **Verificaciones ejecutadas:** comandos corridos (`ruff`, `ci_audit.py`, `unittest`, SQL, E2E, etc.) con su código de salida y conteos exactos.
   - **Archivos creados/modificados:** rutas exactas de los ficheros tocados (o indicación explícita de solo lectura).
   - **Estado del proyecto:** resumen actualizado de tareas completadas, pendientes y prioritarias.
   - **Próximos pasos / Bloqueos:** acciones inmediatas recomendadas y dependencias bloqueantes activas.

---

## 2. Entrada #1 — 2026-12-03 (Auditoría exhaustiva del proyecto)

- **Fecha/Hora:** `2026-12-03 15:22` (corte oficial del proyecto: `2026-12-03`; entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Swarm de auditoría (`coordinator`, `docs-auditor`, `code-auditor`, `qa-verifier`, `log-scribe`)
- **Objetivo:** Auditar íntegramente el código, la documentación/Kanban de Obsidian, los workflows de GitHub, la batería de QA automatizada y el estado real del entorno local en `main @ a18117d`, conciliando discrepancias y estableciendo el registro obligatorio de acciones.
- **Acciones realizadas:**
  - Inspección de rama y estado Git (`main @ a18117d`, sincronizada con `origin/main`, árbol de trabajo limpio: 0 modificados, 0 sin rastrear antes de crear este registro).
  - Revisión completa de código fuente (`main.py`, `src/config.py`, `src/olist_ETL.py`, `queries/*.sql`, `dashboard/app.py`, `scripts/*.py`, `.github/workflows/*.yml`, `.github/scripts/kanban_automation.py`, `pyproject.toml`, `requirements.txt`, `.env.example`, `.gitignore`) frente a `docs/briefing.md`.
  - Auditoría documental de `docs/briefing.md`, `docs/plan-trabajo.md`, `obsidian-vault/00-Home/*`, `02-Decisiones-ADR/*`, `03-Tareas/MOC-Tareas-y-Kanban.md`, las 22 fichas `T-01.md`..`T-22.md`, `04-Dailies/2026-12-01.md`..`2026-12-08.md`, `MOC-Dailies-y-Checkpoints.md` y `.github/`.
  - Comprobación en solo lectura de ficheros locales sensibles/datos y conectividad MySQL en `127.0.0.1:3306`.
  - Creación de `agent-logs/registro-acciones.md` con el protocolo obligatorio y esta entrada inicial.
- **Verificaciones ejecutadas:**
  - `.venv\Scripts\ruff.exe check .` → exit `0` (`All checks passed!`)
  - `.venv\Scripts\ruff.exe format --check .` → exit `0` (`74 files already formatted`)
  - `.venv\Scripts\python.exe scripts/ci_audit.py` → exit `0` (5/5 `[PASS]`: estructura `17/17` archivos, `.gitignore` excluye `.env` y `output/`, `0` sensibles/`output/` rastreados, `0` credenciales, `4` consultas SQL con CTEs)
  - `.venv\Scripts\python.exe -m unittest discover -s tests -v` → exit `0`, `Ran 33 tests in 10.927s`, `OK` (0 fallos, 0 skips: `13` en `test_kanban_automation`, `18` en `test_pipeline`, `2` en `test_sync_vault_kanban`; warnings esperados de `ScriptRunContext`/`MemoryCacheStorageManager` en `TestStreamlitDashboard` y degradación segura de `kanban_automation` sin `ADD_TO_PROJECT_PAT`/`PROJECT_URL`).
  - **Estado real del entorno local:**
    - Sin `.env` (solo `.env.example`), sin `kaggle/` (0 CSVs fuente de Olist), sin `output/` (0 CSVs generados) y sin `agent-logs/` previo.
    - Sin instancia ni conectividad MySQL en `127.0.0.1:3306` (`TimeoutError` con timeout 2s; `Test-NetConnection` → `TcpTestSucceeded: False`; sin listener en `3306`, sin servicios/procesos `*mysql*`/`*maria*`, sin `mysql`/`mysqld`/`docker` en `PATH`, sin `C:\Program Files\MySQL`).
    - Nota real vs. sintético: el pipeline y el dashboard están implementados en `main` y validados con tests sintéticos y CI `mysql:8.0` (3 pedidos en `scripts/ci_seed_mysql.py`), pero **ninguna tarea ha sido validada localmente contra los `99.441` pedidos reales de Kaggle**.
- **Archivos creados/modificados:**
  - Creado: `agent-logs/registro-acciones.md` (sin modificar ningún otro archivo del repositorio).
- **Estado del proyecto:**
  - **Discrepancias clave detectadas (docs / código / Kanban):**
    1. *Fechas `HOY` desactualizadas:* `obsidian-vault/00-Home/MOC-Proyecto-Olist.md`, `Roadmap-Entrega-2026-12-08.md` y `2026-12-02.md` siguen marcando `HOY` como `2026-12-02`; `2026-12-03.md` tiene `estado: in-progress` y tag `hoy`, pero su `title`/H1 no indica `(HOY)`; `Guia-Uso-Obsidian.md` omite el estado `backlog`.
    2. *Desajuste interno en 5 fichas `done` (`T-06`, `T-07`, `T-13`, `T-14`, `T-17`):* YAML y `MOC-Tareas-y-Kanban.md` están en `done` y sus PRs (`fix/delay-revenue-metrics` #46/#47/#56 y `README.md` con `obsidian-vault/` + `08/12/2026 23:59`) ya están fusionados en `main`, pero el cuerpo sigue en `in-review` con 1 checkbox sin marcar (`T-19.md` y `Roadmap` también los citan como pendientes).
    3. *Grafo de dependencias y dailies futuras:* `T-03` (`in-progress`), `T-10` (`ready`) y `T-16` (`in-progress`) tienen dependientes ya marcados `done` (`T-04`, `T-06`..`T-09`, `T-11`..`T-15`, `T-17` y P2 `T-20`..`T-22`, incumpliendo además cerrar 100 % P0/P1 antes de P2), y los stand-ups futuros (`2026-12-03`..`08`) aún listan como pendiente trabajo ya cerrado en código.
    4. *Definiciones en `docs/plan-trabajo.md` y `.github/`:* `plan-trabajo.md` conserva `*(Pendiente de revisión)*` en Anexo A, define AOV en A.2 sin excluir `canceled`/`unavailable` y llama a `T-21` «mapa coroplético» mientras `dashboard/app.py` implementa `px.scatter_geo` (`BRAZIL_UF_COORDS`). `.github/CI_CD.md` y `Seguridad-y-GitHub-Flow.md` omiten `daily-automation.yml` y describen la versión antigua de `project-kanban.yml`.
    5. *Deuda técnica menor y entorno en código:* `dashboard/app.py` hace media simple no ponderada sobre `review_score_medio`, muestra tooltip del mapa en formato US (`:,.2f`) frente a BRL (`R$ 1.234,56`) en KPIs, mantiene `ticket_medio` distinto al de `clientes_actividad.sql` y aplica filtros por grano (`ADR-003`). Además, `src/config.py` rechaza `DB_PASSWORD` vacío y `QUERIES_DIR` no figura en `.env.example`/`README.md`; `pyproject.toml`/`.gitignore` mantienen `Query-Uv`; `ci_audit.py` no escanea `github_pat_`, `DB_PASSWORD=` ni `.json`; `catalogo_productos.sql` asume unicidad en `categoria_traduccion`; `sync_vault_kanban.py --from-github` no rankea issues duplicados como `kanban_automation.py`.
  - **Completadas (17/22 en Kanban/MOC — verificadas con datos sintéticos/CI; dependientes de `T-03`/`T-16` pendientes de validación real):**
    - Fase 1: `T-01`, `T-02`, `T-04`, `T-05`
    - Fase 2: `T-06*`, `T-07*`, `T-08`, `T-09`, `T-11`
    - Fase 3: `T-12`, `T-13*`, `T-14*`, `T-15`
    - Fase 4: `T-17*`
    - Fase 5 (P2): `T-20`, `T-21`, `T-22`
    - *(\*) Código/docs ya en `main`; solo falta actualizar su cuerpo `in-review` → `done` y marcar el último checkbox.*
  - **Pendientes (5/22 en Kanban/MOC):**
    - En curso (`in-progress`, 2): `T-03` (P0, Dev 1, plazo `2026-12-02` vencido, 2/3 checks — sin MySQL local, `.env` ni `kaggle/`) y `T-16` (P0, Dev 3, `2026-12-06..07`, 2/4 checks — QA sintética/CI OK; bloqueada por `T-03` para E2E local real con `99.441` pedidos y chequeo pre-freeze).
    - Listas / bloqueadas por entorno real (`ready`, 3): `T-10` (P0, Dev 2, `2026-12-05..06`, 0/4 checks — bloqueada por `T-03`), `T-18` (P1, Dev 2, `2026-12-08`, 0/4 checks — bloqueada por `T-03` → `T-10` y `T-16`) y `T-19` (P1, Dev 1, `2026-12-08`, 0/4 checks — bloqueada por `T-18`).
  - **Prioritarias hoy `2026-12-03` (por prioridad y bloqueo):**
    1. `T-03` (P0 — Crítica / Vencida `2026-12-02`): instalar/arrancar MySQL local en `127.0.0.1:3306`, crear `.env`, descargar los 9 CSV de Kaggle en `kaggle/` y ejecutar `scripts/load_olist_mysql.py` (`99.441` pedidos).
    2. `T-10` (P0 — Adelantar hoy tras `T-03`): ejecutar `python main.py` y la auditoría SQL independiente contra los `99.441` pedidos reales (`96.096` clientes, `32.951` productos, `3.095` vendedores, cuadre `<= 0,01 R$`).
    3. `T-16` — tramo E2E local real (P0 — tras `T-03`/`T-10`): levantar `streamlit run dashboard/app.py` sobre los `output/*.csv` reales y verificar filtros, mapa y botón `btn_rerun_etl`.
    4. Saneamiento documental/Kanban (P1 — hoy tras desbloqueo): cerrar cuerpo/checkboxes de `T-06`, `T-07`, `T-13`, `T-14`, `T-17`; actualizar `HOY` a `2026-12-03` en `00-Home/` y `2026-12-02.md`; alinear `docs/plan-trabajo.md` (Anexo A.2 y `T-21` `scatter_geo`) y `.github/CI_CD.md` (`daily-automation.yml` y `kanban_automation.py`); valorar ajuste opcional de media ponderada en `review_score_medio` y formato BRL en tooltip del mapa.
- **Próximos pasos / Bloqueos:**
  - **Bloqueo principal:** ausencia de MySQL local en `127.0.0.1:3306`, `.env` y dataset Kaggle en `kaggle/`, lo que impide generar `output/*.csv`, ejecutar `main.py` en local y validar `T-03`, `T-10`, `T-16` (E2E real) y `T-18`.
  - **Siguiente paso inmediato:** resolver `T-03` en el entorno local para desbloquear `T-10` y la validación E2E real del dashboard antes del cierre (`2026-12-08 23:59`).

---

## 3. Entrada #2 — 2026-12-03 (Aprovisionamiento MySQL real, Auditoría T-10, E2E T-16 y Saneamiento Documental)

- **Fecha/Hora:** `2026-12-03 21:00` (corte oficial del proyecto: `2026-12-03`; entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Swarm de ejecución y saneamiento (`coordinator`, `infra-db`, `e2e-auditor`, `docs-sync`, `monitor`)
- **Objetivo:** Resolver el aprovisionamiento local de MySQL `olist` y Kaggle (`T-03`), ejecutar `main.py` y la auditoría SQL independiente (`T-10`) sobre los `99.441` pedidos reales, validar el tramo E2E local del dashboard (`T-16`) y ejecutar el saneamiento documental y del tablero Kanban del `2026-12-03`.
- **Acciones realizadas:**
  - **Aprovisionamiento local MySQL + Kaggle (`infra-db`, `T-03`):** descarga del ZIP oficial de Olist (`44.717.580` bytes) y extracción de los 9 CSVs en `kaggle/` (ignorado por Git); instalación de MySQL `8.0.46` en `%LOCALAPPDATA%\olist-mysql\mysql-8.0.46-winx64` (`127.0.0.1:3306`, BD `olist` con `utf8mb4` / `utf8mb4_unicode_ci`); creación de `.env` local (ignorado por Git, sin exponer credenciales) y carga reproducible con `scripts/load_olist_mysql.py`.
  - **Ejecución ETL, auditoría SQL y E2E local real (`e2e-auditor`, `main.py`, `T-10`, `T-16`):** ejecución de `main.py` generando los 4 CSVs en `output/`, contraste SQL independiente 1:1 MySQL vs `output/*.csv` vs `dashboard/app.py`, validación `AppTest` sobre datos reales (5 KPIs, 5 pestañas, 10 gráficos Plotly, filtros combinados y caso borde vacío) y sondeo HTTP `200` de Streamlit headless.
  - **Saneamiento documental y Kanban en dos pasadas (`docs-sync`):**
    - Cierre de cuerpo (`> **Estado:**` → `done` con PR `#46`/`#47`/`#56`) y último checkbox `[x]` en `T-06.md`, `T-07.md`, `T-13.md`, `T-14.md` y `T-17.md`.
    - Actualización de `HOY` de `2026-12-02` a `2026-12-03` en `MOC-Proyecto-Olist.md`, `Roadmap-Entrega-2026-12-08.md`, `2026-12-02.md` y `2026-12-03.md`, más inclusión de `backlog` en `Guia-Uso-Obsidian.md`.
    - Alineación de `docs/plan-trabajo.md` (Anexo A sin pendiente de revisión, Ticket medio/AOV en A.2 excluyendo `canceled`/`unavailable` y `T-21` como mapa de Brasil por estado `UF`, `px.scatter_geo`) y menciones de `T-21` en `MOC-Tareas-y-Kanban.md`, `Roadmap-Entrega-2026-12-08.md` y `2026-12-07.md`.
    - Actualización de `.github/CI_CD.md` y `Seguridad-y-GitHub-Flow.md` con `.github/workflows/daily-automation.yml` y la definición vigente de `project-kanban.yml` (`Kanban & Daily Event Automation`, `handle-kanban-event` y `daily-activity`, sin etiqueta `kanban`).
    - Cierre documental de `T-03.md` (`done`, 3/3 checks) y `T-10.md` (`done`, 4/4 checks), actualización de `T-16.md` (checkbox E2E real `[x]`, `in-progress` pendiente solo de revisión pre-freeze), actualización de `MOC-Tareas-y-Kanban.md` (`19` `done`, `1` `in-progress`, `2` `ready`), adición de evidencia real en `2026-12-03.md` y registro de esta Entrada #2.
- **Verificaciones ejecutadas:**
  - `scripts/load_olist_mysql.py` (en sandbox `Errno 10060` por aislamiento hacia `127.0.0.1:3306`; con `BypassSandbox: true` → exit `0`): `customers: 99,441`, `orders: 99,441`, `order_items: 112,650`, `order_payments: 103,886`, `order_reviews: 99,224`, `products: 32,951`, `sellers: 3,095`, `geolocation: 1,000,163`, `categoria_traduccion: 71`; `SHOW TABLES` = `9` tablas; `STATISTICS` = `13` índices (`idx_*`); `SELECT COUNT(*) FROM orders` = `99,441`.
  - `.venv\Scripts\python.exe main.py` (en sandbox `Errno 10060`; con `BypassSandbox: true` → exit `0` en `30.93 s`): generados `entregas_retrasos.csv` (`21,289,691` B), `clientes_actividad.csv` (`11,357,138` B), `catalogo_productos.csv` (`3,519,352` B), `vendedores.csv` (`406,711` B).
  - Auditoría SQL independiente `T-10` (MySQL `olist` vs `output/*.csv` vs Dashboard `AppTest`):
    - Conteos (`0` nulos, `0` duplicados PK): `99.441` pedidos, `96.096` clientes únicos, `32.951` productos, `3.095` vendedores (`0` diferencia).
    - Cuadres (`0,00` diferencia): `SUM(total_pagado)` y `SUM(gasto_total)` = `16.008.872,12 R$`; `SUM(unidades_vendidas)` / `num_items` = `112.650`; `SUM(ingresos_productos)` / `importe_productos` = `13.591.643,70 R$`; `SUM(ingresos_flete)` / `importe_flete` = `2.251.909,54 R$`.
    - KPIs de negocio (`0,00` diferencia): facturación neta excluyendo `canceled`/`unavailable` (`98.207` pedidos; excl. `269.735,11 R$`) = `15.739.137,01 R$` (`R$ 15.739.137,01`); AOV = `160.264920` (`R$ 160,26`); `% retraso` (`DATE(delivered) > DATE(estimated)`, `6.534 / 96.470`) = `6.773090%` (`6.77 %`); reseña media (grano pedido) = `4.086793` (`4.09 / 5,0`).
  - Tramo E2E local `T-16` en sandbox:
    - `AppTest.from_file("dashboard/app.py")` sobre CSV reales → `0` excepciones (`96.096` clientes, `3.01 %` recurrencia, `R$ 166,59` gasto medio; 5 pestañas y 10 gráficos Plotly incluido `scattergeo` de `27` UFs; 4 vistas de Tabla Resumen + descarga; filtros `(2018, SP, delivered, bed_bath_table)` = `23.335` pedidos / `R$ 3.328.290,18` / `5.00 %` retraso; caso borde vacío `(2016, 'AC', 'approved')` = `0` pedidos, `R$ 0,00`, `3` `st.info`, `0` excepciones).
    - `.venv\Scripts\streamlit.exe run dashboard/app.py --server.headless true --server.port 8511` → `/_stcore/health` HTTP `200` (`'ok'`) y `/` HTTP `200` (`7863` bytes), detenido limpiamente en el mismo comando.
    - `git ls-files .env kaggle output` vacío (`0` archivos rastreados).
  - Verificación documental/QA en sandbox (`docs-sync`):
    - `.venv\Scripts\python.exe scripts/ci_audit.py` → exit `0` (`5/5` `[PASS]`).
    - `.venv\Scripts\python.exe -m unittest tests/test_sync_vault_kanban.py -v` → exit `0`, `Ran 2 tests`, `OK`.
- **Archivos creados/modificados:**
  - Documentación y vault modificados en el repositorio (`19` archivos):
    - `.github/CI_CD.md`
    - `docs/plan-trabajo.md`
    - `agent-logs/registro-acciones.md`
    - `obsidian-vault/00-Home/Guia-Uso-Obsidian.md`
    - `obsidian-vault/00-Home/MOC-Proyecto-Olist.md`
    - `obsidian-vault/00-Home/Roadmap-Entrega-2026-12-08.md`
    - `obsidian-vault/01-Arquitectura-y-Conocimiento/Seguridad-y-GitHub-Flow.md`
    - `obsidian-vault/03-Tareas/MOC-Tareas-y-Kanban.md`
    - `obsidian-vault/03-Tareas/Fase-1-Setup/T-03.md`
    - `obsidian-vault/03-Tareas/Fase-2-SQL-ETL/T-06.md`
    - `obsidian-vault/03-Tareas/Fase-2-SQL-ETL/T-07.md`
    - `obsidian-vault/03-Tareas/Fase-2-SQL-ETL/T-10.md`
    - `obsidian-vault/03-Tareas/Fase-3-Dashboard/T-13.md`
    - `obsidian-vault/03-Tareas/Fase-3-Dashboard/T-14.md`
    - `obsidian-vault/03-Tareas/Fase-4-QA-Entrega/T-16.md`
    - `obsidian-vault/03-Tareas/Fase-4-QA-Entrega/T-17.md`
    - `obsidian-vault/04-Dailies/2026-12-02.md`
    - `obsidian-vault/04-Dailies/2026-12-03.md`
    - `obsidian-vault/04-Dailies/2026-12-07.md`
  - Artefactos locales ignorados por Git (no rastreados): `.env`, `kaggle/` (9 CSVs), `output/` (4 CSVs) y servidor MySQL `8.0.46` en `%LOCALAPPDATA%\olist-mysql\`.
- **Estado del proyecto:**
  - **Completadas (19/22 en Kanban/MOC — 60,0 h):**
    - Fase 1: `T-01`, `T-02`, `T-03`, `T-04`, `T-05`
    - Fase 2: `T-06`, `T-07`, `T-08`, `T-09`, `T-10`, `T-11`
    - Fase 3: `T-12`, `T-13`, `T-14`, `T-15`
    - Fase 4: `T-17`
    - Fase 5 (P2): `T-20`, `T-21`, `T-22`
  - **Pendientes (3/22 en Kanban/MOC — 6,0 h):**
    - En curso (`in-progress`, 1 — `4,0 h`): `T-16` (P0, Dev 3 — QA sintético/CI y tramo E2E local real sobre `99.441` pedidos completados; pendiente únicamente la revisión final pre-freeze de `git status`/historial antes de `T-18` y `T-19`).
    - Listas (`ready`, 2 — `2,0 h`): `T-18` (P1, Dev 2, `2026-12-08` — validación final cruzada 1:1 pre-entrega) y `T-19` (P1, Dev 1, `2026-12-08 23:59` — cierre final de PRs en `main`, checklist de `docs/briefing.md` y ensayo de demo).
  - **Prioritarias siguientes:**
    1. Completar la revisión final pre-freeze de `T-16` (`git status` / historial sin secretos y batería QA completa tras los últimos cambios).
    2. Ejecutar `T-18` (firma de verificación final 1:1 MySQL = CSV = Dashboard) y `T-19` (cierre de PRs en `main`, revisión del artefacto CD y ensayo de demo) antes de la entrega límite `2026-12-08 23:59`.
    3. Deuda técnica menor opcional ya identificada en Entrada #1 (media ponderada en `review_score_medio`, formato BRL en tooltip del mapa, `QUERIES_DIR` en `.env.example`/`README.md`, ampliación de patrones en `ci_audit.py`).
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno técnico abierto; el bloqueo previo de MySQL/Kaggle/`.env` quedó resuelto con `T-03` y `T-10` en `done` y `T-16` (E2E real) validado. Nota operativa: el servicio MySQL local `127.0.0.1:3306` corre fuera del sandbox, por lo que futuros comandos locales contra MySQL requieren `BypassSandbox: true`.
  - **Siguiente paso inmediato:** completar el cierre pre-freeze de `T-16`, ejecutar `T-18` y `T-19`, y publicar los cambios documentales mediante PR hacia `main` antes del `2026-12-08 23:59`.

---

## 4. Entrada #3 — 2026-12-03 (Rama temática, Commit, Push y Pull Request hacia `main`)

- **Fecha/Hora:** `2026-12-03 21:15` (corte oficial del proyecto: `2026-12-03`; entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Agente coordinador (`Antigravity`)
- **Objetivo:** Mover los cambios documentales y del registro de acciones desde el árbol de trabajo de `main` a una rama temática dedicada (`docs/sync-2026-12-03-t03-t10-e2e`), confirmar higiene/CI, hacer commit, `git push` y abrir Pull Request hacia `main` siguiendo GitHub Flow.
- **Acciones realizadas:**
  - Creación de la rama `docs/sync-2026-12-03-t03-t10-e2e` desde `main` (`a18117d`), manteniendo `main` intacta.
  - Registro de esta Entrada #3 en `agent-logs/registro-acciones.md`.
  - Stage explícito y commit de los 19 archivos documentales/registro (`.github/CI_CD.md`, `docs/plan-trabajo.md`, `agent-logs/registro-acciones.md` y 16 archivos de `obsidian-vault/`).
  - Publicación de la rama en `origin` (`git push`) y apertura de Pull Request hacia `main` con `gh pr create` siguiendo `.github/PULL_REQUEST_TEMPLATE.md`.
- **Verificaciones ejecutadas:**
  - `.venv\Scripts\python.exe scripts/ci_audit.py` previo al commit (`5/5` `[PASS]`).
  - `git status --short` y `git diff --cached --stat` confirmando exactamente los 19 archivos documentales/registro y ausencia de `.env`, `kaggle/` y `output/`.
- **Archivos creados/modificados:**
  - Actualizado: `agent-logs/registro-acciones.md` (Entrada #3), integrado junto con los 18 archivos documentales modificados en la Entrada #2 dentro de la rama `docs/sync-2026-12-03-t03-t10-e2e`.
- **Estado del proyecto:**
  - **Completadas (19/22 — 60,0 h):** `T-01`..`T-15`, `T-17`, `T-20`..`T-22`.
  - **Pendientes (3/22 — 6,0 h):** `T-16` (`in-progress`, revisión pre-freeze), `T-18` (`ready`), `T-19` (`ready`).
  - **Prioritarias siguientes:** revisión/merge del PR en `main`, cierre final de `T-16` y ejecución de `T-18` y `T-19`.
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno.
  - **Siguiente paso inmediato:** esperar los checks de CI del Pull Request y fusionar en `main`.

---

## 5. Entrada #4 — 2026-12-03 (Renombrado de rama y apertura del PR #58)

- **Fecha/Hora:** `2026-12-03 21:28`
- **Agente/Swarm:** Agente coordinador (`Antigravity`)
- **Objetivo:** Renombrar la rama de trabajo y el Pull Request a nombres más claros y legibles para los revisores.
- **Acciones realizadas:**
  - Renombrada la rama remota y local de `docs/sync-2026-12-03-t03-t10-e2e` a `docs/actualizacion-documentacion-y-validacion-mysql`.
  - Al renombrar la rama en GitHub, el PR `#57` quedó `CLOSED` automáticamente, por lo que se abrió el nuevo PR `#58` sobre `docs/actualizacion-documentacion-y-validacion-mysql` con el título `"Actualización de documentación, validación real con MySQL y registro de agentes"`, manteniendo `Closes #28`, `Closes #34` y `[T-16]`.
  - Actualizada esta Entrada #4, verificada la auditoría CI y publicada en la rama renombrada.
- **Verificaciones ejecutadas:**
  - `.venv\Scripts\python.exe scripts/ci_audit.py` (`5/5` `[PASS]`).
  - `gh pr view 58 --json number,title,headRefName,state,url` confirmando `state: "OPEN"` y rama `docs/actualizacion-documentacion-y-validacion-mysql`.
- **Archivos creados/modificados:**
  - Actualizado: `agent-logs/registro-acciones.md` (Entrada #4).
- **Estado del proyecto:** `19/22` `done`, `1` `in-progress` (`T-16` revisión pre-freeze), `2` `ready` (`T-18`, `T-19`).
- **Próximos pasos / Bloqueos:** Revisión y merge del PR `#58` hacia `main`.

---

## 6. Entrada #5 — 2026-12-03 (Visibilidad pública y Branch Protection sobre `main`)

- **Fecha/Hora:** `2026-12-03 21:40`
- **Agente/Swarm:** Agente coordinador (`Antigravity`)
- **Objetivo:** Hacer público el repositorio tras auditar el historial y activar las reglas oficiales de protección de rama sobre `main` en GitHub.
- **Acciones realizadas:**
  - Verificado que `.venv\Scripts\python.exe scripts/ci_audit.py` (`5/5` `[PASS]`) y `git log --all --stat -- .env kaggle output` (vacío) no exponen secretos ni datos sensibles en el historial.
  - Cambiada la visibilidad de `IA-P1-BCN/IA-project-data-automation-Levi` a `public` (`private: false`) para habilitar GitHub Branch Protection (bloqueado previamente con HTTP `403` en plan Free privado).
  - Configurados los ajustes del repositorio: `delete_branch_on_merge: true`, `allow_squash_merge: true`, `allow_merge_commit: true`, `allow_rebase_merge: false`, `allow_update_branch: true`.
  - Activada Branch Protection sobre `main` mediante `gh api -X PUT .../branches/main/protection` con:
    - `enforce_admins: true` (impide push directo a `main` incluso a administradores).
    - `required_pull_request_reviews`: `1` aprobación obligatoria y `dismiss_stale_reviews: true`.
    - `required_conversation_resolution: true`.
    - `allow_force_pushes: false` y `allow_deletions: false`.
    - `required_status_checks`: `strict: true` exigiendo `Lint (Ruff) & Security/Contract Audit`, `Unit Tests, Grain Trap & Streamlit AppTest` y `MySQL 8.0 Real SQL, ETL & Dashboard E2E`.
  - Creada la rama `docs/registro-proteccion-rama-main` desde `main` (`07fbec2`, tras fusionarse el PR `#58`) para registrar esta Entrada #5 mediante PR.
- **Verificaciones ejecutadas:**
  - `gh api repos/IA-P1-BCN/IA-project-data-automation-Levi --jq "{private:.private,visibility:.visibility}"` → `{"private":false,"visibility":"public"}`.
  - `gh api repos/IA-P1-BCN/IA-project-data-automation-Levi/branches/main/protection` → HTTP `200` confirmando todas las reglas activas.
  - `.venv\Scripts\python.exe scripts/ci_audit.py` → exit `0` (`5/5` `[PASS]`).
- **Archivos creados/modificados:**
  - Actualizado: `agent-logs/registro-acciones.md` (Entrada #5).
- **Estado del proyecto:** `19/22` `done`, `1` `in-progress` (`T-16` revisión pre-freeze), `2` `ready` (`T-18`, `T-19`).
- **Próximos pasos / Bloqueos:**
  - **Nota operativa (`daily-automation.yml`):** al estar activo `enforce_admins: true` sobre `main`, el paso `git push origin HEAD:main` de `.github/workflows/daily-automation.yml` puede ser rechazado por la protección de rama; si ocurre, se deberá adaptar dicho workflow para crear un PR automático en lugar de pushear directo a `main`.
  - **Siguiente paso:** revisar/fusionar el PR de esta rama, cerrar la revisión pre-freeze de `T-16` y completar `T-18` y `T-19`.

---

## 7. Entrada #6 — 2026-12-03 (Ajuste de Branch Protection a 0 aprobaciones para colaborador único)

- **Fecha/Hora:** `2026-12-03 21:57`
- **Agente/Swarm:** Agente coordinador (`Antigravity`)
- **Objetivo:** Permitir al único colaborador activo del repositorio fusionar Pull Requests hacia `main` sin requerir aprobación de un segundo usuario, manteniendo el resto de protecciones estrictas.
- **Acciones realizadas:**
  - Actualizada la protección de `main` mediante `gh api -X PUT .../branches/main/protection` ajustando `required_approving_review_count` de `1` a `0` (`dismiss_stale_reviews: false`) y conservando `required_pull_request_reviews`, `enforce_admins: true`, `required_conversation_resolution: true`, `allow_force_pushes: false`, `allow_deletions: false` y los 3 checks obligatorios de CI con `strict: true`.
  - Añadida esta Entrada #6 en `agent-logs/registro-acciones.md` dentro de la rama `docs/registro-proteccion-rama-main` (PR `#59`).
- **Verificaciones ejecutadas:**
  - `gh api repos/IA-P1-BCN/IA-project-data-automation-Levi/branches/main/protection` confirmando `approvals: 0`, `enforce_admins: true` y los 3 checks obligatorios.
  - `gh pr view 59 --json mergeable,mergeStateStatus,reviewDecision,state,url` confirmando que desaparece el bloqueo por revisión.
- **Archivos creados/modificados:**
  - Actualizado: `agent-logs/registro-acciones.md` (Entrada #6).
- **Estado del proyecto:** `19/22` `done`, `1` `in-progress` (`T-16` revisión pre-freeze), `2` `ready` (`T-18`, `T-19`).
- **Próximos pasos / Bloqueos:** Esperar a que terminen los 3 checks de CI del nuevo commit en el PR `#59` y fusionar en `main`.


---

## 8. Entrada #7 — 2026-12-03 (Integración real de Obsidian como Segundo Cerebro, Protocolo de Agentes y PR automático en CI)

- **Fecha/Hora:** `2026-12-03 22:24` (corte oficial del proyecto: `2026-12-03`; entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Agente ejecutor (`Antigravity`)
- **Objetivo:** Convertir `obsidian-vault/` en Segundo Cerebro operativo único conectado a los agentes de IA (`AGENTS.md`, `CLAUDE.md`), adaptar `.github/workflows/daily-automation.yml` a la Branch Protection de `main`, unificar el esquema YAML en español con validación automática en `scripts/ci_audit.py`, y sanear `T-16.md`, documentación Git/CI y Dailies.
- **Acciones realizadas:**
  - **Protocolo único y conexión con agentes (Punto 1):** creación de `AGENTS.md`, `CLAUDE.md` y `obsidian-vault/02-Decisiones-ADR/ADR-006-Integracion-Agentes-Branch-Protection-y-Obsidian-Vivo.md`; actualización de la Sección 1 de `agent-logs/registro-acciones.md` enlazando `AGENTS.md` y `obsidian-vault/`.
  - **Automatización compatible con Branch Protection (Punto 2):** actualizado `.github/workflows/daily-automation.yml` para crear/actualizar un PR automático desde `chore/sync-obsidian-vault` (sin `[skip ci]` para disparar los 3 checks de CI, con `pull-requests: write` e intento seguro de `gh pr merge --auto --squash --delete-branch`); actualizado `scripts/sync_vault_kanban.py` para sincronizar también `> **Estado:** \`...\`` en el cuerpo de tareas `T-XX.md` y normalizar `tipo: daily`; actualizados los tests en `tests/test_sync_vault_kanban.py`.
  - **Esquema YAML único y auditoría en CI (Punto 3):** normalizadas las claves YAML al español (`titulo`, `tipo`, `estado`, `fecha`, `fecha_creacion`, `fecha_actualizacion`, `entrega_limite`) en 27 archivos del vault (reparando además la consulta Dataview de `04-Dailies/MOC-Dailies-y-Checkpoints.md` y la de ADRs en `MOC-Proyecto-Olist.md`); implementado el Control #6 (`audit_obsidian_vault`) en `scripts/ci_audit.py` junto con `tests/test_ci_audit.py` (5 tests).
  - **Limpieza operativa (Punto 4):** cerrado el cuerpo y 4.º checkbox de `obsidian-vault/03-Tareas/Fase-4-QA-Entrega/T-16.md` (`estado: done` coherente con el tablero); actualizados `.github/CI_CD.md`, `Seguridad-y-GitHub-Flow.md`, `CI-CD-y-Calidad.md`, `Guia-Uso-Obsidian.md`, `MOC-Proyecto-Olist.md`, `MOC-Arquitectura.md` y `MOC-Decisiones.md`; saneados `2026-12-03.md`..`2026-12-08.md` eliminando stand-ups ficticios obsoletos y preservando `AUTO-ACTIVITY` y evidencia real.
- **Verificaciones ejecutadas:**
  - `.venv\Scripts\ruff.exe check .` → exit `0` (`All checks passed!`)
  - `.venv\Scripts\ruff.exe format --check .` → exit `0` (`79 files already formatted`)
  - `.venv\Scripts\python.exe scripts/ci_audit.py` → exit `0` (`6/6` `[PASS]`, incluyendo `55` notas YAML unificadas, `0` wikilinks rotos y `AGENTS.md`/`CLAUDE.md` activos)
  - `.venv\Scripts\python.exe -m unittest discover -s tests -v` → exit `0`, `Ran 38 tests`, `OK` (`5` en `test_ci_audit`, `13` en `test_kanban_automation`, `18` en `test_pipeline`, `2` en `test_sync_vault_kanban`)
- **Archivos creados/modificados:**
  - Creados (`4`): `AGENTS.md`, `CLAUDE.md`, `obsidian-vault/02-Decisiones-ADR/ADR-006-Integracion-Agentes-Branch-Protection-y-Obsidian-Vivo.md`, `tests/test_ci_audit.py`.
  - Modificados (`36`): `.github/CI_CD.md`, `.github/workflows/daily-automation.yml`, `agent-logs/registro-acciones.md`, `scripts/ci_audit.py`, `scripts/sync_vault_kanban.py`, `tests/test_sync_vault_kanban.py`, `obsidian-vault/00-Home/{Guia-Uso-Obsidian,MOC-Proyecto-Olist,Roadmap-Entrega-2026-12-08}.md`, `obsidian-vault/01-Arquitectura-y-Conocimiento/*.md` (`9`), `obsidian-vault/02-Decisiones-ADR/{ADR-001..005,MOC-Decisiones}.md` (`6`), `obsidian-vault/03-Tareas/{MOC-Tareas-y-Kanban,Fase-4-QA-Entrega/T-16}.md` (`2`), `obsidian-vault/04-Dailies/{2026-12-01..08,MOC-Dailies-y-Checkpoints}.md` (`9`) y `obsidian-vault/05-Templates/Plantilla-Daily.md`.
- **Estado del proyecto:** `20/22` `done` (`64,0 h`), `2` `ready` (`T-18` y `T-19`, `2,0 h`).
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno.
  - **Acción manual recomendada en local:** abrir `c:\Users\levif\PycharmProjects\IA-project-data-automation\obsidian-vault` en la aplicación de escritorio **Obsidian** (*Open folder as vault*) para activar la vista de grafo, Canvas y Dataview (ya reparado).
  - **Siguiente paso técnico:** revisar/fusionar el PR de `chore/integracion-obsidian-segundo-cerebro` en `main`, verificar en GitHub Actions que `daily-automation.yml` abre PR automático si detecta cambios en el vault, y ejecutar `T-18` y `T-19` antes del `2026-12-08 23:59`.


---

## 9. Entrada #8 — 2026-12-03 (Ignorar plugins, temas y snippets locales de Obsidian en `.gitignore`)

- **Fecha/Hora:** `2026-12-03 23:44` (corte oficial del proyecto: `2026-12-03`; entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Agente ejecutor (`Antigravity`)
- **Objetivo:** Excluir en `.gitignore` los archivos generados localmente por complementos comunitarios de Obsidian (como `Dataview`), documentarlo en `Guia-Uso-Obsidian.md` y abrir Pull Request hacia `main`.
- **Acciones realizadas:**
  - Añadidas a `.gitignore` las exclusiones `obsidian-vault/.obsidian/community-plugins.json`, `obsidian-vault/.obsidian/plugins/`, `obsidian-vault/.obsidian/themes/` y `obsidian-vault/.obsidian/snippets/`.
  - Actualizada la Sección 7 (*Higiene Git del Vault*) de `obsidian-vault/00-Home/Guia-Uso-Obsidian.md` reflejando dichas exclusiones locales.
  - Registrada esta Entrada #8 en `agent-logs/registro-acciones.md` dentro de la rama `chore/gitignore-obsidian-plugins`, sin incluir cambios locales de formato generados automáticamente por la app de Obsidian sobre otros ficheros.
- **Verificaciones ejecutadas:**
  - `git status --short` confirmando que `obsidian-vault/.obsidian/community-plugins.json` y `obsidian-vault/.obsidian/plugins/` dejan de aparecer como archivos sin rastrear (`??`).
  - `.venv\Scripts\ruff.exe check .` → exit `0` (`All checks passed!`)
  - `.venv\Scripts\ruff.exe format --check .` → exit `0` (`79 files already formatted`)
  - `.venv\Scripts\python.exe scripts/ci_audit.py` → exit `0` (`6/6` `[PASS]`)
  - `.venv\Scripts\python.exe -m unittest discover -s tests -v` → exit `0`, `Ran 38 tests`, `OK`
- **Archivos creados/modificados:**
  - Modificados (`3`): `.gitignore`, `obsidian-vault/00-Home/Guia-Uso-Obsidian.md`, `agent-logs/registro-acciones.md`.
- **Estado del proyecto:** `20/22` `done` (`64,0 h`), `2` `ready` (`T-18` y `T-19`, `2,0 h`).
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno.
  - **Siguiente paso:** esperar los checks de CI del PR de `chore/gitignore-obsidian-plugins` y fusionar en `main`.


---

## 10. Entrada #9 — 2026-12-05 (Resolución de deuda técnica, ampliación de auditoría de secretos y regresión QA)

- **Fecha/Hora:** `2026-12-05 22:35` (corte oficial del proyecto: `2026-12-05`; entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Swarm de ejecución y QA (`coordinator`, `dashboard-dev`, `security-config-dev`, `qa-verifier`, `docs-integrator`, `monitor`)
- **Objetivo:** Integrar desde `origin/main` (`e320b6c`) la deuda técnica menor pendiente del daily `2026-12-04` (media ponderada de `review_score_medio`, tooltip BRL en mapa, documentación `QUERIES_DIR` y ampliación de `scripts/ci_audit.py`), verificar la regresión E2E sobre los 4 CSV reales en `output/` y sincronizar `obsidian-vault/` y `agent-logs/registro-acciones.md`.
- **Acciones realizadas:**
  - **Dashboard (`dashboard-dev`, cherry-pick `dbaef16` → `9b5827a`):** añadidos `_weighted_mean` y `_group_weighted_mean` en `dashboard/app.py` para ponderar `review_score_medio` por `num_reviews` en `compute_order_kpis` y `Resumen por Estado (UF)` y por `num_pedidos` en `Top 15 categorías` y `Resumen por Categoría`; preformateados `facturacion_brl` (`format_brl`), `pedidos_fmt` (`format_int`) y `pct_retraso_fmt` en `render_geography_tab` (`px.scatter_geo`) con `custom_data` y `hovertemplate` conservando `hovertext`; añadidos 3 tests en `tests/test_pipeline.py` (`21` tests en verde).
  - **Seguridad y Configuración (`security-config-dev`, cherry-pick `6a8f204` → `abf44ae`):** extraída `scan_tracked_secrets` en `scripts/ci_audit.py` ampliando `SECRET_PATTERNS` con `"GitHub Fine-Grained PAT"` (`github_pat_`), añadiendo `.json` a `TEXT_SCAN_EXTENSIONS` y detectando asignaciones reales `DB_PASSWORD=` fuera de `.env.example` (ignorando comentarios, vacíos, plantillas y `KNOWN_DB_PASSWORD_PLACEHOLDERS`); documentado `QUERIES_DIR=queries` en `.env.example`/`README.md` y la reseña ponderada en `README.md`; añadida la clase `TestSecretsAudit` (`4` tests) en `tests/test_ci_audit.py` (`9` tests en verde).
  - **Integración, QA y Segundo Cerebro (`docs-integrator`, `qa-verifier`):** creada la rama `feat/mejoras-dashboard-auditoria-y-seguimiento` desde `origin/main @ e320b6c` (preservando PRs `#64`–`#66` y bloques `AUTO-ACTIVITY`), verificado estado de `daily-automation.yml` (últimos 5 runs `success`) y PRs (`#61`–`#66` `MERGED`, `0` abiertos), ejecutada regresión sobre los 4 CSV reales y `AppTest`, y actualizados `KPIs-y-Formulas.md`, `CI-CD-y-Calidad.md`, `MOC-Proyecto-Olist.md`, `Roadmap-Entrega-2026-12-08.md`, `MOC-Dailies-y-Checkpoints.md`, `2026-12-04.md`, `2026-12-05.md` y esta Entrada #9.
- **Verificaciones ejecutadas:**
  - `.venv\Scripts\ruff.exe check .` → exit `0` (`All checks passed!`)
  - `.venv\Scripts\ruff.exe format --check .` → exit `0` (`79 files already formatted`)
  - `.venv\Scripts\python.exe scripts/ci_audit.py` → exit `0` (`6/6` `[PASS]`)
  - `.venv\Scripts\python.exe -m unittest discover -s tests -v` → exit `0`, `Ran 45 tests in 3.894s`, `OK`
  - Contraste sobre `output/*.csv` reales (`99.441` pedidos, `0` nulos/duplicados PK): `total_pagado` = `16.008.872,12 R$`; facturables (`98.207` pedidos) = `15.739.137,01 R$`; `AOV` = `R$ 160,26`; `% retraso` = `6.77 %` (`6.534 / 96.470`); reseña media ponderada por `num_reviews` (`SUM = 99.224` sobre `98.673` pedidos) = `4.086420` (`4.09 / 5,0`, frente a `4.086793` simple); `96.096` clientes (`2.888` recurrentes, `3.01 %`, `R$ 166,59` gasto medio); `32.951` productos y `3.095` vendedores (`13.591.643,70 R$` producto, `2.251.909,54 R$` flete, `112.650` unidades).
  - `AppTest` sobre `dashboard/app.py`: mapa `scattergeo` (`27` UFs, `hovertext` y `customdata` BRL verificados), 4 vistas Tabla Resumen + descarga (`Resumen por Estado (UF)` SP `4.173950`, `Resumen por Categoría` `bed_bath_table` `3.914477`), filtros `(2018, SP, delivered, bed_bath_table)` (`R$ 3.328.290,18`, `23.335` pedidos, `4.25 / 5,0`), estado vacío `(2016, AC, approved)` (`0` excepciones, `3` `st.info`) y `btn_rerun_etl` con mock (`sidebar.success = ['ETL actualizado en 1.23 s.']`).
  - **Estado de MySQL local (`127.0.0.1:3306`):** detenido (`Test-NetConnection` → `False`; prompt de permisos para `mysqld.exe` expirado), por lo que no se ejecutó `python main.py` en vivo en esta sesión.
- **Archivos creados/modificados:**
  - Código y config (integrados desde `#5` y `#6`): `dashboard/app.py`, `tests/test_pipeline.py`, `scripts/ci_audit.py`, `tests/test_ci_audit.py`, `.env.example`, `README.md`.
  - Segundo Cerebro y logs: `obsidian-vault/01-Arquitectura-y-Conocimiento/{KPIs-y-Formulas,CI-CD-y-Calidad}.md`, `obsidian-vault/00-Home/{MOC-Proyecto-Olist,Roadmap-Entrega-2026-12-08}.md`, `obsidian-vault/04-Dailies/{MOC-Dailies-y-Checkpoints,2026-12-04,2026-12-05}.md`, `agent-logs/registro-acciones.md`.
- **Estado del proyecto:** `20/22` `done` (`64,0 h`), `2` `ready` (`T-18` y `T-19`, `2,0 h`, planificadas para `2026-12-08`).
- **Próximos pasos / Bloqueos:**
  - **Bloqueo local para ejecución en vivo:** arrancar `mysqld.exe` (`%LOCALAPPDATA%\olist-mysql\mysql-8.0.46-winx64`) antes de ejecutar `python main.py` en local y firmar `T-18`.
  - **Siguiente paso:** abrir Pull Request desde `feat/mejoras-dashboard-auditoria-y-seguimiento` hacia `main`, validar los 3 checks de CI (`mysql8-e2e-grain-check` incluido) y fusionar; posteriormente completar `T-18` y `T-19` antes del `2026-12-08 23:59`.

---

## 11. Entrada #10 — 2026-12-05 (Rediseño visual Dark Mode ejecutivo y mejora Plotly del Dashboard)

- **Fecha/Hora:** `2026-12-05 23:45` (corte oficial del proyecto: `2026-12-05`; entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Agente ejecutor (`Antigravity`)
- **Objetivo:** Refactorizar la interfaz Streamlit y las visualizaciones Plotly de `dashboard/app.py` a un diseño ejecutivo Dark Mode de producción, manteniendo intactas las fórmulas de negocio, la media ponderada, los filtros por grano y la lógica del ETL.
- **Acciones realizadas:**
  - Creación de `.streamlit/config.toml` con paleta Dark Mode (`#0B0F19` / `#111827` / `#3B82F6` / `#F1F5F9` / `#1F2937`), tipografía `Inter`, sección `[theme.sidebar]` y estilo oscuro para `st.dataframe`.
  - Refactorización visual de `dashboard/app.py`:
    - Inyección de CSS personalizado (`inject_executive_styles` con `st.html`) para tarjetas KPI (`border=True`, `height="stretch"`, `tabular-nums`), pestañas `st.tabs` con estado activo definido y barra lateral diferenciada; agrupación de subtítulos técnicos en `render_methodology_expander`.
    - Plantilla común Plotly `apply_executive_plotly_layout` (`plotly_dark`, fondos transparentes `rgba(0,0,0,0)`, cuadrícula `#1F2937`, `theme=None`, `PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}`) y helpers `format_brl_compact`, `format_pct`, `format_city_title`, `format_category_label`.
    - Mejoras por pestaña: dona con total y `%` de recurrencia en el centro e histograma con líneas `Media` y `Mediana` en Clientes; mapa `scatter_geo` en Dark Mode (`landcolor="#1E293B"`, `lakecolor="#0B0F19"`, `subunitcolor="#334155"`), etiquetas directas y ciudades en Title Case en Geografía; curvas `spline` y leyenda superior izquierda en Tiempo y Logística; categorías en Title Case sin `_` (`ticktext`), tooltip completo y línea de promedio de retraso en Vendedores; `_build_summary_column_config` con `st.column_config` (`R$ %,.2f`, `%,d`, `ProgressColumn`) en las 4 vistas de Tabla Resumen.
  - Ampliación de `tests/test_pipeline.py` con 3 pruebas (`test_visual_formatting_helpers`, `test_executive_dark_mode_charts_and_annotations`, `test_summary_table_all_views_render_with_column_config`).
  - Actualización de `obsidian-vault/01-Arquitectura-y-Conocimiento/Dashboard-Streamlit.md`, `obsidian-vault/04-Dailies/2026-12-05.md` y esta Entrada #10.
- **Verificaciones ejecutadas:**
  - `.venv\Scripts\ruff.exe check .` → exit `0` (`All checks passed!`)
  - `.venv\Scripts\ruff.exe format --check .` → exit `0` (`79 files already formatted`)
  - `.venv\Scripts\python.exe scripts/ci_audit.py` → exit `0` (`6/6` `[PASS]`)
  - `.venv\Scripts\python.exe -m unittest discover -s tests -v` → exit `0`, `Ran 48 tests`, `OK` (`24` en `test_pipeline`, `9` en `test_ci_audit`, `13` en `test_kanban_automation`, `2` en `test_sync_vault_kanban`)
  - Runtime Agent API de Streamlit `1.67.0` (`--server.enableAgentApi=true` en `127.0.0.1:8765` sobre `output/*.csv` reales): `LOAD_1`, `INTERACT_2` (`Top Vendedores`) e `INTERACT_3` (`filter_states=["SP"]` + `Resumen por Categoría`) todos en `status: ready` con `0` warnings y `0` excepciones en consola.
- **Archivos creados/modificados:**
  - Creado (`1`): `.streamlit/config.toml`.
  - Modificados (`5`): `dashboard/app.py`, `tests/test_pipeline.py`, `obsidian-vault/01-Arquitectura-y-Conocimiento/Dashboard-Streamlit.md`, `obsidian-vault/04-Dailies/2026-12-05.md`, `agent-logs/registro-acciones.md`.
- **Estado del proyecto:** rama `feat/rediseno-visual-dashboard-dark-mode` creada desde `main` (`285714c`), código y tests en verde (`48/48` tests).
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno técnico en el dashboard (lee los 4 CSV reales en `output/`; MySQL local sigue detenido para re-ejecución en vivo de `python main.py`).
  - **Siguiente paso:** revisar visualmente en el navegador (`streamlit run dashboard/app.py`), hacer `git push` y abrir Pull Request hacia `main` si el usuario lo confirma.

---

## 12. Entrada #11 — 2026-12-06 (Ajuste responsive con `st.grid` y autoajuste al viewport sin scroll vertical)

- **Fecha/Hora:** `2026-12-06 01:08` (corte oficial del proyecto: `2026-12-06`; entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Agente ejecutor (`Antigravity`)
- **Objetivo:** Hacer el dashboard completamente responsive en distintos tamaños de pantalla y ajustar la distribución y alturas para que cada pestaña quepa en el viewport sin scroll vertical, manteniendo intactas la lógica de negocio, la calidad visual Dark Mode y los tests.
- **Acciones realizadas:**
  - Compactación de `.streamlit/config.toml`: `paddingTop = "0.5rem"`, `paddingBottom = "0.5rem"` (y `"0.5rem"`/`"0.75rem"` en `[theme.sidebar]`), escala de encabezados `headingFontSizes` y `metricValueFontSize = "1.45rem"`.
  - Refactorización responsive de `dashboard/app.py`:
    - Reemplazo de filas fijas por cuadrículas nativas `st.grid(...)` con `min_column_width` (`5` KPIs principales `165 px`, `3` sub-KPIs clientes `170 px`, `2` gráficos clientes `360 px`, `3` gráficos geografía `305 px`, `2` gráficos tiempo/logística `400 px` y `3`/`2` gráficos vendedores/categorías `305 px`/`340 px`).
    - Reubicación de `render_methodology_expander()` en la barra lateral (`render_sidebar_controls`) y ajuste de CSS responsive (`max-width: 268px` en sidebar desktop, media queries `1280px`/`768px`, `flex-wrap: wrap` en `st.tabs`, cabecera y tarjetas KPI compactas).
    - Activación de `autosize=True` y `automargin=True` en `apply_executive_plotly_layout`, alturas calibradas (`355`–`410 px`) y `height=360` con scroll interno en `st.dataframe`.
  - Ampliación de `test_executive_dark_mode_charts_and_annotations` en `tests/test_pipeline.py` validando `autosize=True` y `height <= 420`.
  - Actualización de `obsidian-vault/01-Arquitectura-y-Conocimiento/Dashboard-Streamlit.md`, `obsidian-vault/04-Dailies/2026-12-06.md` y esta Entrada #11.
- **Verificaciones ejecutadas:**
  - `.venv\Scripts\ruff.exe check .` → exit `0` (`All checks passed!`)
  - `.venv\Scripts\ruff.exe format --check .` → exit `0` (`79 files already formatted`)
  - `.venv\Scripts\python.exe scripts/ci_audit.py` → exit `0` (`6/6` `[PASS]`)
  - `.venv\Scripts\python.exe -m unittest discover -s tests -v` → exit `0`, `Ran 48 tests`, `OK` (`24` en `test_pipeline`, `9` en `test_ci_audit`, `13` en `test_kanban_automation`, `2` en `test_sync_vault_kanban`)
  - Runtime Agent API de Streamlit `1.67.0` (`--server.enableAgentApi=true` en `127.0.0.1:8765` sobre `output/*.csv` reales): `LOAD_1`, `INTERACT_2` (`Top Vendedores`) e `INTERACT_3` (`filter_states=["SP"]` + `Resumen por Categoría`) en `status: ready`, `0` warnings y `0` excepciones.
- **Archivos creados/modificados:**
  - Modificados (`6`): `.streamlit/config.toml`, `dashboard/app.py`, `tests/test_pipeline.py`, `obsidian-vault/01-Arquitectura-y-Conocimiento/Dashboard-Streamlit.md`, `obsidian-vault/04-Dailies/2026-12-06.md`, `agent-logs/registro-acciones.md`.
- **Estado del proyecto:** rama `feat/rediseno-visual-dashboard-dark-mode` (PR `#69`), código y tests en verde (`48/48` tests).
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno técnico en el dashboard.
  - **Siguiente paso:** subir los cambios a `origin/feat/rediseno-visual-dashboard-dark-mode` (actualizando PR `#69`) y verificar en vivo en `http://localhost:8502`.

---

## 13. Entrada #12 — 2026-12-06 (Limpieza de ramas fusionadas y migración de cambios responsive a rama limpia)

- **Fecha/Hora:** `2026-12-06 01:41` (corte oficial del proyecto: `2026-12-06`; entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Agente ejecutor (`Antigravity`)
- **Objetivo:** Realizar limpieza de ramas ya fusionadas, sincronizar `main` local con `origin/main` (`a0dc388`, PRs `#69` y `#70`), migrar el commit responsive sin fusionar (`8c902ad`) desde `feat/rediseno-visual-dashboard-dark-mode` a una rama limpia creada desde `main`, abrir su Pull Request y eliminar la rama antigua en local y `origin`.
- **Acciones realizadas:**
  - Auditoría de ramas locales y remotas en GitHub: confirmadas `0` ramas adicionales ya fusionadas pendientes de borrar (`delete_branch_on_merge: true` eliminó automáticamente las de PRs anteriores) y detectado `8c902ad` sin fusionar sobre `feat/rediseno-visual-dashboard-dark-mode` tras fusionarse el PR `#69` solo con `7e543d0`.
  - Sincronización `git fetch --prune origin` y avance rápido (`--ff-only`) de `main` local hasta `a0dc388` (incorporando PRs `#69` y `#70`).
  - Creación de la rama `feat/dashboard-responsive-st-grid` desde `main` (`a0dc388`) y migración mediante `git cherry-pick 8c902ad` (`13ae314`), resolviendo automáticamente `obsidian-vault/04-Dailies/2026-12-06.md` preservando `- hoy` y el bloque `<!-- AUTO-ACTIVITY:START -->...<!-- AUTO-ACTIVITY:END -->`.
  - Actualización de `obsidian-vault/04-Dailies/2026-12-06.md` y registro de esta Entrada #12 en `agent-logs/registro-acciones.md`, dejando lista la publicación de la rama, la apertura del PR hacia `main` y la eliminación de `feat/rediseno-visual-dashboard-dark-mode` en local y `origin`.
- **Verificaciones ejecutadas:**
  - `.venv\Scripts\ruff.exe check .` → exit `0` (`All checks passed!`)
  - `.venv\Scripts\ruff.exe format --check .` → exit `0` (`79 files already formatted`)
  - `.venv\Scripts\python.exe scripts/ci_audit.py` → exit `0` (`6/6` `[PASS]`: `55` notas YAML unificadas, `0` wikilinks rotos, `0` secretos)
  - `.venv\Scripts\python.exe -m unittest discover -s tests -v` → exit `0`, `Ran 48 tests`, `OK`
- **Archivos creados/modificados:**
  - Modificados (`2` en este commit de cierre): `obsidian-vault/04-Dailies/2026-12-06.md`, `agent-logs/registro-acciones.md` (adicionales al cherry-pick `13ae314` desde `8c902ad`).
- **Estado del proyecto:** `main` sincronizada en `a0dc388`, rama limpia `feat/dashboard-responsive-st-grid` lista para PR hacia `main`, `20/22` tareas `done` (`64,0 h`), `2` `ready` (`T-18` y `T-19` para `2026-12-08`).
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno.
  - **Siguiente paso:** revisar/fusionar el nuevo PR de `feat/dashboard-responsive-st-grid` en `main` tras los checks de CI y completar `T-18` y `T-19` antes del `2026-12-08 23:59`.

---

## 14. Entrada #13 — 2026-12-06 (Diseño de presentación HTML ejecutiva del proyecto)

- **Fecha/Hora:** `2026-12-06 02:05` (corte oficial del proyecto: `2026-12-06`; entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Agente ejecutor (`Antigravity`)
- **Objetivo:** Diseñar y entregar una presentación web HTML5/CSS3/JavaScript profesional y autocontenida sobre el proyecto Olist Data Automation en la rama temática `feat/presentacion-html-proyecto`.
- **Acciones realizadas:**
  - Creación de la rama `feat/presentacion-html-proyecto` desde `main` (`ca4525c`).
  - Creación de `docs/presentacion.html` (12 diapositivas interactivas con estética Executive Dark Mode alineada con `.streamlit/config.toml`, tipografía Google Fonts `Plus Jakarta Sans`/`Inter`/`JetBrains Mono`, **Chart.js 4.4.7** y **Lucide Icons** con degradación segura offline).
  - Inclusión de simulador interactivo de la Trampa del Grano (~26% de inflación vs CTEs pre-agregadas), visor de código con pestañas (`queries/entregas_retrasos.sql`, `src/olist_ETL.py`, salida `python main.py`), gráficos con datos reales verificados de `output/*.csv` (tendencia mensual `2017-01`..`2018-08`, Top 8 Estados/Categorías y donut de recurrencia de clientes), vista general en cuadrícula (`G`/`Esc`), notas del ponente (`N`), pantalla completa (`F`) y modo impresión/PDF.
  - Actualización de `obsidian-vault/04-Dailies/2026-12-06.md` y registro de esta Entrada #13 en `agent-logs/registro-acciones.md`.
- **Verificaciones ejecutadas:**
  - Validación de estructura en `docs/presentacion.html`: `12/12` diapositivas, `12/12` bloques `data-notes`, `4` lienzos `<canvas>` de Chart.js (`chartGrainTrap`, `chartMonthly`, `chartAxisBar`, `chartCustomersDonut`) y parser HTML sin errores.
  - `.venv\Scripts\ruff.exe check .` → exit `0` (`All checks passed!`)
  - `.venv\Scripts\ruff.exe format --check .` → exit `0` (`79 files already formatted`)
  - `.venv\Scripts\python.exe scripts/ci_audit.py` → exit `0` (`6/6` `[PASS]`: `55` notas YAML unificadas, `0` wikilinks rotos, `0` secretos)
  - `.venv\Scripts\python.exe -m unittest discover -s tests -v` → exit `0`, `Ran 48 tests`, `OK`
- **Archivos creados/modificados:**
  - Creado (`1`): `docs/presentacion.html`.
  - Modificados (`2`): `obsidian-vault/04-Dailies/2026-12-06.md`, `agent-logs/registro-acciones.md`.
- **Estado del proyecto:** rama `feat/presentacion-html-proyecto` lista para revisión/PR hacia `main`; `20/22` tareas `done` (`64,0 h`), `2` `ready` (`T-18` y `T-19` para `2026-12-08`).
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno.
  - **Siguiente paso:** revisar `docs/presentacion.html` en el navegador y, si el usuario lo confirma, hacer commit, `git push` y abrir Pull Request hacia `main`.

---

## 15. Entrada #14 — 2026-12-06 (Mejora integral de `README.md` en rama temática)

- **Fecha/Hora:** `2026-12-06 14:40` (corte oficial del proyecto: `2026-12-06`; entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Agente ejecutor (`Antigravity`)
- **Objetivo:** Mejorar íntegramente el `README.md` principal del proyecto en una rama temática creada según las convenciones de GitHub Flow (`docs/mejora-readme-proyecto`), reflejando la arquitectura vigente, las métricas 1:1 verificadas, el dashboard Dark Mode responsive, `docs/presentacion.html`, los workflows CI/CD y el Segundo Cerebro en Obsidian.
- **Acciones realizadas:**
  - Creación de la rama temática `docs/mejora-readme-proyecto` desde `main` (`d46e85d`).
  - Reescritura mejorada de `README.md` incluyendo: badges de estado y stack, tabla de contenidos, diagrama Mermaid del pipeline, códigos de salida de `main.py` (`0`–`4`), control del grano y matriz de reconciliación 1:1 verificada (`MySQL = output/*.csv = Dashboard`), detalle de filtros por grano, pestañas Dark Mode con `st.grid`, subsección para `docs/presentacion.html`, árbol actualizado del repositorio, guía de instalación/ejecución, QA Gate local, resumen de los 4 workflows CI/CD y enlaces al Segundo Cerebro (`obsidian-vault/`).
  - Actualización de `obsidian-vault/04-Dailies/2026-12-06.md` (sin alterar frontmatter ni `AUTO-ACTIVITY`) y registro de esta Entrada #14 en `agent-logs/registro-acciones.md`.
- **Verificaciones ejecutadas:**
  - `.venv\Scripts\ruff.exe check .` → exit `0` (`All checks passed!`)
  - `.venv\Scripts\ruff.exe format --check .` → exit `0` (`79 files already formatted`)
  - `.venv\Scripts\python.exe scripts/ci_audit.py` → exit `0` (`6/6` `[PASS]`: `55` notas YAML unificadas, `0` wikilinks rotos, `0` secretos)
  - `.venv\Scripts\python.exe -m unittest discover -s tests -v` → exit `0`, `Ran 48 tests`, `OK`
- **Archivos creados/modificados:**
  - Modificados (`3`): `README.md`, `obsidian-vault/04-Dailies/2026-12-06.md`, `agent-logs/registro-acciones.md`.
- **Estado del proyecto:** rama `docs/mejora-readme-proyecto` con commit local limpio sobre `main @ d46e85d`; batería QA completa en verde (`48/48` tests, `6/6` auditoría CI, Ruff OK).
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno.
  - **Siguiente paso:** si el usuario lo confirma, ejecutar `git push -u origin docs/mejora-readme-proyecto` y abrir Pull Request hacia `main`.

---

## 16. Entrada #15 — 2026-12-06 (Auditoría integral del proyecto y corrección de anomalías)

- **Fecha/Hora:** `2026-12-06` (entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Claude Code (Opus 5.5)
- **Objetivo:** Revisar la totalidad del proyecto y corregir los fallos y anomalías encontrados en la rama `fix/auditoria-encoding-vault-kpis`.
- **Hallazgos de la auditoría:**
  - Test `test_missing_token_or_project_url_exits_zero_with_summary` fallaba en Windows con salida redirigida (`UnicodeEncodeError` cp1252 por `→`).
  - `T-18`/`T-19` marcadas `done` por la sincronización del PR `#68` (issues `#40` y `#23` cerradas el `2026-12-05`) con todos sus criterios sin marcar; el MOC mostraba `22/22`.
  - KPIs del dashboard con punto decimal (`6.77 %`, `4.09 / 5,0`) frente a la coma del resto.
  - `requirements.txt` declaraba `streamlit>=1.51.0` aunque el dashboard usa `st.grid`.
  - Menores: `DB_PASSWORD` recortado con `.strip()`, `cd.yml` con `contents: write` global y ejecución en cada sync del vault.
- **Acciones realizadas:**
  - Reabiertas las issues `#40` y `#23` (el Project las devuelve a `Ready`) y restaurado `estado: ready` en `T-18.md`, `T-19.md` y `MOC-Tareas-y-Kanban.md`.
  - Nueva regla en `scripts/ci_audit.py`: una tarea `done` no puede tener checkboxes `- [ ]` pendientes (+1 test).
  - `_configure_utf8_output()` en `kanban_automation.py` y `ci_audit.py`.
  - `format_score` y `format_pct` en los KPIs y `separators=",."` en Plotly; tests actualizados.
  - `streamlit>=1.67.0`, contraseña sin recortar en `src/config.py`, permisos mínimos y `paths-ignore` en `cd.yml`.
- **Verificaciones ejecutadas:**
  - `.venv\Scripts\ruff.exe check .` → `All checks passed!`
  - `.venv\Scripts\ruff.exe format --check .` → `79 files already formatted`
  - `.venv\Scripts\python.exe scripts/ci_audit.py` → `6/6` `[PASS]`
  - `.venv\Scripts\python.exe -m unittest discover -s tests` (salida redirigida, sin `PYTHONIOENCODING`) → `Ran 49 tests`, `OK`
  - AppTest de `dashboard/app.py` sobre `output/*.csv` reales → `0` excepciones, KPIs `6,77 %` y `4,09 / 5,0`.
- **Pendiente no corregido:** `docs/presentacion.html` carga Chart.js y Lucide desde CDN sin `integrity` (SRI); la numeración de cabeceras de este registro va desplazada en una unidad (no se reescriben entradas previas).
- **Estado del proyecto:** `20/22` tareas `done` (`64,0 h`), `2` `ready` (`T-18` y `T-19` para `2026-12-08`).
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno.
  - **Siguiente paso:** revisar y fusionar el PR de `fix/auditoria-encoding-vault-kpis`; ejecutar `T-18` y `T-19` el `2026-12-08`.

---

## 17. Entrada #16 — 2026-12-06 (Regresión Kanban tras el PR #77 y vinculación de tareas solo por rama y título)

- **Fecha/Hora:** `2026-12-06` (entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Claude Code (Opus 5.5)
- **Objetivo:** Diagnosticar el fallo de CI del PR `#78` (sincronización del vault) y corregir su causa en la rama `fix/kanban-solo-rama-y-titulo`.
- **Diagnóstico:**
  - Los checks `Lint & Audit` y `Unit Tests` del PR `#78` fallaban por la regla de `ci_audit.py` añadida en `#77`: `T-18` estaba en `done` con `4` criterios sin marcar (y `T-19` en `in-review`).
  - Causa: `extract_pr_references` en `.github/scripts/kanban_automation.py` buscaba `T-XX` también en la descripción del PR. La descripción de `#77` citaba `T-18`/`T-19` como contexto y, al fusionarse, la automatización cerró las issues `#40` y `#23` y las movió a `Done`.
- **Acciones realizadas:**
  - Issues `#40` y `#23` reabiertas de nuevo (columna `Ready` en el Project) y PR `#78` cerrado sin fusionar.
  - `extract_pr_references` vincula tareas solo por rama y título; los cierres `Closes #N` del cuerpo se mantienen. Nuevo test `test_pr_task_ids_ignore_body_mentions`.
  - El título, la rama y la descripción del PR de esta corrección no mencionan identificadores de tarea.
- **Verificaciones ejecutadas:**
  - `.venv\Scripts\ruff.exe check .` → `All checks passed!`
  - `.venv\Scripts\ruff.exe format --check .` → `79 files already formatted`
  - `.venv\Scripts\python.exe scripts/ci_audit.py` → `6/6` `[PASS]`
  - `.venv\Scripts\python.exe -m unittest discover -s tests` → `Ran 50 tests`, `OK`
- **Estado del proyecto:** `20/22` tareas `done` (`64,0 h`), `2` `ready` (`T-18` y `T-19` para `2026-12-08`).
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno.
  - **Siguiente paso:** fusionar el PR de `fix/kanban-solo-rama-y-titulo`; comprobar que la siguiente sincronización del vault mantiene `ready` en ambas tareas.

---

## 18. Entrada #17 — 2026-12-06 (Revisión de errores, uso de Obsidian y corrección de detalles menores)

- **Fecha/Hora:** `2026-12-06` (entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Claude Code (Opus 5.5)
- **Objetivo:** Revisar el proyecto en busca de errores, verificar que `obsidian-vault/` funciona como Segundo Cerebro y corregir los detalles encontrados en la rama `fix/higiene-log-y-engine-dashboard`.
- **Hallazgos:**
  - Sin errores bloqueantes: Ruff, `ci_audit.py`, `50` tests y los 4 workflows de `main` en verde; vault coherente (`22` fichas sincronizadas con el MOC y con las issues `#40`/`#23` abiertas).
  - Cabecera duplicada `## 15. Entrada #14` en este registro.
  - El botón «Re-ejecutar ETL» del dashboard creaba un `Engine` por clic sin cerrarlo.
  - Ramas locales ya fusionadas y referencias remotas caducadas.
  - El daily `2026-12-06` no recoge la fusión de los PRs `#79`/`#80` (condición de carrera: la sincronización se ejecutó antes de registrarse la actividad en la issue `#53`).
- **Acciones realizadas:**
  - Renumeradas las dos últimas cabeceras (`#15` y `#16`) sin cambiar su contenido.
  - `engine.dispose()` en un bloque `finally` de `dashboard/app.py`; `test_rerun_etl_button_shows_success_message_after_rerun` comprueba la llamada.
  - Borradas las ramas locales `docs/mejora-readme-proyecto`, `fix/auditoria-encoding-vault-kpis` y `fix/kanban-solo-rama-y-titulo`; `git fetch --prune`.
  - Daily `2026-12-06` actualizado sin tocar `AUTO-ACTIVITY` (se completará en la próxima sincronización).
- **Verificaciones ejecutadas:**
  - `.venv\Scripts\ruff.exe check .` → `All checks passed!`; `ruff format --check .` → `79 files already formatted`
  - `.venv\Scripts\python.exe scripts/ci_audit.py` → `6/6` `[PASS]`
  - `.venv\Scripts\python.exe -m unittest discover -s tests` → `Ran 50 tests`, `OK`
- **Estado del proyecto:** `20/22` tareas `done` (`64,0 h`), `2` `ready` para `2026-12-08`.
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno.
  - **Siguiente paso:** fusionar el PR de `fix/higiene-log-y-engine-dashboard` y comprobar que la sincronización posterior añade los PRs `#79`/`#80` al daily.

---

## 19. Entrada #18 — 2026-12-06 (Revisión de calidad y corrección de la presentación HTML)

- **Fecha/Hora:** `2026-12-06` (entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Claude Code (Opus 5.5)
- **Objetivo:** Verificar que `docs/presentacion.html` tiene calidad profesional para explicar el proyecto y corregir los fallos en la rama `docs/presentacion-correcciones-calidad`.
- **Hallazgos:**
  - Sin conexión, los 4 gráficos (Chart.js por CDN) quedaban vacíos y los iconos Lucide se veían como cajas vacías.
  - La pestaña «Salida: python main.py» mostraba una salida que el programa no produce (`[OK]`, `[SUCCESS]`).
  - Cifras desactualizadas o mezcladas: `+1,45M` registros (real `1.550.922`), `48` tests (real `50`), `7.423` pedidos en noviembre de 2017 con un `+63 %` calculado sobre `7.544`, `71` categorías (el filtro muestra `74`), «Relanzar ETL» y `utf8mb4_unicode_ci` (el cargador solo fija `utf8mb4`).
  - Comillas invertidas visibles en 12 textos, SQL cortado en `1366×768` y afirmaciones exageradas.
- **Acciones realizadas:**
  - Gráficos SVG nativos con tooltip propio (sin dependencias), redibujados con `ResizeObserver`; clase `no-icons` cuando Lucide no carga.
  - Salida real de `main.py` (formato de `_print_summary` con los datos de la ejecución del `2026-12-03`), extracto SQL compacto y cifras/etiquetas corregidas; `README.md` actualizado (`50` pruebas, gráficos SVG).
  - Daily `2026-12-06` actualizado sin tocar `AUTO-ACTIVITY`.
- **Verificaciones ejecutadas:**
  - Navegador integrado sin red a `1366×768`: `4` gráficos SVG renderizados, simulador de grano y selector de ejes operativos, SQL sin scroll, `0` errores de consola.
  - Ruff, `scripts/ci_audit.py` y `unittest` (ver PR).
- **Pendiente:** la cifra del JOIN directo (`R$ 20.171.178,87`, ~26 %) no se pudo comprobar (MySQL detenido y sin consulta reproducible en el repositorio); confirmarla en la validación final del `2026-12-08`.
- **Estado del proyecto:** `20/22` tareas `done` (`64,0 h`), `2` `ready` para `2026-12-08`.
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno.
  - **Siguiente paso:** fusionar el PR de `docs/presentacion-correcciones-calidad` y ensayar la presentación sin conexión.

---

## 20. Entrada #19 — 2026-12-06 (Medición real de la trampa del grano contra MySQL local)

- **Fecha/Hora:** `2026-12-06` (entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Claude Code (Opus 5.5)
- **Objetivo:** Comprobar contra la base real la cifra del JOIN directo de la presentación y corregir la codificación de la diapositiva 3 (rama `docs/presentacion-correcciones-calidad`).
- **Contexto operativo:** MySQL `8.0.46` es una instalación portable en `%LOCALAPPDATA%\olist-mysql` (sin servicio de Windows ni entrada en `PATH`); el usuario lo arrancó con `mysqld.exe --defaults-file=...\my.ini --console` y verificó `99.441` pedidos.
- **Hallazgos:**
  - `R$ 20.171.178,87` no corresponde a ningún cruce reproducible. Medido con importes `DECIMAL(14, 2)`: `orders × order_items × order_payments` = `R$ 20.308.134,71` (`+26,86 %`); con `LEFT JOIN order_reviews` = `R$ 20.416.842,54` (`+27,53 %`).
  - `my.ini` y el esquema `olist` usan `utf8mb4_unicode_ci`: el cambio anterior de la diapositiva 3 a `utf8mb4` era incorrecto.
- **Acciones realizadas:**
  - Nuevo `scripts/medir_trampa_grano.py` (solo lectura) para reproducir la medición.
  - Presentación: gráfico, simulador, notas del ponente y pie con la fuente usan `R$ 20,31M` / `+26,9 %`; restaurado `utf8mb4_unicode_ci`.
  - Nota [[Grano-y-Trampa-del-Grano]] y daily `2026-12-06` actualizados.
- **Verificaciones ejecutadas:**
  - `.venv\Scripts\python.exe scripts/medir_trampa_grano.py` contra MySQL local → cifras anteriores.
  - Navegador integrado (`1366×768`): diapositiva 4 con `R$ 20,31M` y `+26,9 %`.
  - Ruff, `scripts/ci_audit.py` y `unittest` (ver PR `#83`).
- **Estado del proyecto:** `20/22` tareas `done` (`64,0 h`), `2` `ready` para `2026-12-08`.
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno.
  - **Siguiente paso:** fusionar el PR `#83`; apagar MySQL con `mysqladmin shutdown` al terminar la sesión.

---

## 21. Entrada #20 — 2026-12-06 (Validación final cruzada 1:1 MySQL = CSV = Dashboard)

- **Fecha/Hora:** `2026-12-06` (entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Claude Code (Opus 5.5)
- **Objetivo:** Ejecutar por adelantado la validación final cruzada (`T-18`) aprovechando MySQL local arrancado, en la rama `chore/T-18-validacion-cruzada-final` (creada sobre la rama del PR `#83`).
- **Acciones realizadas:**
  - `python main.py` contra MySQL `8.0.46` local → exit `0` en `42,55 s`; `output/*.csv` regenerados con los mismos tamaños que el `2026-12-03`.
  - Nuevo `scripts/validacion_cruzada.py`: SQL de control independiente de `queries/*.sql`, agregación pandas de los CSV y lectura de los `st.metric` del dashboard sin filtros con `AppTest`.
  - Resultado: `23/23` comprobaciones correctas. Primera ejecución con `22/23`: la reseña media difería `2e-5` por el `ROUND(AVG(review_score), 2)` por pedido de `entregas_retrasos.sql`; tolerancia fijada en `0,005` (media unidad del valor mostrado) y documentada.
  - `T-18.md` con criterios marcados, acta y estado `in-review`; acta firmada en el daily `2026-12-08`; `MOC-Tareas-y-Kanban` y daily `2026-12-06` actualizados.
- **Observación menor:** `mysql.connector` emite líneas `INFO` de su plugin de autenticación en la salida de `main.py` (ruido cosmético, no corregido).
- **Verificaciones ejecutadas:**
  - `.venv\Scripts\python.exe scripts/validacion_cruzada.py` → exit `0`, `23/23`.
  - Ruff, `scripts/ci_audit.py` y `unittest` (ver PR).
- **Estado del proyecto:** `20/22` `done`, `T-18` `in-review` (pendiente de merge), `T-19` `ready`.
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno.
  - **Siguiente paso:** fusionar el PR `#83` y después el de esta validación; ejecutar `T-19` (demo y entrega) el `2026-12-08`.

---

## 22. Entrada #21 — 2026-12-06 (Pulido visual del dashboard tras la prueba de demo)

- **Fecha/Hora:** `2026-12-06` (entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Claude Code (Opus 5.5)
- **Objetivo:** Corregir los detalles visuales detectados al probar la demo en `1366×768` (rama `fix/dashboard-pulido-demo`).
- **Acciones realizadas:**
  - KPIs: tamaño del valor relativo al ancho de la tarjeta (`cqi`) y padding duplicado eliminado; etiquetas en dos líneas en lugar de `…`.
  - Plotly: título anclado arriba y margen para la leyenda; títulos acortados (tests actualizados); barras de color horizontales bajo el eje en los dos gráficos de barras y en la dispersión de vendedores.
  - Tabla Resumen: separadores españoles mediante `pandas.Styler` (`localize_summary_table()`), conservando valores numéricos para ordenar; `ProgressColumn` → `NumberColumn` porque ignora el `Styler`.
  - Mensaje del botón ETL con coma decimal (`ETL actualizado en 1,50 s.`, test actualizado).
  - Tiempo y Logística: ocultos los meses con menos del `5 %` del volumen mediano, con nota que los lista.
  - [[Dashboard-Streamlit]] y daily `2026-12-06` actualizados.
- **Verificaciones ejecutadas:**
  - Navegador integrado a `1366×768` y `1920×1080`: sin valores truncados ni solapes; servidor sin errores tras la corrección.
  - Ruff `check` y `format --check`, `scripts/ci_audit.py`, `unittest` (`50` OK) y `scripts/validacion_cruzada.py` (`23/23`).
- **Estado del proyecto:** `21/22` tareas `done`; `T-19` `ready`.
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno.
  - **Siguiente paso:** fusionar el PR; ensayar la demo y entregar (`T-19`) antes del `2026-12-08 23:59`.

---

## 23. Entrada #22 — 2026-12-06 (README: encendido y apagado de MySQL)

- **Fecha/Hora:** `2026-12-06` (entrega límite: `2026-12-08 23:59`)
- **Agente/Swarm:** Claude Code (Opus 5.5)
- **Objetivo:** Documentar en el `README.md` cómo encender, comprobar y apagar el MySQL local portable (petición del usuario).
- **Acciones realizadas:**
  - Nuevo paso `### 3. Arrancar y apagar MySQL` en la sección 6 del `README.md`: `mysqld.exe --defaults-file=...my.ini --console`, comprobación con `mysql.exe -e` (y aviso de que `-e` sale al terminar), apagado con `mysqladmin.exe shutdown` y nota sobre el error «no se reconoce» (no está en el `PATH`). Pasos siguientes renumerados (`4` y `5`).
  - `CREATE DATABASE` del README con `COLLATE utf8mb4_unicode_ci`, igual que `my.ini`.
  - Añadido en la rama del PR `#87` para no generar conflictos en este registro ni en el daily.
- **Verificaciones ejecutadas:** rutas de `mysqld.exe`, `mysql.exe` y `mysqladmin.exe` comprobadas en `%LOCALAPPDATA%\olist-mysql`; `scripts/ci_audit.py` superado.
- **Próximos pasos / Bloqueos:**
  - **Bloqueos:** ninguno.
  - **Siguiente paso:** fusionar el PR `#87`; ensayar la demo y entregar (`T-19`).
