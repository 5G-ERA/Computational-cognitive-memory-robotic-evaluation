#!/bin/sh
# SONDA del brazo GPT-6 Luna (gpt-luna-codex) con la CONFIGURACIÓN SIN «image_generation» · preparada el 21-dic-2026 · NO lanzada
# por el agente. Dos llamadas de una palabra («Reply with the single word: ok») a gpt-6-luna por la CLI de Codex, dentro de su
# encierro y con su CODEX_HOME propio, igual que la última sonda del 14-dic (--dos-turnos). La configuración es la del 14-dic
# (47c7a2fd2c39…) más «--disable image_generation» (config_luna/, e39013f42ea3…): Codex 0.165.0 añade ahora la herramienta
# image_gen al menú de exec y la sonda de las 09:39 midió 5226 tokens (umbral 5000). El umbral NO cambia.
# La exige el relevo de Luna: la última, de ESTA configuración (e39013f42ea3…), de menos de 24 h. Una por día de sesión.
# ES UNA LLAMADA AL MODELO: sólo con el sí de Adrián en ese momento. Si no pasa, NO se repite: se le dice a Adrián.
# Imprime sólo rc, estado, tokens, duración y «¿exactamente ok?» (Codex no dice el modelo servido); lo apunta en pruebas/SONDAS.log.
# La copia de antes (configuración del árbol): versiones/sonda_luna.sh_20261221_antes_config_luna.
# Uso:  sh sonda_luna.sh FICHERO_CON_LAS_PALABRAS_DE_ADRIAN      (su sí, literal, en un fichero escrito sin shell)
P="${1:-}"
if [ -z "$P" ] || [ ! -s "$P" ]; then
  echo "sonda_luna.sh: falta el fichero con las palabras de Adrián (su sí, literal)" >&2; exit 2
fi
D=/Users/adrianlendinezibanez/Documents/_agentes/exp2-real-cli-opus-2026-12-21
CFG=$D/config_luna/config_cli_gpt-luna-codex.json
SHA=e39013f42ea308bb08412f2357bec5466f8eb964b42b9fef56d5f184fb5d2f56
out=$(/usr/bin/nice -n 15 /usr/bin/python3 -I -B "$D/sonda_luna.py" sonda --config "$CFG" --sha-config "$SHA" \
      --palabras-de "$P" --dos-turnos 2>&1)
rc=$?
v=$(/opt/homebrew/bin/codex --version 2>&1 | head -1)
printf '== %s · sonda Luna (sin image_generation) · %s · rc %s\n%s\n' "$(date)" "$v" "$rc" "$out" >> "$D/pruebas/SONDAS.log"
printf '%s\nrc %s\n' "$out" "$rc"
exit $rc
