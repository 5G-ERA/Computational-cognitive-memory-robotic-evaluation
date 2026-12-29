# en gpuedge: cerrar lo copiado (recursivo) y la carpeta abierta, y decir la hora
chmod -R a-w $V/c2c3_mantle
chmod a-w $V; date
find $V/c2c3_mantle -writable | wc -l                                             # 0 (sólo cuenta)
test -w $V && echo "ESCRIBIBLE: $V"                                               # nada
