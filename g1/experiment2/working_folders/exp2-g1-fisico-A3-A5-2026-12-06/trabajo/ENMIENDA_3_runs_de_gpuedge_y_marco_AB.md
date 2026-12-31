# Enmienda 3 · runs de septiembre leídos en gpuedge y marco A→B para todos · 2026-12-06 12:54:59 CET

**Origen:** mensaje del coordinador del 6-dic, tras la primera entrega. Dio permiso para leer en gpuedge, sólo en
lectura (ssh, ls, scp a esta carpeta), los runs de septiembre que faltaban, sin cargar la máquina, sin tocar
perception_server, map_server ni la sesión tmux «perc», y sin pkill. Pidió el mismo corte y el mismo instante. Y sobre el
marco: «no inventes un marco B→A. Deja l y θ en el marco A→B aprobado para todos, con el sentido y el estado del marco».

**Qué se hizo**
- `ls -l` en `gpuedge:~/Documents/G1_UNITREE_ROBOT_META_REASONING/dataset`, filtrado a las fechas 2, 3, 4, 7, 10,
  11, 17, 18, 22 y 26-sep: 101 runs, sólo nombre y tamaño.
- Se copiaron con `scp` 55: los 48 con nombre en la tabla, los 6 candidatos de los eventos sin nombre y
  `20260907_171335` para distinguir. Sus sha256 están en `runs_gpuedge_sep_SHA256SUMS.txt`. Los otros 46 no se abrieron.
- **Identificación de los seis eventos sin nombre de run:** por etiqueta (arm), hora de arranque y sentido, más la
  mediana de illum_b del run, que coincide con la luma que citan las fichas. Ver el aviso de cada evento.
- **Septiembre, mismas reglas.**
  - Lecturas en el punto alineado (v0.3).
  - luz_numero: el illum_b de ese tic, o la mediana del run si no hay tic.
  - Detector y cruce: los del run cuando la sesión no los citaba. Donde los citaba, coinciden: ningún desacuerdo.
  - y recalculada con las mismas reglas: ninguna y_primaria cambia, y y_sensibilidad queda determinada en todos.
  - Los mapeos por número (R2: 18-sep ×4 y 22-sep ×1) pasan al número de cada pierna en su instante. Ninguno cambia.
- **Marco.** l y θ en el marco A→B aprobado para los 103 eventos. En los cruces B→A el robot mira hacia A, así que θ sale
  cerca de ±180° (y salta de signo) y d es negativo. La alternativa de la pila usa su eje A→B (135°) para todos.
- **Sin cambios:** el conjunto de eventos, la luz por palabra (R1, E1.1, E2.1) y los contactos.
