#!/bin/bash
# Relevo de la prueba de 30 salidas del G1 simulado (real, Bedrock), 15-dic-2026. Argumento: la ruta de la autorización.
# Es lanza_relevo_real_2.sh del 8-dic con la carpeta remota y el registro cambiados; nada más.
AUT="$1"; [ -f "$AUT" ] || { echo "falta la autorización"; exit 91; }
LOG="/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1sim-prueba30-2026-12-15/real/relevo_real_20261215.log"
cd "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria/relevo" || exit 90
echo "== relevo lanzado $(date '+%Y-%m-%d %H:%M:%S %Z')" >> "$LOG"
/usr/bin/caffeinate -i /usr/bin/env -u MANTLE_ENSAYO /usr/bin/python3 -u -I -B relevo_mac.py lanza --ssh gpuedge --remoto '~/exp2_g1_p30_prueba/relevo' \
  --autorizacion "$AUT" \
  --config /Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2/c2c3_mantle/kimi-k2.5/config/config_mantle_kimi-k2.5.json \
  --sha-config a3b62a1843e3aead9c6ed726b3ea8c8f8a8c4eae0a6da4f27930f47712e6fa27 \
  --liberacion "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria/tandas/congeladas/liberacion_v2.json" --sha-liberacion 7f94d43390b5ea875b2fbbe19beed786a8cfa9b694b6c46f9118fbb0959f9fbf \
  --calibracion "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria/tandas/congeladas/calibracion_S3.json" --sha-calibracion 44daa6adcfa1f8864f8fcd37f4df5f3eabb722f230654e095f3639978928aeab \
  2>&1 | /usr/bin/grep --line-buffered -v -i -E 'bearer|token_bedrock|aws_' >> "$LOG"
echo "== relevo terminado $(date '+%Y-%m-%d %H:%M:%S %Z') rc=${PIPESTATUS[0]}" >> "$LOG"
