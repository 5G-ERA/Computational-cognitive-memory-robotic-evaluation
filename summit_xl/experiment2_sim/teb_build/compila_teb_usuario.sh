#!/bin/bash
# Compila TEB (teb_local_planner + costmap_converter + g2o si hace falta) en un workspace de USUARIO de gpuedge, sin sudo.
# 3-oct-2026. Plan v1 §4 F2, cambio 2.1 (l.326), T2.2 (l.341), L12 (l.212), PH-08.
#
# NO EJECUTADO. Bloqueado por:
#   PH-07  ventana de gpuedge (compilar compite con K3, la regresión y el G1 por la CPU);
#   PH-08  la versión de TEB que corre en el robot (etiqueta o commit) y la autorización de compilar desde fuente.
# Sin TEB_REF, COSTMAP_CONVERTER_REF y AUTORIZADO_PH07_PH08 se niega. Clona de GitHub (red de gpuedge): eso también lo
# cubre la autorización. Las URL y las ramas son las públicas conocidas de los paquetes; que la rama ROS 2 de cada uno
# compile en Humble con estas dependencias NO está comprobado (K 11 del plan: no hay candidato apt).
#
#   TEB_REF=<etiqueta|commit> COSTMAP_CONVERTER_REF=<…> [LIBG2O_REF=<…>] AUTORIZADO_PH07_PH08=si \
#     bash compila_teb_usuario.sh
set -euo pipefail
: "${TEB_REF:?PH-08: falta la etiqueta o commit de teb_local_planner que corre en el robot}"
: "${COSTMAP_CONVERTER_REF:?PH-08: falta la etiqueta o commit de costmap_converter}"
[ "${AUTORIZADO_PH07_PH08:-}" = "si" ] || { echo "se niega: PH-07 y PH-08 no autorizados (AUTORIZADO_PH07_PH08=si)" >&2; exit 3; }
[ "$(id -u)" != 0 ] || { echo "se niega: no se compila como root (L12: nada de sudo)" >&2; exit 3; }
WS=/home/ros/summit_sim2d_v2/teb_ws
[ ! -e "$WS/install" ] || { echo "se niega: $WS/install ya existe; no se pisa una compilación anterior" >&2; exit 3; }
mkdir -p "$WS/src"; cd "$WS/src"
set +u; source /opt/ros/humble/setup.bash; set -u

git clone https://github.com/rst-tu-dortmund/teb_local_planner.git
git -C teb_local_planner checkout --detach "$TEB_REF"
git clone https://github.com/rst-tu-dortmund/costmap_converter.git
git -C costmap_converter checkout --detach "$COSTMAP_CONVERTER_REF"
# g2o: si no lo da ROS (ros-humble-libg2o), desde fuente en el mismo workspace.
if ! ros2 pkg prefix libg2o >/dev/null 2>&1; then
  : "${LIBG2O_REF:?PH-08: libg2o no está instalado y falta LIBG2O_REF para compilarlo}"
  git clone https://github.com/ros2-gbp/libg2o-release.git libg2o
  git -C libg2o checkout --detach "$LIBG2O_REF"
fi

cd "$WS"
# Una sola tarea y prioridad baja: la máquina la comparten el banco v1, K3 y el G1 (LM12).
MAKEFLAGS=-j2 nice -n 19 colcon build --parallel-workers 1 --packages-up-to teb_local_planner \
  --cmake-args -DCMAKE_BUILD_TYPE=Release 2>&1 | tee "$WS/compilacion_$(date +%Y%m%d_%H%M%S).log"

# T2.2: la versión compilada, para compararla con la del robot (no hay dpkg que mirar).
{ for p in src/*/; do echo "$(basename "$p") $(git -C "$p" rev-parse HEAD) $(git -C "$p" describe --tags --always 2>/dev/null)"; done; } \
  | tee "$WS/versiones.txt"
sha256sum "$WS/versiones.txt"
echo "listo: source $WS/install/setup.bash y pon teb_ws=$WS/install en ph_v2.json (PH-08)"
