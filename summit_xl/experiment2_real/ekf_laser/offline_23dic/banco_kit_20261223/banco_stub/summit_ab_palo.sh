#!/bin/bash
# summit_ab.sh DE MENTIRA: `ir X Y YAW SEG` tarda 1 s, «lleva» el robot de palo a esa pose y lo apunta con su hora.
ST=${STUB_DIR:?}
[ "$1" = ir ] || exit 0
sleep 1; echo "$2 $3 $4" > "$ST/pose.txt"; echo "$(date +%s) IR $2 $3 $4" >> "$ST/movimientos.log"
echo "status: SUCCEEDED"; echo "number_of_recoveries: 0"
