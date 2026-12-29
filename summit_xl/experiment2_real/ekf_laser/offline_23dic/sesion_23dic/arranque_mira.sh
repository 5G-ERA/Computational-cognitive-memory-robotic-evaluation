#!/bin/bash
# arranque_mira.sh · 23-dic-2026 · en la máquina del laboratorio · SÓLO LECTURA: no cambia ni mueve nada.
# UNA conexión al Summit y NINGUNA orden de ROS (cada orden ros2 gasta cerca de un núcleo unos segundos): sólo /proc y Docker.
# Tras encender el robot dice si está como se dejó el 22-dic: reloj, carga, cámaras, comprobaciones de salud, filtro
# (láser + Kalman), de qué odometría cuelga AMCL, guion del kit, y qué gasta procesador ahora mismo.
#   bash arranque_mira.sh            una lectura (unos 8 s). NO lanzarlo con una travesía en marcha.
#   LOCAL=1 bash arranque_mira.sh    prueba sin robot: corre el bloque aquí (con un docker de pega delante en el PATH)
H=${SUMMIT_HOST:-summit-wifi}; KIT=${KIT:-$HOME/summit_sesiones/20261218}
HOY=$(sha256sum "$KIT/summit_ab_robusto.sh" 2>/dev/null | cut -c1-16)
AQUI=$(dirname "$(readlink -f "$0")")
if [ "${LOCAL:-0}" = 1 ]; then HOY=$HOY G=$(date +%s) bash "$AQUI/arranque_bloque.sh" 2>&1
else ssh -o BatchMode=yes -o ConnectTimeout=8 "$H" "HOY=$HOY G=$(date +%s) bash -s" < "$AQUI/arranque_bloque.sh" 2>&1 || { echo ">>> el robot no responde por SSH (¿encendido? la WiFi tarda un par de minutos)"; exit 1; }; fi
