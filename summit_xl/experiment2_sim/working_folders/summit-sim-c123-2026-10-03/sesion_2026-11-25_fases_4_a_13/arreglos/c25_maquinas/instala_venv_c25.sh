#!/bin/bash
# O-6 / D-RT2 · venv de C2.5 en las máquinas del banco, con las MISMAS versiones que c25/.venv del Mac · 25-nov-2026.
# NO SE HA EJECUTADO. Se lanza cuando la recogida suelte las máquinas (tablón: ~17:34), apuntado en el tablón, y no
# carga nada más que pip unos minutos. No toca B1, ni la recogida, ni el python del sistema.
#
# Versiones del Mac [M, `pip freeze` de c25/.venv, 25-nov 15:5x]: numpy 1.26.4 · scipy 1.13.1 · scikit-learn 1.5.2 ·
# joblib 1.4.2 · threadpoolctl 3.8.0 (Python 3.11.15). En las máquinas el python es 3.10 (gpuedge 3.10.12 [M por la pieza
# runtime]; el contenedor de la A6000, Humble sobre Ubuntu 22.04 → 3.10 [H]). Esas cinco versiones tienen ruedas cp310
# manylinux x86_64 [H: no comprobado contra PyPI hoy]; el joblib de sklearn no depende de la versión menor de Python, sí
# de las de sklearn y numpy [H] → lo decide comprueba_c25.py (40 probabilidades a 1e-9 contra el Mac).
#
# --system-site-packages: planta_ros.py necesita rclpy y los mensajes de /opt/ros/humble (PYTHONPATH de setup.bash) y,
# del venv, numpy 1.26.4 y sklearn. El numpy del venv tapa al del sistema (1.21.5); que el resto de Humble funcione con
# 1.26.4 es [H] y lo comprueba el paso 3.
#
# Uso:  en gpuedge (anfitrión)          bash instala_venv_c25.sh ~/summit_sesiones/prep_20261124_ajuste
#       en la A6000, DENTRO del contenedor (el venv tiene que crearse con el python del contenedor y en la ruta montada):
#         docker run --rm --user $(id -u):$(id -g) -e HOME=/tmp/h -v ~/summit_banco_a6:/tmp/h/summit_sesiones \
#           summit-banco:humble-20261014 bash /tmp/h/summit_sesiones/prep_20261124_ajuste/c25_maquinas/instala_venv_c25.sh \
#           /tmp/h/summit_sesiones/prep_20261124_ajuste
#       (antes: copiar arreglos/c25_maquinas/ a $A/c25_maquinas/ y c25/, comun/, llm/, d4/ y runtime/ → $A/c25, $A/comun,
#        $A/llm, $A/d4, $A/rt_runtime; ver HUMO_RUNTIME.md P0)
set -eu
A=${1:?carpeta prep_20261124_ajuste}
V=$A/venv_c25
PY=$(command -v python3.11 || command -v python3)
echo "== $(date '+%F %T %Z') · $(hostname) · python $($PY -V 2>&1) · destino $V"
[ -e "$V" ] && { echo "ya existe $V: no se toca (bórralo a mano si hay que rehacerlo)"; exit 2; }
# 1 · venv (si falta ensurepip: sudo apt install python3.10-venv lo decide Adrián; alternativa sin sudo: ruedas con --target)
$PY -m venv --system-site-packages "$V" || { echo "sin venv/ensurepip en este python: PARA y pregúntale a Adrián"; exit 3; }
# 2 · paquetes, sólo ruedas binarias y versiones fijas (sin red en el contenedor: --no-index --find-links $A/ruedas_c25,
#     con las ruedas bajadas antes en el anfitrión con «pip download --only-binary=:all: --python-version 3.10
#     --platform manylinux2014_x86_64 -d $A/ruedas_c25 <las cinco>»)
"$V/bin/python" -m pip install --no-cache-dir --only-binary=:all: ${PIP_OFFLINE:+--no-index --find-links $A/ruedas_c25} \
    numpy==1.26.4 scipy==1.13.1 scikit-learn==1.5.2 joblib==1.4.2 threadpoolctl==3.8.0
# 3 · ¿convive con ROS 2 Humble?
set +u; source /opt/ros/humble/setup.bash; set -u
"$V/bin/python" -c "import rclpy, nav2_msgs.action, geometry_msgs.msg, numpy, sklearn; print('ros+venv ok · numpy', numpy.__version__, '· sklearn', sklearn.__version__)"
# 4 · ¿da lo mismo que el Mac? (congelado y filas SINTÉTICOS)
OMP_NUM_THREADS=1 "$V/bin/python" $A/c25_maquinas/comprueba_c25.py --c25 $A/c25
echo "== listo $(date '+%F %T %Z')"
