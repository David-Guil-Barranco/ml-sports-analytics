# Simulación de Primera y Segunda tras cada jornada (2026/27)

Una simulación por división y jornada terminada (`SP1_J14.json`, `SP2_J16.json`; `J00` = inicio de temporada). Las usa el
Excel del simulador (`EXCELS/simulacion_temporada.xlsx`) para la lista desplegable de las hojas Resumen y para la hoja
Cambios. Código: `src/simulador/jornadas.py`.

- Cada archivo es la situación al final del último día de la jornada: solo los resultados con fecha hasta ese día, el
  modelo v2 con el estado de entonces y solo las cuotas capturadas antes (`produccion.construir(..., hasta_fecha=...)`).
  Antes del 14/11/2026 no hay cuotas capturadas: esas jornadas usan solo v2.
- Los aplazados no retrasan el cierre de la jornada: cuentan el día que se juegan.
- **Solo escribe aquí la tarea diaria de GitHub** (`actualizar_todo.py --guardar-jornadas`), nunca sobrescribe y tiene un
  límite de 20 minutos por ejecución (las que falten se guardan al día siguiente). Las jornadas anteriores al 03/12/2026 se
  reconstruyeron con el mismo método al crear la carpeta.
- No son predicciones congeladas para evaluar el modelo (para eso está `data/simulador/predicciones_2026_27`): las
  reconstruidas se calcularon después de jugarse la jornada, aunque solo con datos anteriores al corte.
