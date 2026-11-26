#!/bin/bash
# Lanza actualizar_todo.py con el entorno de WSL (~/venv_quiniela). Ver LEEME_COMANDOS.txt.
cd /mnt/c/Users/David/Desktop/proyecto_verano_laliga || exit 1
exec ~/venv_quiniela/bin/python src/actualizar_todo.py "$@"
