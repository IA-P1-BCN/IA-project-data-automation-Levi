<#
.SYNOPSIS
Aprovisiona etiquetas, los 22 issues del backlog (T-01..T-22) y el tablero Kanban
en GitHub Projects v2 para el proyecto Olist Data Automation.

.EXAMPLE
.\scripts\setup_github_kanban.ps1
.\scripts\setup_github_kanban.ps1 -LabelsAndIssuesOnly
#>
[CmdletBinding()]
param(
    [string]$Repo = "IA-P1-BCN/IA-project-data-automation-Levi",
    [string]$Owner = "IA-P1-BCN",
    [string]$ProjectTitle = "Olist Data Automation — Kanban",
    [switch]$LabelsAndIssuesOnly
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
    Write-Error "GitHub CLI ('gh') no está instalado o no está en el PATH."
    exit 1
}

Write-Host "Verificando sesión de GitHub CLI..." -ForegroundColor Cyan
$authOutput = (& gh auth status 2>&1) | Out-String
if ($LASTEXITCODE -ne 0) {
    Write-Error "No hay sesión activa en gh. Ejecuta 'gh auth login' primero.`n$authOutput"
    exit 1
}

# 1. Etiquetas Kanban y Dailys (.github/labels.yml)
$labels = @(
    @{ Name = "kanban";            Color = "1D76DB"; Desc = "Tarjeta gestionada en el tablero Kanban de GitHub Projects" },
    @{ Name = "priority:P0";       Color = "B60205"; Desc = "Prioridad P0 — Imprescindible para entrega y evaluación" },
    @{ Name = "priority:P1";       Color = "D93F0B"; Desc = "Prioridad P1 — Calidad, UX, trazabilidad y cierre" },
    @{ Name = "priority:P2";       Color = "0E8A16"; Desc = "Prioridad P2 — Extra opcional (solo tras completar P0 y P1)" },
    @{ Name = "phase:1-setup";     Color = "5319E7"; Desc = "Fase 1 — Diseño de grano/KPIs y setup inicial" },
    @{ Name = "phase:2-sql-etl";   Color = "0052CC"; Desc = "Fase 2 — Consultas SQL y motor ETL con validación automática" },
    @{ Name = "phase:3-dashboard"; Color = "006B75"; Desc = "Fase 3 — Dashboard interactivo Streamlit + Plotly" },
    @{ Name = "phase:4-qa-docs";   Color = "FBCA04"; Desc = "Fase 4 — Auditoría E2E, QA y documentación" },
    @{ Name = "phase:5-extras";    Color = "C5DEF5"; Desc = "Fase 5 — Extras opcionales del briefing" },
    @{ Name = "role:dev-1";        Color = "BFD4F2"; Desc = "Responsable: Dev 1 (Infra / MySQL / Orquestación)" },
    @{ Name = "role:dev-2";        Color = "D4C5F9"; Desc = "Responsable: Dev 2 (SQL / Grano / Auditoría)" },
    @{ Name = "role:dev-3";        Color = "FEF2C0"; Desc = "Responsable: Dev 3 (ETL / Validación / QA)" },
    @{ Name = "role:dev-4";        Color = "C2E0C6"; Desc = "Responsable: Dev 4 (Dashboard Streamlit / Plotly)" },
    @{ Name = "ready";             Color = "0E8A16"; Desc = "Tarea lista para tomar (dependencias resueltas)" },
    @{ Name = "daily";             Color = "5319E7"; Desc = "Seguimiento diario (Daily Stand-up)" },
    @{ Name = "daily:today";       Color = "1D76DB"; Desc = "Daily activa del día en curso" },
    @{ Name = "daily:blocked";     Color = "B60205"; Desc = "Daily con bloqueos pendientes de revisión" },
    @{ Name = "daily:done";        Color = "0E8A16"; Desc = "Daily cerrada y completada" }
)

Write-Host "Creando/actualizando etiquetas Kanban y Dailys en $Repo..." -ForegroundColor Cyan
foreach ($lbl in $labels) {
    & gh label create $lbl.Name --repo $Repo --color $lbl.Color --description $lbl.Desc --force | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "No se pudo crear/actualizar la etiqueta '$($lbl.Name)'."
    }
}

