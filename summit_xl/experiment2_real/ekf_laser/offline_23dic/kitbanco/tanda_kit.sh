#!/bin/bash
# 23-dic-2026 · tanda: el guion del kit (viejo 7282dcfa y candidato ba22d894) en el banco 2D con el filtro activo y
# zona muerta de giro. Espera a que acabe la tanda 2 (FIN_ZM2). Sólo simulación.
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; cd $B
for i in $(seq 1 240); do [ -f corridas/FIN_ZM2 ] && break; sleep 15; done
[ -f corridas/FIN_ZM2 ] || { echo "sin FIN_ZM2: no arranco"; exit 3; }
corre() { # NOMBRE KIT ZM_W N
  echo "$(date '+%T') >>> $1 · kit $2 · zm_w $3 · $4 travesías"
  KIT=$2 N=$4 TRAS=kitbanco/tras_kit.sh SIM_MAS="--zm-w $3 ${SIM_MAS_EXTRA:-}" bash $B/corre_zm.sh "$1" activo - "" 120 > kitbanco/corridas/$1.salida 2>&1
  grep -h "^FILA" corridas/$1.arranque.txt | cut -c1-300
  echo "$(date '+%T') <<< $1"
}
mkdir -p kitbanco/corridas; rm -f kitbanco/corridas/FIN_KIT
corre kb_nuevo_zm15 nuevo 0.15 ${N1:-4}
corre kb_viejo_zm15 viejo 0.15 ${N1:-4}
corre kb_nuevo_zm22 nuevo 0.22 ${N2:-3}
corre kb_nuevo_zm00 nuevo 0.0  ${N3:-2}
# modelo de estrés SUPUESTO (la mitad de los barridos del láser se pierde): localización más perezosa, como con el robot cargado
SIM_MAS_EXTRA="--huecos 0.5" corre kb_nuevo_zm15_huecos nuevo 0.15 ${N4:-3}
SIM_MAS_EXTRA="--huecos 0.5" corre kb_viejo_zm15_huecos viejo 0.15 ${N4:-3}
bash $B/banco.sh para
date > kitbanco/corridas/FIN_KIT
