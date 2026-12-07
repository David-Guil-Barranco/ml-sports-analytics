#!/bin/bash
# Genera EXCELS/mi_quiniela.xlsx con el entorno de WSL (conserva tus signos si es la misma jornada).
cd /mnt/c/Users/David/Desktop/proyecto_verano_laliga || exit 1
exec ~/venv_quiniela/bin/python src/quiniela/excel_mi_quiniela.py "$@"
