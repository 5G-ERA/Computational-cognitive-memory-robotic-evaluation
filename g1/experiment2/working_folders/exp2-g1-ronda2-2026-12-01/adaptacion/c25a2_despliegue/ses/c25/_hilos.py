"""Un hilo de BLAS/OpenMP: con varios, el GP tardó 10 min y ocupó 8 núcleos del Mac (medido 25-nov); con uno, 14 s.
Se importa ANTES que numpy en cada guion de entrada."""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
