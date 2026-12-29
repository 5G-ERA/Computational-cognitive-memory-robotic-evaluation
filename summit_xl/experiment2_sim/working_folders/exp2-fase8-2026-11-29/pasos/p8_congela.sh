date '+%F %T %Z'
nice -n 15 $PY -B $RT/congela.py --acta $ACTA --acta-sha $SHA
echo "== rc de congela: $?"
test -e $RT/congelado.json && { stat -c '%A %s bytes %y %n' $RT/congelado.json; sha256sum $RT/congelado.json; } || echo 'NO HAY congelado.json'