# 2. Backlog de 22 tareas (docs/plan-trabajo.md)
$tasks = @(
    @{ Id = "T-01"; Title = "[T-01] Definición de grano (4 datasets), KPIs con fórmulas y contrato CSV"; Fase = "Fase 1"; PhaseLabel = "phase:1-setup"; Priority = "P0"; Role = "Dev 2"; RoleLabel = "role:dev-2"; Hours = 3.0; Start = "2026-12-01"; End = "2026-12-01"; Dia = "Día 1 (01/12)"; Deps = "Ninguna" },
    @{ Id = "T-02"; Title = "[T-02] Setup repo, .gitignore, .env.example, requirements.txt y estructura"; Fase = "Fase 1"; PhaseLabel = "phase:1-setup"; Priority = "P0"; Role = "Dev 1"; RoleLabel = "role:dev-1"; Hours = 2.0; Start = "2026-12-01"; End = "2026-12-01"; Dia = "Día 1 (01/12)"; Deps = "Ninguna" },
    @{ Id = "T-03"; Title = "[T-03] Instalación MySQL, BD olist y carga reproducible de los 9 CSV de Kaggle"; Fase = "Fase 1"; PhaseLabel = "phase:1-setup"; Priority = "P0"; Role = "Dev 1"; RoleLabel = "role:dev-1"; Hours = 4.0; Start = "2026-12-01"; End = "2026-12-02"; Dia = "Día 2 (02/12)"; Deps = "T-02" },
    @{ Id = "T-04"; Title = "[T-04] Módulo src/config.py (.env con python-dotenv y motor SQLAlchemy/MySQL)"; Fase = "Fase 1"; PhaseLabel = "phase:1-setup"; Priority = "P0"; Role = "Dev 1"; RoleLabel = "role:dev-1"; Hours = 2.0; Start = "2026-12-02"; End = "2026-12-02"; Dia = "Día 2 (02/12)"; Deps = "T-02, T-03" },
    @{ Id = "T-05"; Title = "[T-05] Especificación de reglas QA y mocks CSV para desbloquear Dashboard"; Fase = "Fase 1"; PhaseLabel = "phase:1-setup"; Priority = "P1"; Role = "Dev 3"; RoleLabel = "role:dev-3"; Hours = 2.0; Start = "2026-12-02"; End = "2026-12-02"; Dia = "Día 2 (02/12)"; Deps = "T-01, T-02" },
    @{ Id = "T-06"; Title = "[T-06] Consultas entregas_retrasos.sql y clientes_actividad.sql (CTEs sin trampa del grano)"; Fase = "Fase 2"; PhaseLabel = "phase:2-sql-etl"; Priority = "P0"; Role = "Dev 2"; RoleLabel = "role:dev-2"; Hours = 4.0; Start = "2026-12-02"; End = "2026-12-03"; Dia = "Día 3 (03/12)"; Deps = "T-01, T-03" },
    @{ Id = "T-07"; Title = "[T-07] Consultas catalogo_productos.sql y vendedores.sql (sin cruzar pagos + traducción)"; Fase = "Fase 2"; PhaseLabel = "phase:2-sql-etl"; Priority = "P0"; Role = "Dev 2"; RoleLabel = "role:dev-2"; Hours = 4.0; Start = "2026-12-03"; End = "2026-12-04"; Dia = "Día 4 (04/12)"; Deps = "T-01, T-03" },
    @{ Id = "T-08"; Title = "[T-08] Motor ETL en src/olist_ETL.py (extracción, tipado y exportación atómica CSV)"; Fase = "Fase 2"; PhaseLabel = "phase:2-sql-etl"; Priority = "P0"; Role = "Dev 3"; RoleLabel = "role:dev-3"; Hours = 5.0; Start = "2026-12-04"; End = "2026-12-05"; Dia = "Día 5 (05/12)"; Deps = "T-04, T-06, T-07" },
    @{ Id = "T-09"; Title = "[T-09] Validación automática de grano y cuadre financiero en src/olist_ETL.py"; Fase = "Fase 2"; PhaseLabel = "phase:2-sql-etl"; Priority = "P0"; Role = "Dev 3"; RoleLabel = "role:dev-3"; Hours = 4.0; Start = "2026-12-05"; End = "2026-12-05"; Dia = "Día 5 (05/12)"; Deps = "T-08" },
    @{ Id = "T-10"; Title = "[T-10] Auditoría SQL independiente del grano y cifras baseline contra MySQL"; Fase = "Fase 2"; PhaseLabel = "phase:2-sql-etl"; Priority = "P0"; Role = "Dev 2"; RoleLabel = "role:dev-2"; Hours = 3.0; Start = "2026-12-05"; End = "2026-12-06"; Dia = "Día 6 (06/12)"; Deps = "T-06, T-07, T-09" },
    @{ Id = "T-11"; Title = "[T-11] Script orquestador main.py con logging claro y códigos de salida"; Fase = "Fase 2"; PhaseLabel = "phase:2-sql-etl"; Priority = "P0"; Role = "Dev 1"; RoleLabel = "role:dev-1"; Hours = 3.0; Start = "2026-12-05"; End = "2026-12-06"; Dia = "Día 6 (06/12)"; Deps = "T-08, T-09" },
    @{ Id = "T-12"; Title = "[T-12] Base de dashboard/app.py: carga @st.cache_data y barra lateral con filtros"; Fase = "Fase 3"; PhaseLabel = "phase:3-dashboard"; Priority = "P0"; Role = "Dev 4"; RoleLabel = "role:dev-4"; Hours = 3.0; Start = "2026-12-02"; End = "2026-12-03"; Dia = "Día 3 (03/12)"; Deps = "T-01, T-05" },
    @{ Id = "T-13"; Title = "[T-13] Panel superior de KPIs con st.metric (>= 4 KPIs vinculados a filtros)"; Fase = "Fase 3"; PhaseLabel = "phase:3-dashboard"; Priority = "P0"; Role = "Dev 4"; RoleLabel = "role:dev-4"; Hours = 3.0; Start = "2026-12-03"; End = "2026-12-04"; Dia = "Día 4 (04/12)"; Deps = "T-12" },
    @{ Id = "T-14"; Title = "[T-14] Gráficos Plotly de los 4 ejes analíticos integrados con CSV reales"; Fase = "Fase 3"; PhaseLabel = "phase:3-dashboard"; Priority = "P0"; Role = "Dev 4"; RoleLabel = "role:dev-4"; Hours = 6.0; Start = "2026-12-05"; End = "2026-12-06"; Dia = "Día 6 (06/12)"; Deps = "T-11, T-13" },
    @{ Id = "T-15"; Title = "[T-15] Refinamiento UX/UI del dashboard y guía dashboard/README.md"; Fase = "Fase 3"; PhaseLabel = "phase:3-dashboard"; Priority = "P1"; Role = "Dev 4"; RoleLabel = "role:dev-4"; Hours = 3.0; Start = "2026-12-06"; End = "2026-12-07"; Dia = "Día 7 (07/12)"; Deps = "T-14" },
    @{ Id = "T-16"; Title = "[T-16] Pruebas end-to-end, casos borde, auditoría de seguridad y QA final"; Fase = "Fase 4"; PhaseLabel = "phase:4-qa-docs"; Priority = "P0"; Role = "Dev 3"; RoleLabel = "role:dev-3"; Hours = 4.0; Start = "2026-12-06"; End = "2026-12-07"; Dia = "Día 7 (07/12)"; Deps = "T-11, T-14" },
    @{ Id = "T-17"; Title = "[T-17] Documentación integral en README.md (grano, KPIs, setup y ejecución)"; Fase = "Fase 4"; PhaseLabel = "phase:4-qa-docs"; Priority = "P0"; Role = "Dev 1"; RoleLabel = "role:dev-1"; Hours = 3.0; Start = "2026-12-07"; End = "2026-12-07"; Dia = "Día 7 (07/12)"; Deps = "T-10, T-15, T-16" },
    @{ Id = "T-18"; Title = "[T-18] Validación final cruzada de cifras (MySQL vs CSV vs Dashboard)"; Fase = "Fase 4"; PhaseLabel = "phase:4-qa-docs"; Priority = "P1"; Role = "Dev 2"; RoleLabel = "role:dev-2"; Hours = 1.0; Start = "2026-12-08"; End = "2026-12-08"; Dia = "Día 8 (08/12)"; Deps = "T-16, T-17" },
    @{ Id = "T-19"; Title = "[T-19] Cierre de PRs en main, checklist final de docs/briefing.md y ensayo de demo"; Fase = "Fase 4"; PhaseLabel = "phase:4-qa-docs"; Priority = "P1"; Role = "Dev 1"; RoleLabel = "role:dev-1"; Hours = 1.0; Start = "2026-12-08"; End = "2026-12-08"; Dia = "Día 8 (08/12)"; Deps = "T-17, T-18" },
    @{ Id = "T-20"; Title = "[T-20] Extra P2: Tabla resumen ordenable y descargable en CSV"; Fase = "Fase 5"; PhaseLabel = "phase:5-extras"; Priority = "P2"; Role = "Dev 4"; RoleLabel = "role:dev-4"; Hours = 1.5; Start = "2026-12-07"; End = "2026-12-08"; Dia = "Día 8 (08/12)"; Deps = "T-16" },
    @{ Id = "T-21"; Title = "[T-21] Extra P2: Mapa de Brasil con facturación por estado (UF)"; Fase = "Fase 5"; PhaseLabel = "phase:5-extras"; Priority = "P2"; Role = "Dev 4"; RoleLabel = "role:dev-4"; Hours = 2.5; Start = "2026-12-07"; End = "2026-12-08"; Dia = "Día 8 (08/12)"; Deps = "T-16" },
    @{ Id = "T-22"; Title = "[T-22] Extra P2: Botón en dashboard para relanzar ETL y limpiar @st.cache_data"; Fase = "Fase 5"; PhaseLabel = "phase:5-extras"; Priority = "P2"; Role = "Dev 3"; RoleLabel = "role:dev-3"; Hours = 2.0; Start = "2026-12-07"; End = "2026-12-08"; Dia = "Día 8 (08/12)"; Deps = "T-16" }
)

