#!/bin/bash
# 17-dic-2026 · Summit real · la decisión en la parada. Se lanza en la terminal 2 del Mac, con el robot ESPERANDO
# (la terminal 1 enseña la línea «2c»). Trae el registro de esa parada, lee la puerta (Kimi y Opus, lecturas A y B)
# y pregunta a la persona. Sólo «cruza» mueve el robot, y pide además un ENTER. No llama a ningún modelo.
set -u
AQUI=$(cd "$(dirname "$0")" && pwd); K='~/summit_sesiones/20261217_llm/sesion.sh'
tapa() { sed -E 's/[0-9]{1,3}(\.[0-9]{1,3}){3}/[ip]/g'; }
O=$(ssh -o ConnectTimeout=10 -o BatchMode=yes gpuedge "bash $K registro" 2>&1); echo "$O" | tapa
E=$(echo "$O" | grep "está esperando decisión")
[ -n "$E" ] || { echo; echo ">>> The robot is NOT waiting for a decision now. Nothing written. (Wait for the «2c» line in terminal 1.)"; exit 1; }
ID=$(echo "$E" | grep -o '"travesia": *"[^"]*"' | grep -oE 'T[0-9]+' | head -1)
IDR=$(echo "$O" | grep -oE 'registro de T[0-9]+' | grep -oE 'T[0-9]+' | tail -1)
[ -n "$ID" ] || ID=$IDR
[ -n "$ID" ] || { echo ">>> No record of this stop yet. Run this command again in a few seconds. Nothing written."; exit 1; }
[ -z "$IDR" ] || [ "$IDR" = "$ID" ] || { echo ">>> The record brought is of $IDR but the robot waits in $ID: run this command again in a few seconds. Nothing written."; exit 1; }
echo; echo ">>> gate of $ID (state at the stop, robot waiting):"
bash "$AQUI/../gate/gate_check.sh" summit "$ID"; RC=$?
[ $RC = 0 ] || echo ">>> THE GATE COULD NOT BE READ (code $RC). Without a reading the gate cannot say INSIDE."
echo
read -r -p ">>> $ID · type  cruza  to cross (then ENTER again, Natan at the stop) · anything else = do NOT cross: " D
if [ "$D" = cruza ]; then exec ssh -t gpuedge "bash $K cruza"
else ssh -o ConnectTimeout=10 -o BatchMode=yes gpuedge "bash $K no_cruza" 2>&1 | tapa; fi
