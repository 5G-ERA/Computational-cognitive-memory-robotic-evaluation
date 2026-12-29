#!/bin/bash
# cpu_durante.sh · 23-dic-2026 · en la máquina del laboratorio. UNA conexión al Summit. SÓLO LECTURA (un «top» con nice 19).
#   bash cpu_durante.sh [ETIQUETA] [SEGUNDOS]        p. ej.   bash cpu_durante.sh T52 420
# Apunta cada 5 s qué programas gastan el procesador del robot mientras corre una travesía, para saber DE QUÉ está hecha la
# carga (hasta hoy sólo teníamos la carga total). Escribe aquí, no en el robot: sesion_23dic/cpu/cpu_ETIQUETA_HHMMSS.txt
# Al acabar, o con Ctrl+C, saca el resumen por programa. No usa ninguna orden de ROS.
H=${SUMMIT_HOST:-summit-wifi}; ET=${1:-banco}; SEG=${2:-420}; N=$(( SEG / 5 + 1 ))
AQUI=$(dirname "$(readlink -f "$0")"); mkdir -p "$AQUI/cpu"; O="$AQUI/cpu/cpu_${ET}_$(date +%H%M%S).txt"
ORDEN="LC_ALL=C nice -n 19 top -b -d 5 -n $N -w 200"
resumen() {
  awk -F ' · ' '{ nl++; split($1, h, " "); c = h[3] + 0; sc += c; if (c > mc) mc = c
        for (i = 2; i <= NF; i++) { split($i, b, " "); t[b[1]] += b[2]; if (b[2] + 0 > mx[b[1]] + 0) mx[b[1]] = b[2] } }
      END { if (!nl) { print "== sin muestras"; exit }
        printf "== RESUMEN · %d muestras, una cada 5 s · carga media %.1f, máxima %.1f · por programa, en %% de UN núcleo (el robot tiene 8):\n", nl, sc / nl, mc
        for (i = 0; i < 10; i++) { m = -1; for (k in t) if (t[k] > m) { m = t[k]; mk = k }; if (m < 0) break
          printf "     %-18s media %5.0f   máximo %5.0f\n", mk, m / nl, mx[mk]; delete t[mk] }
        print "   (la media cuenta 0 cuando el programa no está entre los 6 primeros de esa muestra)" }' "$O"
  echo "== guardado en $O"
}
trap 'echo; resumen; exit 0' INT
if [ "${LOCAL:-0}" = 1 ]; then FUENTE=(bash -c "$ORDEN"); else FUENTE=(ssh -o BatchMode=yes -o ConnectTimeout=8 "$H" "$ORDEN"); fi
echo "== procesador del Summit durante «$ET» · $SEG s · Ctrl+C para acabar antes"
"${FUENTE[@]}" 2>&1 | awk '
  function emite(   k, i, m, mk, out) { out = hora " carga " carga
    for (i = 0; i < 6; i++) { m = -1; for (k in s) if (s[k] > m) { m = s[k]; mk = k }; if (m < 0.5) break; out = out sprintf(" · %s %.0f", mk, m); delete s[mk] }
    print out; fflush() }
  /^top - / { if (n > 1) emite(); n++; split("", s); hora = $3; c = $0; sub(/.*load average: /, "", c); sub(/,.*/, "", c); carga = c; p = 0; next }
  /^ *PID / { p = 1; next }
  p && NF >= 12 { s[$12] += $9 }
  END { if (n > 1) emite() }' | tee "$O"
rc=${PIPESTATUS[0]}; resumen
[ "$rc" = 255 ] && echo ">>> el robot no responde por SSH"; exit 0