Write-Host "Consultando issues existentes en $Repo (comprobación por título y prefijo [T-XX])..." -ForegroundColor Cyan
$existingJson = & gh issue list --repo $Repo --state all --limit 250 --json number,title,url,state,stateReason
$existingByTitle = @{}
$existingByTaskId = @{}

if ($LASTEXITCODE -eq 0 -and $existingJson) {
    $parsedIssues = $existingJson | ConvertFrom-Json
    # Ordenar para priorizar issues abiertos o cerrados como completed sobre not_planned
    $sortedIssues = $parsedIssues | Sort-Object `
        @{ Expression = { if ($_.state -eq "OPEN") { 0 } elseif ($_.stateReason -eq "COMPLETED") { 1 } else { 2 } } }, `
        @{ Expression = { $_.number } }

    foreach ($item in $sortedIssues) {
        if (-not $existingByTitle.ContainsKey($item.title)) {
            $existingByTitle[$item.title] = $item.url
        }
        if ($item.title -match "^\[(T-(?:0[1-9]|1[0-9]|2[0-2]))\]") {
            $tid = $Matches[1].ToUpper()
            if (-not $existingByTaskId.ContainsKey($tid)) {
                $existingByTaskId[$tid] = $item.url
            }
        }
    }
}

$issueUrls = @{}
foreach ($t in $tasks) {
    if ($existingByTaskId.ContainsKey($t.Id)) {
        Write-Host "  [SKIP] Ya existe [$($t.Id)]: $($existingByTaskId[$t.Id])" -ForegroundColor DarkGray
        $issueUrls[$t.Id] = $existingByTaskId[$t.Id]
        continue
    }
    if ($existingByTitle.ContainsKey($t.Title)) {
        Write-Host "  [SKIP] Ya existe: $($t.Title)" -ForegroundColor DarkGray
        $issueUrls[$t.Id] = $existingByTitle[$t.Title]
        continue
    }

    $body = @"
### Metadatos Kanban (`docs/plan-trabajo.md`)
- **ID:** $($t.Id)
- **Fase:** $($t.Fase)
- **Prioridad:** $($t.Priority)
- **Responsable:** $($t.Role)
- **Esfuerzo estimado:** $($t.Hours) h
- **Fechas previstas:** $($t.Start) → $($t.End)
- **Entrega límite del proyecto:** Martes 2026-12-08 23:59
- **Dependencias:** $($t.Deps)

### Checklist de cierre
- [ ] Rama corta desde ``main`` (sin commits directos a ``main``)
- [ ] Grano respetado y validado sin trampa del grano (~26% inflación)
- [ ] Sin credenciales ``.env`` ni artefactos ``output/`` en Git
- [ ] Suite QA (``python -m unittest discover -s tests -v``) en verde
"@

    $createdUrl = & gh issue create `
        --repo $Repo `
        --title $t.Title `
        --body $body `
        --label "kanban" `
        --label "priority:$($t.Priority)" `
        --label $t.PhaseLabel `
        --label $t.RoleLabel

    if ($LASTEXITCODE -ne 0) {
        Write-Error "Error creando issue $($t.Id)."
        exit 1
    }
    $issueUrls[$t.Id] = ($createdUrl | Select-Object -Last 1).Trim()
    Write-Host "  [OK] Creado $($t.Id): $($issueUrls[$t.Id])" -ForegroundColor Green
}

if ($LabelsAndIssuesOnly) {
    Write-Host "`nModo -LabelsAndIssuesOnly finalizado correctamente." -ForegroundColor Green
    exit 0
}

