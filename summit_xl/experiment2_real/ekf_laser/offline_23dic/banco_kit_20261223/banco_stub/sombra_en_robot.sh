#!/bin/bash
# sombra_en_robot.sh DE MENTIRA (lado del robot): `para` manda SIGINT al orquestador de palo, por su pid. Sin sombra, lo dice.
[ "${1:-}" = para ] || exit 0
P=$(cat "$HOME/sombra.pid" 2>/dev/null)
if [ -n "$P" ] && kill -0 "$P" 2>/dev/null; then kill -INT "$P"; echo "sombra de palo: SIGINT al orquestador (pid $P)"
else echo "sombra de palo: no había ninguna corriendo"; fi
