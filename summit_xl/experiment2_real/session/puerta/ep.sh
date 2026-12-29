#!/bin/bash
# ep.sh BRAZO POLITICA INTENTO · arranca el conductor de un episodio en el tmux «conductor» (21-dic; lo lleva el agente por orden de Adrián)
W=/Users/adrianlendinezibanez/Documents/_agentes/exp2-summit-real-llm-2026-12-17; SES=$W/sesion_20261221
tmux kill-session -t conductor 2>/dev/null
tmux new-session -d -s conductor -x 220 -y 60 "cd $W && bash corre_episodio.sh ${DECL:-$SES/DECLARACION_20261222.json} $1 $2 S1_A $3 $SES $SES/relevo_$1 2>&1 | tee -a $SES/logs/conductor_$1_$2_i$3.log; echo CONDUCTOR_SALIO; sleep 86400"