# 3. Verificar permiso 'project' antes de gestionar GitHub Project v2
if ($authOutput -notmatch "project") {
    Write-Host "`n[INFO] Tu token actual de GitHub CLI no incluye el scope 'project'." -ForegroundColor Yellow
    Write-Host "Las etiquetas y los 22 issues ya están listos. Para crear/actualizar el tablero Kanban en GitHub Projects ejecuta:" -ForegroundColor Yellow
    Write-Host "  gh auth refresh -s project" -ForegroundColor White
    Write-Host "  .\scripts\setup_github_kanban.ps1" -ForegroundColor White
    exit 0
}

Write-Host "`nBuscando GitHub Project v2 '$ProjectTitle' en '$Owner'..." -ForegroundColor Cyan
$projectListRaw = & gh project list --owner $Owner --limit 50 --format json
$existingProject = $null
if ($LASTEXITCODE -eq 0 -and $projectListRaw) {
    $projectsObj = $projectListRaw | ConvertFrom-Json
    $existingProject = $projectsObj.projects | Where-Object { $_.title -eq $ProjectTitle } | Select-Object -First 1
}

if ($existingProject) {
    $projectNumber = $existingProject.number
    $projectId = $existingProject.id
    $projectUrl = $existingProject.url
    Write-Host "Project existente reutilizado: $projectUrl (#$projectNumber)" -ForegroundColor Green
} else {
    $projectRaw = & gh project create --owner $Owner --title $ProjectTitle --format json
    if ($LASTEXITCODE -ne 0) {
        Write-Error "No se pudo crear el Project en '$Owner'."
        exit 1
    }
    $projectInfo = $projectRaw | ConvertFrom-Json
    $projectNumber = $projectInfo.number
    $projectId = $projectInfo.id
    $projectUrl = $projectInfo.url
    Write-Host "Project creado: $projectUrl (#$projectNumber)" -ForegroundColor Green
}

