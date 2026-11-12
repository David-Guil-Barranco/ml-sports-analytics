# Programa la actualizacion automatica del Excel de La Quiniela
# (martes y viernes a las 18:00) en el Programador de tareas de Windows.
#
# Uso, desde la raiz del repositorio en PowerShell:
#     powershell -ExecutionPolicy Bypass -File src\quiniela\programar_seguimiento.ps1
# Para cambiar la hora:  ... -File src\quiniela\programar_seguimiento.ps1 -Hora 20:30
# Para quitarla:         Unregister-ScheduledTask -TaskName "Quiniela - seguimiento Excel"

param(
    [string]$Hora = "18:00",
    [string]$Nombre = "Quiniela - seguimiento Excel"
)

$ErrorActionPreference = "Stop"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$script = Join-Path $raiz "src\quiniela\seguimiento_excel.py"
$venv = Join-Path $raiz ".venv\Scripts"

if (Test-Path (Join-Path $venv "python.exe")) {
    $python = Join-Path $venv "python.exe"
    $pythonw = Join-Path $venv "pythonw.exe"
} else {
    $python = (Get-Command python).Source
    $pythonw = Join-Path (Split-Path $python) "pythonw.exe"
}

Write-Host "Python: $python"
Write-Host "Instalando/comprobando openpyxl y curl_cffi..."
& $python -m pip install --quiet "openpyxl>=3.1" "curl_cffi>=0.7"

Write-Host "Ejecucion de prueba (descarga datos de SELAE y actualiza el Excel)..."
& $python $script
if ($LASTEXITCODE -ne 0) {
    Write-Warning "La ejecucion de prueba termino con codigo $LASTEXITCODE. Revisa outputs\seguimiento_quiniela.log"
}

$accion = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$script`"" -WorkingDirectory $raiz
$disparador = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Tuesday, Friday -At $Hora
$ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
Register-ScheduledTask -TaskName $Nombre -Action $accion -Trigger $disparador -Settings $ajustes `
    -Description "Rellena resultados, beneficio y % del publico en outputs\Quiniela_seguimiento.xlsx" `
    -Force | Out-Null

Write-Host ""
Write-Host "Tarea '$Nombre' programada: martes y viernes a las $Hora."
Write-Host "Si el ordenador esta apagado a esa hora, se ejecuta en cuanto se encienda."
Write-Host "Log: $raiz\outputs\seguimiento_quiniela.log"
