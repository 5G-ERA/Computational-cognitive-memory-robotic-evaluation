#!/bin/bash
# Tanda 6 (24-nov-2026, madrugada, pasada 2): POR QUÉ no cruza el TEB del robot y qué lo separa de «cruza».
B=$HOME/summit_sesiones/prep_20261124/banco; cd $B
GUION="guion:1.83,-3.42,-89"; C10="d10_L0_H0:1.7375,-3.275,-90"
FCO=controller_server.ros__parameters.FollowPath
# r1: lo de siempre (TEB del robot, mapa corregido, AMCL, láser realista) con la sonda del costmap local puesta
SONDA=1 bash corre_celda2.sh r1_teb_vano_amcl_sonda amcl vano vano 1.5 0.02 2 real "$GUION" "$C10"
# r2: TEB del robot, vano de 0,95 m, pose perfecta y láser sin ruido: ¿cruza cuando sobra sitio y no hay ruido?
SONDA=1 bash corre_celda2.sh r2_teb_vano0950_verdad_ruido0 verdad $B/mapas_ancho/vano_0950.yaml $B/mapas_ancho/vano_0950.yaml 1.5 0.02 2 "--ruido 0.0" "$GUION"
# r3: TEB del robot con UN parámetro cambiado: que la optimización vea los obstáculos del costmap
AJUSTES="$FCO.include_costmap_obstacles=true" SONDA=1 bash corre_celda2.sh r3_teb_obst_vano_amcl amcl vano vano 1.5 0.02 3 real "$GUION" "$C10"
echo "TANDA6 TERMINADA $(date '+%F %T')" > corridas/TANDA6_FIN
