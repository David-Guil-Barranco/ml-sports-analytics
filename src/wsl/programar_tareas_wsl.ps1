# Registra las tareas de RESPALDO en WSL (5 min despues de las de Windows, por si estas fallan por el
# bloqueo de Smart App Control, error 0x800711C7). Ejecutar actualizar_todo / seguimiento dos veces es inocuo.
#   "Quiniela - actualizar semanal (WSL)":   lunes 10:05       -> src/wsl/actualizar_todo.sh
#   "Quiniela - seguimiento Excel (WSL)":    martes y viernes 18:05 -> src/wsl/seguimiento_excel.sh
# Uso: powershell -NoProfile -ExecutionPolicy Bypass -File src\wsl\programar_tareas_wsl.ps1
# Quitar: Unregister-ScheduledTask -TaskName "Quiniela - actualizar semanal (WSL)" -Confirm:$false  (y la otra)
$ErrorActionPreference = "Stop"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$wslRaiz = "/mnt/c/" + ($raiz.Substring(3) -replace "\\", "/")
$usuario = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $usuario -LogonType Interactive -RunLevel Limited

function Registrar($nombre, $sh, $dias, $hora, $minutos, $descripcion) {
    $accion = New-ScheduledTaskAction -Execute "wsl.exe" `
        -Argument "-d Ubuntu -- bash $wslRaiz/src/wsl/$sh" -WorkingDirectory $raiz
    $disparador = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $dias -At $hora
    $ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes $minutos) -MultipleInstances IgnoreNew
    Register-ScheduledTask -TaskName $nombre -Action $accion -Trigger $disparador -Settings $ajustes `
        -Principal $principal -Description $descripcion -Force | Out-Null
    Write-Host "Tarea '$nombre' registrada ($dias $hora)."
}

Registrar "Quiniela - actualizar semanal (WSL)" "actualizar_todo.sh" @("Monday") "10:05" 30 `
    "Respaldo en WSL de 'Quiniela - actualizar semanal' (5 min despues)"
Registrar "Quiniela - seguimiento Excel (WSL)" "seguimiento_excel.sh" @("Tuesday", "Friday") "18:05" 10 `
    "Respaldo en WSL de 'Quiniela - seguimiento Excel' (5 min despues)"