& gh project link $projectNumber --owner $Owner --repo $Repo | Out-Null

# 4. Crear campos personalizados faltantes (incluye Tipo y Día 1..Día 8)
$diaOptions = "Día 1 (01/12),Día 2 (02/12),Día 3 (03/12),Día 4 (04/12),Día 5 (05/12),Día 6 (06/12),Día 7 (07/12),Día 8 (08/12)"
$customFields = @(
    @{ Name = "Prioridad";    Type = "SINGLE_SELECT"; Options = "P0,P1,P2" },
    @{ Name = "Fase";         Type = "SINGLE_SELECT"; Options = "Fase 1,Fase 2,Fase 3,Fase 4,Fase 5" },
    @{ Name = "Rol";          Type = "SINGLE_SELECT"; Options = "Dev 1,Dev 2,Dev 3,Dev 4" },
    @{ Name = "Tipo";         Type = "SINGLE_SELECT"; Options = "Tarea,Daily" },
    @{ Name = "Día";          Type = "SINGLE_SELECT"; Options = $diaOptions },
    @{ Name = "Esfuerzo (h)"; Type = "NUMBER";        Options = $null },
    @{ Name = "Fecha inicio"; Type = "DATE";          Options = $null },
    @{ Name = "Fecha fin";    Type = "DATE";          Options = $null }
)

