date '+%F %T %Z'
echo '== antes, en la A6000'
ssh -n $AX "test -e ~/summit_banco_a6/prep_20261124_ajuste/d4 && { echo 'EXISTE d4/ en la A6000:'; ls -la ~/summit_banco_a6/prep_20261124_ajuste/d4 | head; } || echo 'no existe d4/ en la A6000'"
echo '== el lector de gpuedge'
sha256sum $A/d4/lector_d4.py
test "$(sha256sum $A/d4/lector_d4.py | cut -c1-64)" = f74defbb980837b4f4882feaeb0a8eafe7b527c44211b5e02a7fcf6b15f48843 || { echo 'PARA: el lector de gpuedge no es el revisado'; exit 9; }
ssh -n $AX "mkdir ~/summit_banco_a6/prep_20261124_ajuste/d4"; echo "== rc de mkdir: $?"
scp -p $A/d4/lector_d4.py $AX:summit_banco_a6/prep_20261124_ajuste/d4/lector_d4.py; echo "== rc de scp: $?"
ssh -n $AX "chmod a-w ~/summit_banco_a6/prep_20261124_ajuste/d4/lector_d4.py; sha256sum ~/summit_banco_a6/prep_20261124_ajuste/d4/lector_d4.py; ls -la ~/summit_banco_a6/prep_20261124_ajuste/d4"
date '+%F %T %Z'
