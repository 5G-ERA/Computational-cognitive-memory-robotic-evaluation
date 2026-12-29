#!/bin/bash
# Prueba de «regla_B_camino.py equivalencia-c3» (la orden R2) con una corrida de C3 SINTÉTICA · 28-nov-2026.
# Nada real: los datos los inventa llm/pruebas/sintetico.py (mapa y «respuestas» sintéticos, semilla fija), la corrida se
# hace en modo seco (sin red, sin modelo) y todo queda en regla_B/ensayo_seco/equiv_sint/ y en el scratchpad (el
# directorio sintético tiene que llamarse «…sint…» y estar fuera de toda «recogida»). El código vivo sólo se lee (-B).
#   bash prueba_equivalencia_sintetica.sh DIR_SINTETICO_EN_EL_SCRATCHPAD
set -u
E="$(cd "$(dirname "$0")" && pwd)"; RB="$(dirname "$E")"
F=/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13
H="$RB/herramientas_B/regla_B_camino.py"
PY="/usr/bin/nice -n 15 /usr/bin/python3 -B"
S="$1"; W="$E/equiv_sint"
case "$(basename "$S")" in sint_*) ;; *) echo "el directorio sintético tiene que llamarse sint_…"; exit 2;; esac
rm -rf "$W" "$S"; mkdir -p "$W"
export PYTHONDONTWRITEBYTECODE=1
pasan=0; total=0
ok() { total=$((total+1)); if [ "$2" = "$3" ]; then pasan=$((pasan+1)); echo "PASA   $1"; else echo "FALLA  $1  · esperado $2, obtenido $3"; fi; }

$PY "$F/llm/pruebas/sintetico.py" "$S" > "$W/00_sintetico.txt" 2>&1; ok "sintetico.py (datos inventados) en el scratchpad" 0 $?
$PY "$F/llm/corre_llm.py" prepara-c3 --ccm "$S/ccm_sintetico.json" --salida "$W/prep_C3_sint" > "$W/01_prepara.txt" 2>&1; ok "prepara-c3 con el mapa sintético" 0 $?
$PY "$F/llm/corre_llm.py" llama --cond C3 --prep "$W/prep_C3_sint" --salida "$W/corridas/C3_E0" --modo seco --respuestas "$S/respuestas_C3/recorte_consenso" > "$W/02_llama.txt" 2>&1; ok "llama --modo seco (5 respuestas sintéticas, sin red)" 0 $?
$PY "$F/llm/corre_llm.py" valida --cond C3 --prep "$W/prep_C3_sint" --corrida "$W/corridas/C3_E0" > "$W/03_valida.txt" 2>&1; ok "valida (código vivo)" 0 $?
$PY "$F/llm/corre_llm.py" consenso --cond C3 --prep "$W/prep_C3_sint" --corrida "$W/corridas/C3_E0" > "$W/04_consenso.txt" 2>&1; ok "consenso (código vivo)" 0 $?
X=$(/usr/bin/shasum -a 256 "$W/corridas/C3_E0/politica_consenso_C3.json" | /usr/bin/cut -c1-64)
ANTES=$(cd "$W/corridas/C3_E0" && /usr/bin/find . -type f -exec /usr/bin/shasum -a 256 {} + | /usr/bin/sort | /usr/bin/shasum -a 256 | /usr/bin/cut -c1-64)
echo "         política sintética de C3: $X"

$PY "$H" equivalencia-c3 --origen "$W/corridas/C3_E0" --destino "$W/eq_vivo/C3_E0" --prep "$W/prep_C3_sint" --sha-politica "$X" --sin-huellas > "$W/10_eq_vivo.txt" 2> "$W/10_eq_vivo.err"
ok "equivalencia-c3 con el código VIVO sobre la corrida sintética: rc 0 (misma política)" 0 $?
ok "  …y dice MISMA_POLITICA true" 1 "$(/usr/bin/grep -c '"MISMA_POLITICA": true' "$W/10_eq_vivo.txt")"
ok "  …y en pantalla no hay ni motivos ni recortes ni celdas (sólo validas, codigos y sha)" 0 "$(/usr/bin/grep -c -E 'motivos|recorte|jaccard|n_region|celdas' "$W/10_eq_vivo.txt")"
if [ -f "$RB/staging/llm/corre_llm.py" ]; then
  $PY "$H" equivalencia-c3 --origen "$W/corridas/C3_E0" --destino "$W/eq_staging/C3_E0" --prep "$W/prep_C3_sint" --sha-politica "$X" --sin-huellas --corre-llm "$RB/staging/llm/corre_llm.py" > "$W/11_eq_staging.txt" 2> "$W/11_eq_staging.err"
  ok "equivalencia-c3 con el código de STAGING (llm_comun.py con la regla B) sobre la misma corrida sintética: rc 0" 0 $?
  ok "  …y dice MISMA_POLITICA true (la regla B no cambia esta C3 sintética)" 1 "$(/usr/bin/grep -c '"MISMA_POLITICA": true' "$W/11_eq_staging.txt")"
fi
$PY "$H" equivalencia-c3 --origen "$W/corridas/C3_E0" --destino "$W/eq_malo/C3_E0" --prep "$W/prep_C3_sint" --sha-politica 0000000000000000000000000000000000000000000000000000000000000000 --sin-huellas > "$W/12_eq_malo.txt" 2> "$W/12_eq_malo.err"
ok "equivalencia-c3 con OTRO sha esperado: PARA (rc 3)" 3 $?
$PY "$H" equivalencia-c3 --origen "$W/corridas/C3_E0" --destino "$W/eq_vivo/C3_E0" --prep "$W/prep_C3_sint" --sha-politica "$X" --sin-huellas > "$W/13_eq_existe.txt" 2> "$W/13_eq_existe.err"
ok "equivalencia-c3 sobre una copia que ya existe: PARA (rc 3)" 3 $?
$PY "$H" equivalencia-c3 --origen "$W/corridas/C3_E0" --destino "$W/eq_sin_r1/C3_E0" --prep "$W/prep_C3_sint" --sha-politica "$X" > "$W/14_eq_sin_r1.txt" 2> "$W/14_eq_sin_r1.err"
ok "equivalencia-c3 SIN la regla B aplicada en vivo (o sin huellas): PARA (rc 3) antes de copiar nada" 3 $?
ok "  …y no dejó ninguna copia" 0 "$([ -e "$W/eq_sin_r1" ] && echo 1 || echo 0)"
DESPUES=$(cd "$W/corridas/C3_E0" && /usr/bin/find . -type f -exec /usr/bin/shasum -a 256 {} + | /usr/bin/sort | /usr/bin/shasum -a 256 | /usr/bin/cut -c1-64)
ok "la corrida ORIGINAL (sintética) tiene los mismos ficheros con los mismos sha que antes de las equivalencias" "$ANTES" "$DESPUES"
echo "$pasan de $total"; date "+%Y-%m-%d %H:%M:%S %Z"
[ "$pasan" = "$total" ]
