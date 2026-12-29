stat -c '%A %n' $V/*.tar $V/*.tar.sha256-manifiesto $V   # -r--r--r-- los dos; dr-xr-xr-x la carpeta
sha256sum $V/*.tar $V/*.tar.sha256-manifiesto            # el tar d8086dfb…2c36, el manifiesto f4af5b7e…46d6ba
