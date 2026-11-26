#!/bin/bash
# Lanza predecir_jornada.py con el entorno de WSL (~/venv_quiniela). Ver LEEME_COMANDOS.txt.
cd /mnt/c/Users/David/Desktop/proyecto_verano_laliga || exit 1
exec ~/venv_quiniela/bin/python src/quiniela/predecir_jornada.py "$@"
