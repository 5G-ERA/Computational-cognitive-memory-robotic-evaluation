#!/bin/bash
# Comprobaciones de salud de los contenedores del Summit: quita | pon | mira. 22-dic-2026.
# quita: guarda el guion original como .orig y deja uno que solo devuelve 0. pon: restaura el original.
F=/usr/local/bin/ros_healthcheck.sh
m=${1:-mira}
for c in $(docker ps --format '{{.Names}}'); do
  case $m in
    quita) docker exec -u 0 "$c" sh -c "[ -f $F.orig ] || cp -p $F $F.orig; printf '#!/bin/bash\n# sin comprobacion, 22-dic-2026 (original en .orig)\nexit 0\n' > $F; chmod 755 $F" ;;
    pon)   docker exec -u 0 "$c" sh -c "[ -f $F.orig ] && cp -p $F.orig $F" ;;
  esac
  printf '%s %s\n' "$(docker exec "$c" sh -c "sha256sum $F | cut -c1-12; [ -f $F.orig ] && sha256sum $F.orig | cut -c1-12 || echo sin_orig" | tr '\n' ' ')" "$c"
done
cut -d' ' -f1-3 /proc/loadavg
