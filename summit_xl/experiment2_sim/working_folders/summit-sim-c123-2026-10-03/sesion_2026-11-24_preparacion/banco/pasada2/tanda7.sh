#!/bin/bash
# Tanda 7 (24-nov-2026, pasada 2). Espera a la 6.
#  r4: TEB del robot TAL CUAL, mapa corregido, AMCL, láser realista: ¿hay alguna pose de pre-cruce desde la que cruce?
#      Salidas MÁS CERCA de la puerta, centradas y alineadas (la cara del muro del lado de salida está en y ≈ -4,10;
#      la huella mide 0,361 m hacia delante): y -3,55 (morro a 0,19 m de la cara), -3,70 (a 0,04 m) y -3,80 (morro
#      6 cm dentro del hueco).
#  r5: DWB (el controlador por defecto de Nav2, el que llevaba este banco en septiembre), mapa corregido, AMCL, láser
#      realista, la rejilla de la pregunta 4 (rumbo, lateral, distancia) con 2 intentos por pose.
#  r6: DWB con el mapa del robot (puerta de 0,640 m en el mapa) y el mundo con la puerta de la cinta.
B=$HOME/summit_sesiones/prep_20261124/banco; cd $B
while [ ! -f corridas/TANDA6_FIN ]; do sleep 5; done
GUION="guion:1.83,-3.42,-89"
SONDA=1 bash corre_celda2.sh r4_teb_vano_amcl_cerca amcl vano vano 1.5 0.02 3 real \
  "y355_L0_H0:1.7375,-3.55,-90" "y370_L0_H0:1.7375,-3.70,-90" "y380_L0_H0:1.7375,-3.80,-90"
CONTROLADOR=dwb bash corre_celda2.sh r5_dwb_vano_amcl_q4 amcl vano vano 1.5 0.02 2 real "$GUION" \
  "d10_L0_H0:1.7375,-3.275,-90" "d10_L+07_H0:1.8075,-3.275,-90" "d10_L-07_H0:1.6675,-3.275,-90" \
  "d10_L+15_H0:1.8875,-3.275,-90" "d10_L-15_H0:1.5875,-3.275,-90" \
  "d10_L0_H+9:1.7375,-3.275,-81" "d10_L0_H+15:1.7375,-3.275,-75" "d10_L0_H-9:1.7375,-3.275,-99" "d10_L0_H-15:1.7375,-3.275,-105" \
  "d08_L0_H0:1.7375,-3.475,-90" "d08_L+15_H+15:1.8875,-3.475,-75" "d08_L-15_H-15:1.5875,-3.475,-105" "d08_L+15_H-15:1.8875,-3.475,-105"
CONTROLADOR=dwb bash corre_celda2.sh r6_dwb_robot_amcl amcl vano robot 1.5 0.02 3 real "$GUION"
echo "TANDA7 TERMINADA $(date '+%F %T')" > corridas/TANDA7_FIN