$existingFieldsRaw = (& gh project field-list $projectNumber --owner $Owner --format json | ConvertFrom-Json).fields
$existingFieldNames = @{}
foreach ($ef in $existingFieldsRaw) {
    $existingFieldNames[$ef.name] = $ef
}

foreach ($cf in $customFields) {
    if ($existingFieldNames.ContainsKey($cf.Name)) {
        continue
    }
    if ($cf.Options) {
        & gh project field-create $projectNumber --owner $Owner --name $cf.Name --data-type $cf.Type --single-select-options $cf.Options | Out-Null
    } else {
        & gh project field-create $projectNumber --owner $Owner --name $cf.Name --data-type $cf.Type | Out-Null
    }
}

$fieldsMeta = (& gh project field-list $projectNumber --owner $Owner --format json | ConvertFrom-Json).fields
$fieldMap = @{}
foreach ($f in $fieldsMeta) {
    $fieldMap[$f.name] = $f
}

# 5. Añadir las 22 tarjetas al Project (idempotente) y poblar campos personalizados
Write-Host "Sincronizando las 22 tarjetas en el Project y poblando campos..." -ForegroundColor Cyan
foreach ($t in $tasks) {
    $itemJson = & gh project item-add $projectNumber --owner $Owner --url $issueUrls[$t.Id] --format json
    if ($LASTEXITCODE -ne 0) {
        continue
    }
    $itemId = ($itemJson | ConvertFrom-Json).id

    foreach ($single in @(
        @{ Field = "Prioridad"; Value = $t.Priority },
        @{ Field = "Fase";      Value = $t.Fase },
        @{ Field = "Rol";       Value = $t.Role },
        @{ Field = "Tipo";      Value = "Tarea" },
        @{ Field = "Día";       Value = $t.Dia }
    )) {
        $fObj = $fieldMap[$single.Field]
        if (-not $fObj) {
            continue
        }
        $opt = $fObj.options | Where-Object { $_.name -eq $single.Value } | Select-Object -First 1
        if ($opt) {
            & gh project item-edit --project-id $projectId --id $itemId --field-id $fObj.id --single-select-option-id $opt.id | Out-Null
        }
    }

    if ($fieldMap["Esfuerzo (h)"]) {
        & gh project item-edit --project-id $projectId --id $itemId --field-id $fieldMap["Esfuerzo (h)"].id --number $t.Hours | Out-Null
    }
    if ($fieldMap["Fecha inicio"]) {
        & gh project item-edit --project-id $projectId --id $itemId --field-id $fieldMap["Fecha inicio"].id --date $t.Start | Out-Null
    }
    if ($fieldMap["Fecha fin"]) {
        & gh project item-edit --project-id $projectId --id $itemId --field-id $fieldMap["Fecha fin"].id --date $t.End | Out-Null
    }
}

Write-Host "`nTablero Kanban aprovisionado en: $projectUrl" -ForegroundColor Green
Write-Host "Sigue .github/KANBAN_VIEWS.md para configurar vistas, PROJECT_URL y ADD_TO_PROJECT_PAT." -ForegroundColor Cyan
