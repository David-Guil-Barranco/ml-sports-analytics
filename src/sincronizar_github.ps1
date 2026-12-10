# Sincroniza tu PC con lo que GitHub Actions ha generado ("Actualizar diario"):
#  1. Trae los datos nuevos del repositorio (git fetch + merge solo "avance rapido").
#  2. Descarga las salidas de la ultima ejecucion y las copia a outputs\.
#  3. Actualiza el Excel de seguimiento de la Quiniela (WSL), como mucho una vez al dia.
# Uso:  powershell -NoProfile -ExecutionPolicy Bypass -File src\sincronizar_github.ps1 [-SinExcel] [-Forzar]
param([switch]$SinExcel, [switch]$Forzar)

$ErrorActionPreference = "Continue"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$out = Join-Path $raiz "outputs"
$excels = Join-Path $raiz "EXCELS"
if (-not (Test-Path $excels)) { New-Item -ItemType Directory -Path $excels | Out-Null }
$logs = Join-Path $out "logs"
New-Item -ItemType Directory -Force $logs | Out-Null
$hoy = Get-Date -Format "yyyy-MM-dd"
$logf = Join-Path $logs "sincronizar_$hoy.log"
$resumen = New-Object System.Collections.Generic.List[string]

function Log([string]$m) {
    $l = "{0} {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $m
    Add-Content -Path $logf -Value $l -Encoding UTF8
    Write-Host $l
}
function Resumen([string]$m) { $resumen.Add($m); Log $m }

$gh = "C:\Program Files\GitHub CLI\gh.exe"
if (-not (Test-Path $gh)) { $c = Get-Command gh -ErrorAction SilentlyContinue; if ($c) { $gh = $c.Source } }
$estado = "CORRECTA"
Log "== Sincronizacion (raiz $raiz) =="

# ---- 1. git ---------------------------------------------------------------
Set-Location $raiz
# Datos que escribe GitHub: si en local se tocaron (p. ej. con actualizar_todo), se descartan; GitHub manda.
$pertenecen = @("data/laliga/SP1_26-27_*.csv", "data/laliga/SP2_26-27_*.csv", "data/prospectivo_2026_27",
                "data/quiniela/cuotas", "data/quiniela/publico/porcentajes_publico.csv",
                "data/champions/predicciones_2026_27", "data/champions/jornadas_2026_27", "data/simulador/predicciones_2026_27",
                "data/simulador/jornadas_2026_27")
foreach ($p in $pertenecen) { & git restore --source=HEAD --worktree -- $p 2>$null | Out-Null }
& git fetch origin main 2>&1 | ForEach-Object { Log "git fetch: $_" }
$antes = (& git rev-parse --short HEAD).Trim()
$m = & git merge --ff-only origin/main 2>&1
$m | ForEach-Object { Log "git merge: $_" }
if ($LASTEXITCODE -ne 0) {
    $estado = "CON AVISOS"
    Resumen "Git: NO se pudieron traer los datos nuevos (cambios locales o rama distinta de main). Revisa 'git status'."
} else {
    $despues = (& git rev-parse --short HEAD).Trim()
    if ($antes -eq $despues) { Resumen "Git: ya estabas al dia ($despues)." }
    else {
        $n = (& git rev-list --count "$antes..$despues").Trim()
        Resumen "Git: traidos $n commit(s) nuevos ($antes -> $despues)."
    }
}

