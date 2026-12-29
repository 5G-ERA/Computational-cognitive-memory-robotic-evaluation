printf '{"gpuedge": {"MUNDO_B1": "%s", "MAPA_NAV": "%s"}, "a6000": {"MUNDO_B1": "%s", "MAPA_NAV": "%s"}}\n' \
  $A/rvg_1/mapa_fino/mapa_25mm_vano.yaml $A/rvg_1/mapa_robot/rbk_2026_09_17_16_23_20.yaml \
  $A/rvg_1/mapa_fino/mapa_25mm_vano.yaml $A/rvg_1/mapa_robot/rbk_2026_09_17_16_23_20.yaml > $A/actas/MAPAS_ETIQUETA.json
echo '== MAPAS_ETIQUETA.json'
cat $A/actas/MAPAS_ETIQUETA.json
sha256sum $A/actas/MAPAS_ETIQUETA.json
for f in $A/rvg_1/mapa_fino/mapa_25mm_vano.yaml $A/rvg_1/mapa_robot/rbk_2026_09_17_16_23_20.yaml; do test -f $f && echo "está $f" || echo "FALTA $f"; done
