#!/bin/bash
cd ~/exp2_g1_enganche/F42b_transferencia || exit 1
export EXP2_GPTOSS_CLAVE="$(cat /home/ros/.config/exp2/gptoss_clave)"
[ -n "$EXP2_GPTOSS_CLAVE" ] || { echo "sin clave"; exit 2; }
for o in constituye recalibra aplica_g1 aplica_sim; do
  echo "== $o inicio $(date '+%F %T %Z')"
  nice -n 15 /usr/bin/python3 -B corre_F42b.py $o --real 2>&1 | grep -v -i bearer
  echo "== $o fin $(date '+%F %T %Z') rc=${PIPESTATUS[0]}"
done
nice -n 15 /usr/bin/python3 -B corre_F42b.py resume > /dev/null 2>&1
echo "FIN $(date '+%F %T %Z')"
