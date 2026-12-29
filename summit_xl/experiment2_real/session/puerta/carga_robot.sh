#!/bin/bash
# carga_robot.sh [LECTURAS] [PAUSA_S] · 23-dic-2026 · la carga del ordenador del robot, una lectura por línea, por UNA sola
# conexión (cada conexión nueva le cuesta procesador al robot). Sólo lee /proc/loadavg. Se acaba sola tras LECTURAS lecturas
# y, pase lo que pase, a los LECTURAS*PAUSA+60 s (timeout en la máquina del laboratorio), para no dejar nada vivo en el robot.
# Lo usa go_orden.sh en la espera previa (carga por debajo de 8.0 dos veces seguidas).
# Ensayo sin robot: ROBOT_SSH="bash -c" bash carga_robot.sh 3 1   (la máquina del laboratorio hace de robot)
# Con el robot encendido, SIN PROBAR (23-dic: el robot estaba apagado).
set -u
N="${1:-74}"; P="${2:-10}"
case "$N$P" in ''|*[!0-9]*) echo "uso: carga_robot.sh [LECTURAS] [PAUSA_S]" >&2; exit 2;; esac
R="${ROBOT_SSH:-ssh -n -o BatchMode=yes -o ConnectTimeout=5 -o ServerAliveInterval=5 summit-wifi}"
case "$R" in *"'"*) echo "carga_robot.sh: ROBOT_SSH no puede llevar comillas simples" >&2; exit 2;; esac
ssh -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=5 -o ServerAliveCountMax=4 gpuedge \
  "timeout $((N * P + 60)) $R 'for i in \$(seq 1 $N); do read -r c resto < /proc/loadavg; echo \"\$c\"; sleep $P; done'" 2>/dev/null
