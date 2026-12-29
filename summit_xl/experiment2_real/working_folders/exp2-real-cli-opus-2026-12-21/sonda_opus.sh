#!/bin/sh
# SONDA del brazo Opus (claude-opus-cc) con el CLIENTE GUARDADO 2.1.353 · preparada el 21-dic-2026 · NO lanzada por el agente.
# Dos llamadas de una palabra («Reply with the single word: ok») a Opus por la CLI de Claude Code, con la misma carpeta de cuenta
# que el 14-dic (sólo este brazo), igual que la última sonda del 14-dic (--dos-turnos).
# La exige el relevo de Opus: la última, de ESTA configuración (291fd1a043b7…), de menos de 24 h. Una por día de sesión.
# ES UNA LLAMADA AL MODELO: sólo con el sí de Adrián en ese momento. Si no pasa, NO se repite: se le dice a Adrián.
# Imprime sólo rc, estado, modelo servido, tokens, duración y «¿exactamente ok?» (nunca el texto); lo apunta en pruebas/SONDAS.log.
# Uso:  sh sonda_opus.sh FICHERO_CON_LAS_PALABRAS_DE_ADRIAN      (su sí, literal, en un fichero escrito sin shell)
P="${1:-}"
if [ -z "$P" ] || [ ! -s "$P" ]; then
  echo "sonda_opus.sh: falta el fichero con las palabras de Adrián (su sí, literal)" >&2; exit 2
fi
D=/Users/adrianlendinezibanez/Documents/_agentes/exp2-real-cli-opus-2026-12-21
CFG=$D/config/config_cli_claude-opus-cc.json
SHA=291fd1a043b7b7de74ea3f050632a5c958a6d66777d0f0f18a9a806091b37475
out=$(/usr/bin/nice -n 15 /usr/bin/python3 -I -B "$D/sonda_opus.py" sonda --config "$CFG" --sha-config "$SHA" \
      --palabras-de "$P" --dos-turnos 2>&1)
rc=$?
printf '== %s · sonda Opus (cliente guardado) · rc %s\n%s\n' "$(date)" "$rc" "$out" >> "$D/pruebas/SONDAS.log"
printf '%s\nrc %s\n' "$out" "$rc"
exit $rc
