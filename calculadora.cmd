@echo off
rem Probabilidades con los resultados escritos en las hojas Calculadora de EXCELS\simulacion_temporada.xlsx (por WSL).
wsl -d Ubuntu -- bash -lc "cd '/mnt/c/Users/David/Desktop/proyecto_verano_laliga' && OMP_NUM_THREADS=4 PYTHONPATH=src ~/venv_quiniela/bin/python -W ignore -m simulador.calculadora"
if errorlevel 1 (pause & exit /b 1)
start "" "%~dp0EXCELS\calculadora_probabilidades.xlsx"
