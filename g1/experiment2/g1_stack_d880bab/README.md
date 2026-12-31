# The G1 stack at commit d880bab

This folder holds the files of the G1 navigation stack that the G1 runs of
Experiment 2 import and open. They are taken from commit
`d880bab0e8d7d0bf6d0535e7748ceb010c5b6024` (18 November 2026, "Twin battery:
biased-reading and never-visible lane cases"), on the branch
`ccm/pila-comun-parada` of the stack's repository on the GPU workstation. The
folders are laid out as in that repository.

The runtime checks this commit. The stack writes the commit of the folder it
runs from into each run record. The twin runtime then marks any run whose
commit is not `d880bab` as an integrity failure: see line 359 of
[`fase13c_g1sim.py`](../working_folders/exp2-g1-ronda3-2026-12-03/maquinaria/runtime/despliegue_r3/fase13c_g1sim.py).

The commit is not on GitHub. The files were exported with `git archive` on
31 December 2026, and each file's git blob id was checked against the commit.

## How the 33 files were chosen

- **The modules the runs import, 16 in all.** The imports were followed from
  four starting points: `src/g1_goto.py` (the physical G1),
  `src/g1_sim_adapter.py` (the twin), `src/perception_server.py` and
  `tools/semaforo_robot.py`.
- **The two launchers,** `tools/pila_comun.sh` and `tools/pila_parada.sh`.
- **Thirteen data and configuration files.** These are the configuration, map
  and data files that those modules name and that exist at the commit:
  - in `config/`: `pila_comun_g1.env` and three JSON files;
  - in `data/`: four files;
  - in `sim/`: three maps and waypoint files;
  - `summit/ref_map_g1.json`;
  - `dataset/objetos_vistos.json`.
- **The two requirements files.**

29 of the 33 files were already in this repository, with the same bytes, in
other folders. Four are new here:

- `sim/emulador_deteccion.py`;
- `tools/semaforo_robot.py`;
- `config/canal_suelo_CANDIDATA.json`;
- `config/emulador_atlas_CANDIDATA.json`.

`config/pila_comun_g1.env` sets the stack's switches, the same for every
condition. With it, the META reasoner, the choice of door variant, the
automatic escape and retreat and the aggressive mode are all off.

## Not copied

- **The rest of the stack's repository.** At that commit it holds 23,952 files,
  782 MB in all. Left out:
  - The recordings under `dataset/`.
  - Calibrations, crash dumps, logs and analyses.
  - The Summit XL tools.
  - The Isaac Sim scripts and the documentation.
- **`dataset/map_full.json`.** The stack reads it only when `G1_REFMAP=g1`. The
  env file does not set that variable, and by default the stack reads
  `summit/ref_map_g1.json`. The same file is in this repository as
  [`first_design/dataset/map_full.json`](../../../first_design/dataset/map_full.json).
- **The rest of `meta-reasoner-2.0/`.** Only the module that
  `src/g1_meta2_bridge.py` imports is here, and the env file sets `G1_META2=0`.
  The whole folder is in
  [`first_design/meta-reasoner-2.0/`](../../../first_design/meta-reasoner-2.0/).
- **Files the stack reads only if they exist, and which the commit does not
  hold:**
  - `assist_memory.json`;
  - `config/capa_colornear_CANDIDATA.json`, which is read only with
    `G1_SIM_COLORNEAR=1`;
  - `sim/nav_map_sim.json`, which is used only by a synthetic scenario of the
    twin adapter.
- **Files the stack writes:** the run records under `dataset/`,
  `dataset/runs_stats.csv`, `dataset/map_loaded.json`, `appsniff.log`,
  `appsniff.json` and crash dumps.
- **The detection model weights:** `yolo11x.pt` for `src/perception_server.py`,
  and `yolov8m.pt` and `yolov8s.pt` for `src/g1_nav_v2.py`. They are not in
  the commit, and where they came from on the workstation was not checked.

## To run from here

**Uncertain:** the stack has not been run from this folder.

- **Python packages.** The stack ran in a Python virtual environment on the
  workstation. The packages are listed in `requirements.txt` and
  `requirements-perception.txt`.
- **The integrity check.** A run from this folder records the commit of this
  repository, not `d880bab`. The twin runtime would therefore mark the run as an
  integrity failure; that check was not changed here.
- **The alignment cut.** `tools/pila_parada.sh` calls
  `~/exp2_g1_enganche/corte_alineado_g1.py`. That script has the same bytes as
  [`corte_alineado_g1_v04.py`](../../../summit_xl/experiment2_sim/working_folders/summit-sim-c123-2026-10-03/sesion_2026-11-17/herramientas/corte_alineado_g1_v04.py)
  in this repository.
- **`src/g1_goto.py`** here is the same file as
  [`../working_folders/exp2-g1-real-llm-2026-12-18/pila/d880bab/src/g1_goto.py`](../working_folders/exp2-g1-real-llm-2026-12-18/pila/d880bab/src/g1_goto.py).
  The sessions on the physical G1 ran it with a patch for the models, which is
  in that folder's `pila/`.
