chmod u+w $V                      # SÓLO la carpeta de destino; se dice la hora
# scp -p desde el Mac de los dos ficheros a $V/ (lo lanza Adrián, o quien él diga, con su sí)
chmod a-w $V/*.tar $V/*.tar.sha256-manifiesto; chmod a-w $V
sha256sum $V/*.tar $V/*.tar.sha256-manifiesto   # = los del Mac; el del tar, d8086dfb…2c36
