#!/bin/bash
# lee_travesia.sh · 23-dic-2026 · en la máquina del laboratorio · SÓLO LECTURA. Qué pasó en una travesía YA RECOGIDA, en una
# pantalla y SIN POSICIONES: sólo estados, distancias al objetivo, errores de rumbo, segundos y recuentos. No imprime ningún
# punto pedido ni ninguna pose, así que vale igual para un episodio con modelo.
#   bash lee_travesia.sh             la última del lote de hoy
#   bash lee_travesia.sh T52         ésa
#   DIA=20261222 SIN_ROBOT=1 bash lee_travesia.sh T51      una de otro día, sin conectarse al robot
# Con el robot encendido añade (UNA conexión, sólo Docker): las ventanas de 30 s del láser del filtro durante la travesía,
# los reinicios del filtro y la carga de ahora.
DIA=${DIA:-$(date +%Y%m%d)}; S=${SESION_RAIZ:-$HOME/summit_sesiones/sombra}/sombra_$DIA; H=${SUMMIT_HOST:-summit-wifi}
[ -d "$S/robusto" ] || { echo "no hay lote de ese día: $S/robusto"; exit 1; }
if [ -n "${1:-}" ]; then D=$(grep -l -x "$1" "$S"/robusto/robusto_*/ID_TRAVESIA.txt 2>/dev/null | tail -1); D=${D%/ID_TRAVESIA.txt}
else D=$(ls -d "$S"/robusto/robusto_* 2>/dev/null | tail -1); fi
{ [ -n "$D" ] && [ -d "$D" ]; } || { echo "no encuentro la travesía ${1:-(la última)} en $S/robusto"; exit 1; }
ID=$(tr -d '\r\n ' < "$D/ID_TRAVESIA.txt" 2>/dev/null); L="$D/log.txt"; N="$D/nav2_contenedor.log"
# ¿La parada era la del guion o una posición PEDIDA (por un modelo o tecleada)? Si no consta que era la del guion, se tapa también
# la distancia al plano de la puerta de la línea FIN: con una parada pedida, esa distancia delata la posición que se pidió.
if grep -a -q '"pedida": "punto del guion"' "$S/logs/lanzamiento_$ID.json" 2>/dev/null; then GUION=1; else GUION=0; fi
tapa() {   # fuera cualquier par de coordenadas y cualquier rumbo; y, si la parada fue pedida, la distancia al plano
  if [ "$GUION" = 1 ]; then sed -E 's/\([^()]*[0-9][^()]*,[^()]*\)/(…)/g; s/yaw -?[0-9.]+°/yaw …/g'
  else sed -E 's/\([^()]*[0-9][^()]*,[^()]*\)/(…)/g; s/yaw -?[0-9.]+°/yaw …/g; s/centro a -?[0-9.]+ m/centro a … m/g'; fi
}
echo "== ${ID:-?} · $(basename "$D")$([ "$GUION" = 1 ] || echo ' · PARADA PEDIDA (distancia al plano tapada)') · $(grep -a '=== FIN' "$L" 2>/dev/null | tail -1 | sed -E 's/^[0-9:]+ +//; s/^=== //; s/ ===$//' | tapa | cut -c1-200)"
if [ -s "$D/carga.tsv" ]; then
  echo "   carga del robot por fases: $(awk -F'\t' '{split($3, a, " "); printf "%s %s · ", $2, a[1]}' "$D/carga.tsv" | sed 's/ · $//')"
  awk -F'\t' 'NR==1 {split($3, a, " "); c=a[1]} END {if (c+0 > 9.5) print "   >>> EMPEZÓ CON LA CARGA POR ENCIMA DE 9,5 (" c "): esta travesía no vale como prueba de nada más"}' "$D/carga.tsv"