# ---- 2. salidas de GitHub -------------------------------------------------
$marca = Join-Path $out ".ultima_descarga_github.txt"
try {
    $json = & $gh run list --workflow "Actualizar diario" --limit 10 --json databaseId,status,conclusion,createdAt 2>&1
    if ($LASTEXITCODE -ne 0) { throw "gh run list: $json" }
    $run = ($json | ConvertFrom-Json) | Where-Object { $_.status -eq "completed" -and $_.conclusion -in @("success", "failure") } | Select-Object -First 1
    if (-not $run) { throw "no hay ninguna ejecucion terminada de 'Actualizar diario'" }
    $id = [string]$run.databaseId
    $previo = ""
    if (Test-Path $marca) { $previo = (Get-Content $marca -Raw).Trim() }
    if ($id -eq $previo -and -not $Forzar) {
        Resumen "Salidas: ya tienes las de la ultima ejecucion de GitHub ($id)."
    } else {
        $tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("quiniela_gh_" + $id)
        if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
        $d = & $gh run download $id -n "salidas-$id" -D $tmp 2>&1
        if ($LASTEXITCODE -ne 0) { throw "gh run download: $d" }
        $raizArt = Get-ChildItem $tmp -Recurse -File | Where-Object { $_.Name -in @("jornada_actual.json", "ultima_actualizacion.txt", "simulacion_temporada.json") } |
            Select-Object -First 1 | ForEach-Object { $_.DirectoryName }
        if (-not $raizArt) { throw "el artifact de la ejecucion $id no trae los archivos esperados" }
        $lista = @("jornada_actual.json", "jornada_actual.csv", "ultima_actualizacion.txt", "ultima_actualizacion.json",
                   "simulacion_temporada.json", "simulacion_temporada.xlsx", "simulacion_champions.json", "simulacion_champions.xlsx")
        $copiados = @(); $alternos = @()
        foreach ($f in $lista) {
            $o = Join-Path $raizArt $f
            $carpeta = $out
            if ($f -like "*.xlsx") {
                # Los Excel van a la carpeta EXCELS; en el artifact pueden venir en outputs/ o en EXCELS/
                $carpeta = $excels
                if (-not (Test-Path $o)) { $o = Get-ChildItem $tmp -Recurse -File -Filter $f | Select-Object -First 1 | ForEach-Object { $_.FullName } }
            }
            if (-not $o -or -not (Test-Path $o)) { continue }
            $dest = Join-Path $carpeta $f
            try { Copy-Item $o $dest -Force -ErrorAction Stop; $copiados += $f }
            catch {
                $alt = Join-Path $carpeta ([System.IO.Path]::GetFileNameWithoutExtension($f) + "_" + $hoy + [System.IO.Path]::GetExtension($f))
                Copy-Item $o $alt -Force; $alternos += (Split-Path $alt -Leaf)
            }
        }
        $lg = Join-Path $raizArt "logs"
        if (Test-Path $lg) { Get-ChildItem $lg -File | ForEach-Object { Copy-Item $_.FullName (Join-Path $logs ("github_" + $_.Name)) -Force } }
        Remove-Item $tmp -Recurse -Force
        Set-Content -Path $marca -Value $id -Encoding ASCII
        Resumen ("Salidas: ejecucion de GitHub {0} ({1}, {2}). Copiados: {3}." -f $id, $run.createdAt, $run.conclusion, ($copiados -join ", "))
        if ($alternos.Count) { $estado = "CON AVISOS"; Resumen ("Salidas: estaban abiertos y se guardaron con la fecha en el nombre: " + ($alternos -join ", ")) }
        if ($run.conclusion -eq "failure") { $estado = "CON AVISOS"; Resumen "Aviso: esa ejecucion de GitHub termino con algun paso en error (mira la pestana Actions)." }
    }
} catch {
    $estado = "CON AVISOS"
    Resumen "Salidas: NO se pudieron descargar de GitHub: $_"
}

# ---- 3. Excel de seguimiento ----------------------------------------------
$marcaX = Join-Path $out ".seguimiento_ultima_fecha.txt"
$hechoHoy = $false
if (Test-Path $marcaX) { $hechoHoy = ((Get-Content $marcaX -Raw).Trim() -eq $hoy) }
if ($SinExcel) { Resumen "Excel de seguimiento: omitido (-SinExcel)." }
elseif ($hechoHoy -and -not $Forzar) { Resumen "Excel de seguimiento: ya actualizado hoy." }
else {
    $rutaSh = "/mnt/c/" + ($raiz.Substring(3) -replace "\\", "/") + "/src/wsl/seguimiento_excel.sh"
    & wsl -d Ubuntu -- bash $rutaSh *> $null
    if ($LASTEXITCODE -eq 0) { Set-Content -Path $marcaX -Value $hoy -Encoding ASCII; Resumen "Excel de seguimiento: actualizado (EXCELS\Quiniela_seguimiento.xlsx)." }
    else { $estado = "CON AVISOS"; Resumen "Excel de seguimiento: FALLO (codigo $LASTEXITCODE); mira outputs\seguimiento_quiniela.log. Se reintenta en la proxima sincronizacion." }
}

# ---- 4. Mi quiniela -------------------------------------------------------
# Se genera aqui (no en GitHub) para conservar los signos marcados durante la jornada.
if (-not $SinExcel -and (Test-Path (Join-Path $out "jornada_actual.json"))) {
    $rutaMq = "/mnt/c/" + ($raiz.Substring(3) -replace "\\", "/") + "/src/wsl/mi_quiniela.sh"
    & wsl -d Ubuntu -- bash $rutaMq *> $null
    if ($LASTEXITCODE -eq 0) { Resumen "Mi quiniela: actualizado (EXCELS\mi_quiniela.xlsx)." }
    else { $estado = "CON AVISOS"; Resumen "Mi quiniela: no se pudo actualizar (esta abierto o no hay jornada)." }
}

$txt = @("Sincronizacion con GitHub del $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'): $estado", "") + $resumen
Set-Content -Path (Join-Path $out "ultima_sincronizacion.txt") -Value $txt -Encoding UTF8
Log "== Fin: $estado =="
if ($estado -eq "CORRECTA") { exit 0 } else { exit 1 }
