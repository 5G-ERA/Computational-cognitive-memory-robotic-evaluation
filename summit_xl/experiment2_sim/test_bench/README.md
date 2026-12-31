# The bench of the simulated Summit XL test (10 December 2026)

The simulator and bench that ran the test of release v1.1 on new simulated
crossings, copied byte for byte from the GPU workstation (gpuedge) on 29 December
2026. [`MANIFEST.json`](MANIFEST.json) gives the SHA-256 and the origin of each of
the 2,269 files. Comments are mostly in Spanish.

**This copy has not been run from the repository.**

- [`pvg_1/`](pvg_1/): one of the four benches on gpuedge (`pvg_1` to `pvg_4`).
  `sim2d.py` is the simulator named in the declaration (SHA-256 `c894a18c…`);
  `banco.sh` starts it with Nav2 for one trial. The four benches differ only in
  five launch scripts and the DDS file, which carry the bench name and the
  network domain number. The A6000 ran the same bench under other names (`pva_…`).
- [`pv_guiones/`](pv_guiones/): the launch scripts, the candidate parameters
  (`params/A1.yaml`, checked against `params/MANIFIESTO.json` before each trial)
  and the trial plan `plan_PA11.json`. Added on 31 December 2026: the trial
  lists (`listas/`, 2,045 files), the batches (`lotes/`, 83 files, one line per
  job, read by `bucle_rc.py` and `analiza_pa.sh`) and the per-bench queues that
  `bucle_rc.py` wrote (`colas/`, 76 files), copied with `rsync -a`.

Not copied: run outputs (records, traces, logs), the per-trial files
`params/ns_*.yaml` that `banco.sh` writes for each trial, and the bench's unused
folder `no_usado/`.

To run the test you also need what is not in this repository:

- ROS 2 Humble with Nav2, as on gpuedge. `banco.sh` also sources
  `~/summit_sim2d_v2/teb_ws/install/setup.bash`, a workspace on gpuedge with the
  TEB local planner. The test's parameters select DWB, and `banco.sh` carries on
  if that workspace is missing, so the test should not need it; that was not
  tried. Its build is in [`../teb_build/`](../teb_build/README.md).

The evaluation
(`../working_folders/exp2-prueba-v11-summit-sim-2026-12-10/guiones/evalua_pa.py`)
reads the frozen release v1.1 and calibration S1 from
`R3 + "/tandas/congeladas/"`, an absolute path to the original working folder.
In this repository they are in
[`g1/experiment2/working_folders/exp2-g1-ronda3-2026-12-03/maquinaria/tandas/congeladas/`](../../../g1/experiment2/working_folders/exp2-g1-ronda3-2026-12-03/maquinaria/tandas/congeladas/),
copied unopened.
