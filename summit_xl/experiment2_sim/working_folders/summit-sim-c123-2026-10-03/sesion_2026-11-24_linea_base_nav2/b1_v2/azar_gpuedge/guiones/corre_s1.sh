#!/bin/bash
# Encargo «azar_gpuedge»: S1 = 1 banco (azg_1, árbol de tiempo) con carga artificial a nice 19.
# stress-ng no existe en gpuedge: sustituto declarado en CRITERIOS.md, 23 bucles python «while 1: pass» a nice 19.
# Apunta sus PID y los mata por PID al acabar.
A=$HOME/summit_sesiones/prep_20261124_ajuste; G=$A/azg_guiones; P=$G/s1_pids.txt; : > $P
for i in $(seq 1 23); do nice -n 19 python3 -c "while 1: pass" > /dev/null 2>&1 < /dev/null & echo $! >> $P; done
sleep 5
python3 $G/lista_az.py S1 1 $G/listas/S1_k01.jsonl > /dev/null
( cd $A/azg_1 && bash corre_az.sh S1 tiempo $G/listas/S1_k01.jsonl )
for p in $(cat $P); do kill $p 2>/dev/null; done; sleep 1
echo "$(date '+%T') S1 acabado · bucles vivos: $(for p in $(cat $P); do kill -0 $p 2>/dev/null && echo $p; done | wc -l)" >> $G/s1.log