fi
echo "   tramos de Nav2: $(sed -n -E 's/^[0-9:]+ +([a-z_]+): ([A-Z_]+) .* a ([0-9.]+|nan) m del objetivo.*/\1 \2 a \3 m/p' "$L" 2>/dev/null | tr '\n' ';' | sed 's/;/ · /g; s/ · $//')"
echo "   dados por llegados tras un aborto de Nav2: $(grep -a -c 'lo doy por llegado' "$L" 2>/dev/null) · reintentos con limpieza de mapas: $(grep -a -c 'limpio costmaps y reintento' "$L" 2>/dev/null)"
AL=$( { sed -n -E 's/.*error (-?[0-9.]+)° · alineado en ([0-9]+) pasos, ([0-9]+)s.*/alineado (error \1°, \2 pasos, \3 s)/p; s/.*error (-?[0-9.]+)° \(se agotó el tiempo, ([0-9]+) pasos\).*/se agotó el tiempo (error \1°, \2 pasos)/p; s/.*sin alinear \(error (-?[0-9.]+)°, límite ([0-9.]+)°\).*/SIN ALINEAR (error \1°, límite \2°)/p; s/.*error (-?[0-9.]+)° ≤ ([0-9.]+)°.*/vale (error \1° ≤ \2°)/p; s/.*láser mudo al alinear.*/LÁSER MUDO AL ALINEAR/p' "$L" 2>/dev/null; } | tr '\n' ';' | sed 's/;/ · /g; s/ · $//')
echo "   alineación: ${AL:-no llegó a alinear}"
echo "   acuse de la sombra: $(sed -n -E 's/.*acuse en ([0-9]+) s.*/\1 s/p' "$L" 2>/dev/null | tr '\n' ' ')$(grep -a -q 'acuse en' "$L" 2>/dev/null || echo 'no hubo')"
if [ -s "$N" ]; then
  echo "   controlador de Nav2: avisos de ritmo $(grep -a -c 'Control loop missed' "$N") · «Failed to make progress» $(grep -a -c 'Failed to make progress' "$N") · objetivos fallidos $(grep -a -c 'Goal failed' "$N") · láser sin llegar al mapa de costes $(grep -a -c -i 'has not been updated' "$N") · otros errores $(grep -a '\[ERROR\]' "$N" | grep -a -v -c -E 'Failed to make progress|Goal failed')"
else echo "   (sin registro de Nav2 en la carpeta de la travesía)"; fi
if [ "${SIN_ROBOT:-0}" != 1 ] && [ -s "$D/carga.tsv" ]; then
  T0=$(head -1 "$D/carga.tsv" | cut -f1); T1=$(tail -1 "$D/carga.tsv" | cut -f1)
  ssh -o BatchMode=yes -o ConnectTimeout=6 "$H" "T0=$T0 T1=$T1 bash -s" 2>/dev/null <<'ROBOT' || echo "   (el robot no responde: sin las ventanas del láser del filtro)"
id=$(docker ps -aq --filter "label=com.docker.compose.project=ekf-laser" | head -1)
if [ -z "$id" ]; then echo "   filtro: no está instalado en el robot"; else
  W=$(docker logs --since "$T0" --until "$((T1 + 31))" "$id" 2>&1 | grep -a 'rf2o 30 s' | sed -E 's/.*aceptados ([0-9]+), rechazados ([0-9]+) \(de ellos por hueco > max_dt: ([0-9]+)\).*/\1 \3/')
  if [ -z "$W" ]; then echo "   filtro: sin ventanas del láser en ese rato (¿parado?) · reinicios $(docker inspect -f '{{.RestartCount}}' "$id")"
  else echo "   láser en el filtro durante la travesía, ventanas de 30 s (aceptados/huecos): $(echo "$W" | awk '{printf "%s/%s ", $1, $2}')· la peor $(echo "$W" | awk 'NR==1 || $1<m {m=$1} END {printf "%.1f", m/30}') barridos/s · huecos $(echo "$W" | awk '{h+=$2} END {print h}') · reinicios del filtro $(docker inspect -f '{{.RestartCount}}' "$id")   (T51: 186/1 y 232/1)"; fi
fi
echo "   carga del robot ahora: $(cut -d' ' -f1-3 /proc/loadavg)"
ROBOT
fi
