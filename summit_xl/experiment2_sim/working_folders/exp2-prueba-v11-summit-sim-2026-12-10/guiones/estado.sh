#!/bin/bash
# estado de las dos máquinas (sin desenlaces)
echo "gpuedge $(ssh -o ConnectTimeout=8 gpuedge 'python3 ~/summit_sesiones/20261210_prueba_v11/progreso.py ~/summit_sesiones/20261210_prueba_v11/bucle_PA11_a.out')"
echo "a6000   $(ssh -o ConnectTimeout=8 a6000-torre 'python3 ~/summit_banco_a6/20261210_prueba_v11/progreso.py ~/summit_banco_a6/20261210_prueba_v11/bucle_PA11_a.out')"
