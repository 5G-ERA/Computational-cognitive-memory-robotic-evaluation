#!/bin/bash
# resp.sh PATRON RESPUESTA [TOPE_S] · 23-dic-2026 · espera a que el conductor (tmux «conductor») esté PREGUNTANDO algo que
# contenga PATRON (la pregunta puede ocupar dos líneas del panel) y sólo entonces teclea RESPUESTA. Dice claro si NO la envió.
# Nació porque a las 18:20 del 23-dic un «si» no se envió (la pregunta aún no había salido) y se perdieron 4 minutos.
P=$1; R=$2; T=${3:-45}; t0=$(date +%s)
while :; do
  u=$(tmux capture-pane -p -J -S -6 -t conductor 2>/dev/null | grep -a -v -E '^\s*$' | tail -n 3)
  if printf '%s\n' "$u" | tail -n 1 | grep -a -q -E '^> *$' && printf '%s\n' "$u" | grep -a -q -F -- "$P"; then
    tmux send-keys -t conductor "$R" Enter; echo "$(date +%T) ENVIADO [${R}] (el conductor preguntaba: ${P})"; exit 0
  fi
  if [ $(( $(date +%s) - t0 )) -ge "$T" ]; then echo "$(date +%T) NO ENVIADO [${R}]: en ${T} s el conductor no ha preguntado [${P}]"; exit 1; fi
  sleep 1
done
