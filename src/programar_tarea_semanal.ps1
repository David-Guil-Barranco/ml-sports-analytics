# Registra la tarea "Quiniela - actualizar semanal": todos los lunes a las 10:00, con el usuario actual,
# sin contrasena (solo con sesion iniciada), sin ventana (pythonw), solo con red, y se ejecuta al volver
# si se perdio la hora. Solo ejecuta src\actualizar_todo.py (no predecir_jornada: no registra nada en el
# registro prospectivo ni toca la congelacion).
# Uso:  powershell -ExecutionPolicy Bypass -File src\programar_tarea_semanal.ps1
param([string]$Hora = "10:00", [string]$Nombre = "Quiniela - actualizar semanal")
$ErrorActionPreference = "Stop"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$pythonw = Join-Path $raiz ".venv\Scripts\pythonw.exe"
$script = Join-Path $raiz "src\actualizar_todo.py"
if (-not (Test-Path $pythonw)) { throw "No existe $pythonw" }
$accion = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$script`"" -WorkingDirectory $raiz
$disparador = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At $Hora
$ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -MultipleInstances IgnoreNew
$usuario = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $usuario -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $Nombre -Action $accion -Trigger $disparador -Settings $ajustes -Principal $principal `
    -Description "Actualiza resultados 26-27, BD y simulador; resumen en outputs\ultima_actualizacion.txt" -Force | Out-Null
Write-Host "Tarea '$Nombre' registrada: lunes $Hora, usuario $usuario. Log: $raiz\outputs\logs"
