#!/bin/bash
# Vigilante de la prueba de 30: sale cuando el bucle termina, cuando el relevo termina o para, o a los N minutos (primer argumento).
# Sólo lee: el registro del relevo (Mac) y el del bucle (gpuedge). No toca nada.
MIN=${1:-45}
LOGR=/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1sim-prueba30-2026-12-15/real/relevo_real_20261215.log
motivo="pasaron $MIN minutos"
for i in $(seq 1 "$MIN"); do
  if /usr/bin/grep -q -E '== relevo terminado|relevo parado' "$LOGR"; then motivo="EL RELEVO HA TERMINADO O PARADO"; break; fi
  if ssh -o BatchMode=yes -o ConnectTimeout=12 gpuedge 'test "$(grep -c "== bucle terminado" ~/exp2_g1_p30_prueba_op/bucle_p30_20261215.log)" -ge 2' 2>/dev/null; then motivo="EL BUCLE HA TERMINADO"; break; fi
  /bin/sleep 60
done
echo "== vigilante: $motivo · $(date '+%Y-%m-%d %H:%M:%S %Z')"
echo "== relevo (Mac): últimas líneas"; tail -3 "$LOGR" | cut -c1-260
ssh -o BatchMode=yes -o ConnectTimeout=12 gpuedge 'echo "== bucle: filas $(wc -l < ~/exp2_g1_p30_prueba/salidas/ronda3/ensayos.jsonl 2>/dev/null) de 90 · peticiones $(ls ~/exp2_g1_p30_prueba/relevo | grep -c peticion) · respuestas $(ls ~/exp2_g1_p30_prueba/relevo | grep -c respuesta)"; grep -v "^{" ~/exp2_g1_p30_prueba_op/bucle_p30_20261215.log | grep -E "^== |AVISO|PARA|código|Traceback" | tail -n 4 | cut -c1-200; cat ~/exp2_g1_p30_prueba/relevo/latido_relevo.json | cut -c1-130' 2>&1
/opt/homebrew/bin/tmux has-session -t exp2p30_relevo 2>/dev/null && echo "sesión del relevo: viva" || echo "sesión del relevo: TERMINADA"
