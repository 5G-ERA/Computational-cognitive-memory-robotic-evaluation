echo "SHA (del vault): $SHA"
sha256sum $ACTA
test "$(sha256sum $ACTA | cut -c1-64)" = "$SHA" && echo 'el acta de gpuedge ES la del vault' || { echo 'PARA: el acta no es la del vault'; exit 9; }
chmod a-w $ACTA $A/actas/MAPAS_ETIQUETA.json
stat -c '%A %n' $ACTA $A/actas/MAPAS_ETIQUETA.json
