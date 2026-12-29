#!/bin/bash
# sombra_robot.sh DE MENTIRA: `trae --lote L` copia el registro de palo del «robot» a la carpeta de la sesión.
[ "$1" = trae ] || exit 0
mkdir -p "$SESION_RAIZ/$3" && cp -R "$ROBOT_DE_PALO/sombra/$3/." "$SESION_RAIZ/$3/" && echo "traído el lote $3 (de palo)"
