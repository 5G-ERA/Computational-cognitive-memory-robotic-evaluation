# First design, August–September 2026

C1–C4 on the Unitree G1 and its Isaac Sim digital twin (paper draft V5.8,
Supplementary Note 8). It is kept as written, for the audit trail: **its
numbers are not results of Experiment 2 as reported in the paper**, and the
frozen confirmatory C1–C4 evaluation it describes was never run. The
[main README](../README.md#earlier-design-augustseptember-2026-c1c4-on-the-g1-and-its-twin)
describes it.

Everything here moved from the repository root on 30 December 2026, so that
the root holds Experiment 2. No file changed, except one link in
`sim/README.md` that points back to `docs/`. What these files, including
`REPRODUCIBILITY.md` and the SHA256 manifest, call the repository root is now
this folder: run their commands from here.

```bash
sh reproducibility/verifica.sh           # integrity: 213-entry SHA256 manifest
python3 analysis/test_dcc_omega.py       # 5 negative controls of the scoring machinery
TZ=UTC G1_DCC_MAN=$PWD/tasks/manifiestos/campana_dcc_v2.txt python3 analysis/nivel_run.py
```

Run the rescoring in UTC, as the CI does: on a machine in another time zone,
`nivel_run.py` stops with "no median for empty data" (seen on 30 December 2026).
