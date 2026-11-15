@echo off
rem Lanzador manual de la actualizacion semanal (doble clic o desde cualquier carpeta).
rem Argumentos opcionales: --sin-red --sims N --solo-simulador --refrescar-calendario
set "RAIZ=%~dp0.."
"%RAIZ%\.venv\Scripts\python.exe" "%~dp0actualizar_todo.py" %*
echo.
echo Codigo de salida: %ERRORLEVEL%
pause
