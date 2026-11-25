# Programa la sincronizacion con GitHub en el Programador de tareas de Windows:
#  - al iniciar sesion (2 minutos despues, para dar tiempo a la red)
#  - todos los dias a las 13:00 (GitHub termina hacia las 11:15 en invierno / 12:15 en verano)
# Si el PC estaba apagado a esa hora, se ejecuta en cuanto se pueda.
# Uso:    powershell -NoProfile -ExecutionPolicy Bypass -File src\programar_sincronizacion.ps1
# Quitar: Unregister-ScheduledTask -TaskName "Quiniela - sincronizar GitHub" -Confirm:$false
param([string]$Hora = "13:00", [string]$Nombre = "Quiniela - sincronizar GitHub")
$ErrorActionPreference = "Stop"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$script = Join-Path $raiz "src\sincronizar_github.ps1"
$accion = New-ScheduledTaskAction -Execute "powershell.exe" -WorkingDirectory $raiz `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`""
$logon = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$logon.Delay = "PT2M"
$diario = New-ScheduledTaskTrigger -Daily -At $Hora
$ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -RunOnlyIfNetworkAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 20)
Register-ScheduledTask -TaskName $Nombre -Action $accion -Trigger @($logon, $diario) -Settings $ajustes `
    -Description "Trae de GitHub los datos y salidas generados y actualiza el Excel de seguimiento" -Force | Out-Null
Write-Host "Tarea '$Nombre' programada: al iniciar sesion y a las $Hora."
