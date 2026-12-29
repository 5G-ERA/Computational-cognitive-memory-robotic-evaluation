#!/bin/bash
cd ~/exp2_g1_enganche/F42b_transferencia || exit 1
export EXP2_GPTOSS_CLAVE="$(cat /home/ros/.config/exp2/gptoss_clave)"
[ -n "$EXP2_GPTOSS_CLAVE" ] || { echo "sin clave"; exit 2; }
for o in recalibra aplica; do
  echo "== previo $o inicio $(date '+%F %T %Z')"
  nice -n 15 /usr/bin/python3 -B corre_previo.py $o --real 2>&1 | grep -v -i bearer
  echo "== previo $o fin $(date '+%F %T %Z') rc=${PIPESTATUS[0]}"
done
echo "== aplica_sim inicio $(date '+%F %T %Z')"
nice -n 15 /usr/bin/python3 -B corre_F42b.py aplica_sim --real 2>&1 | grep -v -i bearer
echo "FIN $(date '+%F %T %Z')"
