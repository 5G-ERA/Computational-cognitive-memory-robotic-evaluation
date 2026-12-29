# en el Mac: copiar (bytes; no se abre nada; sin los ._ de macOS)
GV=/home/ros/summit_sesiones/sesion_2026-11-26_recogida_v2; GA=/home/ros/summit_sesiones/prep_20261124_ajuste
rsync -a --ignore-existing --exclude '._*' $MV/c2c3_mantle/kimi-k2.5/real/C2/corridas/C2_E0/ gpuedge:$GV/c2c3_mantle/kimi-k2.5/real/C2/corridas/C2_E0/
rsync -a --ignore-existing --exclude '._*' $MV/c2c3_mantle/kimi-k2.5/real/C3/corridas/C3_E0/ gpuedge:$GV/c2c3_mantle/kimi-k2.5/real/C3/corridas/C3_E0/
cd $MV && rsync -aR --ignore-existing c2c3_mantle/DESVIACION_MANTLE.md c2c3_mantle/AUTORIZACION_ADRIAN_2026-11-28_regla_B.md \
  c2c3_mantle/regla_B/DESVIACION_REGLA_B.md c2c3_mantle/kimi-k2.5/real/INFORME_K25.md \
  c2c3_mantle/kimi-k2.5/real/C2/escalera_C2_E1/ESCALERA_C2.json c2c3_mantle/kimi-k2.5/real/C2/escalera_C2_reglaB/ESCALERA_C2.json \
  c2c3_mantle/kimi-k2.5/real/C3/escalera_C3/ESCALERA_C3.json gpuedge:$GV/
rsync -a --ignore-existing $MS/llm/llm_comun.py.antes_20261128r gpuedge:$GA/llm/llm_comun.py.antes_20261128r
rsync -a $MS/llm/llm_comun.py gpuedge:$GA/llm/llm_comun.py     # éste SÍ sustituye al desplegado (fcd36798… → 91ef27af…, la regla B)
