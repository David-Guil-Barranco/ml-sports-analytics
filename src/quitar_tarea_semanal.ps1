# Borra la tarea programada "Quiniela - actualizar semanal".
# Uso:  powershell -ExecutionPolicy Bypass -File src\quitar_tarea_semanal.ps1
param([string]$Nombre = "Quiniela - actualizar semanal")
if (Get-ScheduledTask -TaskName $Nombre -ErrorAction SilentlyContinue) {
    Unregister-ScheduledTask -TaskName $Nombre -Confirm:$false
    Write-Host "Tarea '$Nombre' eliminada."
} else { Write-Host "La tarea '$Nombre' no existe." }
