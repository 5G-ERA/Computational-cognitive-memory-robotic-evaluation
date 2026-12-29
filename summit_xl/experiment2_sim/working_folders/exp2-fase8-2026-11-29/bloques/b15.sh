nice -n 15 $PY -B $RT/despliega_a6000.py lista --acta $ACTA --acta-sha $SHA --salida $A/actas/DESPLIEGUE_A6000.txt
DSHA=$(sha256sum $A/actas/DESPLIEGUE_A6000.txt | cut -c1-64); echo $DSHA           # Adrián lo apunta
grep -v '^#' $A/actas/DESPLIEGUE_A6000.txt | sed 's/^enlace  //; s/ -> .*//; s/^[0-9a-f]\{64\}  //' > /tmp/despliegue_rutas.txt
rsync -a --files-from=/tmp/despliegue_rutas.txt /home/ros/summit_sesiones/ $AX:summit_banco_a6/
scp -p $A/actas/DESPLIEGUE_A6000.txt $RT/despliega_a6000.py $AX:summit_banco_a6/prep_20261124_ajuste/actas/
sha256sum $RT/despliega_a6000.py; ssh -n $AX "sha256sum ~/summit_banco_a6/prep_20261124_ajuste/actas/despliega_a6000.py"   # los dos iguales
ssh -n $AX "cd ~/summit_banco_a6/prep_20261124_ajuste && $PA -I -B actas/despliega_a6000.py comprueba \
    --lista actas/DESPLIEGUE_A6000.txt --lista-sha $DSHA"                            # rc 0: todo casa
ssh -n $AX "docker image inspect --format '{{.Id}}' sha256:c9743d108f78d4b41d87de9c2cfd324097e5d3f5cf8511fe50776cd0fb499301"
ssh -n $AX "docker run --rm --network none sha256:c9743d108f78d4b41d87de9c2cfd324097e5d3f5cf8511fe50776cd0fb499301 \
    sha256sum /usr/bin/python3.10 /opt/ros/humble/setup.bash /home/ros/summit_sim2d_v2/teb_ws/install/setup.bash"
