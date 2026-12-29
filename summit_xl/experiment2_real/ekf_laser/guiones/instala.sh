#!/bin/bash
# INSTALA EN SOMBRA la odometria por laser + EKF en el Summit XL.
# Sombra = el contenedor nuevo publica /robot/laser_odom y /robot/odometry/filtered y NADA de TF.
# No toca mobile-base (el controlador), ni nav-loc, ni sensors, ni data-process.
#   bash instala.sh            -> dice lo que haria
#   bash instala.sh --hazlo    -> lo hace
. "$(dirname "$0")/comun.sh"
en_robot
IMG="$(imagen_ekf)"; [ -n "$IMG" ] || muere "no saco IMAGE_EKF de images.env"
di "kit: $KIT | imagen: $IMG | estado actual del perfil: $(estado_ekf)"

# 0. comprobaciones que no cambian nada
docker image inspect "$IMG" >/dev/null 2>&1 || muere "la imagen $IMG no esta en este disco (docker images | grep ekf)"
TAR="$KIT/binario/rf2o_install_humble_x86_64.tar.gz"
[ -r "$TAR" ] || muere "falta $TAR"
SUMA_OK=e07d6b8d33c164cdb3af6477ba64951fda354f160ce539df9712c3bc96b201dc
[ "$(sha256sum "$TAR" | cut -d' ' -f1)" = "$SUMA_OK" ] || muere "la suma del tar de rf2o no coincide con la del informe"
for f in config/ekf_laser.yaml config/rf2o.yaml config/arranca.sh compose/compose.yaml compose/ekf-laser.yaml compose/ekf-laser.env; do
  [ -r "$KIT/$f" ] || muere "falta $KIT/$f"
done
grep -q "publish_tf: false" "$KIT/config/ekf_laser.yaml" || muere "ekf_laser.yaml no esta en sombra (publish_tf: false)"
if [ "$(estado_ekf)" = activo ]; then muere "el perfil esta ACTIVO: para reinstalar, antes quita.sh --hazlo"; fi

# 1. ficheros (nada fuera de estas dos carpetas nuevas)
haz mkdir -p "$CFG" "$PERFIL"
haz cp "$KIT/config/ekf_laser.yaml" "$KIT/config/rf2o.yaml" "$KIT/config/arranca.sh" "$CFG/"
haz tar xzf "$TAR" -C "$CFG"
haz cp "$KIT/compose/compose.yaml" "$KIT/compose/ekf-laser.yaml" "$PERFIL/"
if [ ! -f "$PERFIL/ekf-laser.env" ] || [ $HAZLO = 1 ]; then haz cp "$KIT/compose/ekf-laser.env" "$PERFIL/"; fi

# 2. la imagen sirve? (contenedor de usar y tirar, SIN red: no aparece en ROS)
PRUEBA='source /opt/ros/${ROS_DISTRO:-humble}/setup.bash
E=/opt/ros/${ROS_DISTRO:-humble}/lib/robot_localization/ekf_node
N=/ekf_laser/rf2o_install/rf2o_laser_odometry/lib/rf2o_laser_odometry/rf2o_laser_odometry_node
[ -x "$E" ] || { echo "NO: la imagen no trae robot_localization (ekf_node)"; exit 10; }
[ -x "$N" ] || { echo "NO: no esta el binario de rf2o montado"; exit 11; }
if ldd -r "$N" 2>&1 | grep -E "not found|undefined symbol"; then echo "NO: rf2o no enlaza con el Humble de esta imagen"; exit 12; fi
if ldd -r "$E" 2>&1 | grep -E "not found|undefined symbol"; then echo "NO: ekf_node no enlaza"; exit 13; fi
if grep -q -a stamped_control /opt/ros/humble/lib/librl_lib.so /opt/ros/humble/lib/libros_filter*.so /opt/ros/humble/lib/robot_localization/ekf_node 2>/dev/null; then echo "OK control: esta version entiende stamped_control"; else echo "AVISO: esta version de robot_localization NO nombra stamped_control: lo ordenado (TwistStamped) no entraria como control y el filtro iria solo con laser e IMU. Decirselo a Adrian ANTES de activar."; fi
echo "OK imagen: ekf_node y rf2o enlazan. rclcpp $(grep -o "<version>[^<]*" /opt/ros/humble/share/rclcpp/package.xml), robot_localization $(grep -o "<version>[^<]*" /opt/ros/humble/share/robot_localization/package.xml)"'
if [ $HAZLO = 1 ]; then
  di "+ comprobacion de la imagen (docker run --rm --network none)"
  docker run --rm --network none --cpus 0.5 --entrypoint /bin/bash -v "$CFG":/ekf_laser:ro "$IMG" -c "$PRUEBA" \
    || muere "la imagen no pasa la comprobacion: NO se arranca nada. Ver PLAN.md, riesgos R1 y R6, y binario/MONTAJE.txt"
else
  di "(en seco) docker run --rm --network none ... comprobacion de ekf_node y del enlazado de rf2o"
fi

# 3. el compose se deja validar?
if [ $HAZLO = 1 ]; then ( cd "$PERFIL" && docker compose config -q ) || muere "docker compose config falla en $PERFIL"; fi

# 4. arranque en SOMBRA
haz sed -i 's/^EKF_PUBLISH_TF=.*/EKF_PUBLISH_TF=false/; s/^EKF_RESTART=.*/EKF_RESTART=no/' "$PERFIL/ekf-laser.env"
if [ $HAZLO = 1 ]; then ( cd "$PERFIL" && docker compose up -d ) || muere "no arranca el perfil"; sleep 8; docker logs --tail 12 ekf-laser-ekf-laser-1 2>&1 | cut -c1-220
else di "(en seco) cd $PERFIL && docker compose up -d"; fi
di "hecho. Estado: $(estado_ekf). Siguiente: bash mira.sh ; pruebas P1 y P2 del PLAN en sombra."
