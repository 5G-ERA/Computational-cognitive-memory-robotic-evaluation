grep -v '^#' $A/actas/DESPLIEGUE_A6000.txt | grep -i -E 'reserva|sellad|D4_|/d4/|registro_aperturas|privado|vistas/|datos/' | sed 's/^[0-9a-f]\{64\}  //' | cut -c1-200
echo '== recuento por carpeta de primer nivel bajo prep_20261124_ajuste y bajo la recogida'
grep -v '^#' $A/actas/DESPLIEGUE_A6000.txt | sed 's/^enlace  //; s/ -> .*//; s/^[0-9a-f]\{64\}  //' | awk -F/ '{print $1"/"$2}' | sort | uniq -c | sort -rn | head -40
