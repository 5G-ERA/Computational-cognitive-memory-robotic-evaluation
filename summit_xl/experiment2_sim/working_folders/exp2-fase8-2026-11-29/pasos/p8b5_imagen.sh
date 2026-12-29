ssh -n $AX "docker image inspect --format '{{.Id}}' sha256:c9743d108f78d4b41d87de9c2cfd324097e5d3f5cf8511fe50776cd0fb499301"
echo "== rc de inspect: $?"
ssh -n $AX "docker run --rm --network none sha256:c9743d108f78d4b41d87de9c2cfd324097e5d3f5cf8511fe50776cd0fb499301 \
    sha256sum /usr/bin/python3.10 /opt/ros/humble/setup.bash /home/ros/summit_sim2d_v2/teb_ws/install/setup.bash"
echo "== rc de docker run: $?"
echo '== las líneas «# fuera» de la lista'
grep '^# fuera' $A/actas/DESPLIEGUE_A6000.txt
