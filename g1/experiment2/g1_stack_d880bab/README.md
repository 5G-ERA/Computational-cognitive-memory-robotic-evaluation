# The G1 stack at commit d880bab

This folder holds the files of the G1 navigation stack that the G1 runs of
Experiment 2 use. It has the code the runs start, the modules that code imports,
the launchers, and the data and configuration files the code names. Some of those
files are read only under switches that the twin runs did not set; they are listed
below. The files are taken from commit
`d880bab0e8d7d0bf6d0535e7748ceb010c5b6024` (18 November 2026, "Twin battery:
biased-reading and never-visible lane cases"), on the branch
`ccm/pila-comun-parada` of the stack's repository on the GPU workstation. Folders,
names and file modes are as in that repository.

The runtime checks this commit. The stack writes the commit of the folder it
runs from into each run record. The twin runtime then marks any run whose
commit is not `d880bab` as an integrity failure: see line 359 of
[`fase13c_g1sim.py`](../working_folders/exp2-g1-ronda3-2026-12-03/maquinaria/runtime/despliegue_r3/fase13c_g1sim.py).

The commit is not on GitHub. The files were exported with `git archive` on
31 December 2026, and each file's git blob id was checked against the commit.

## How the 37 files were chosen

- **The code the runs start, and the modules it imports: 16 in all.** The imports
  were followed from four starting points: `src/g1_goto.py` (the physical G1),
  `src/g1_sim_adapter.py` (the twin), `src/perception_server.py` and
  `tools/semaforo_robot.py`.
- **Five files in `tools/` that start or check the runs:**
  - `pila_comun.sh` and `pila_parada.sh`, the stack's launchers, which are
    sourced in a shell;
  - `arranca_percepcion.sh`, which starts the perception server;
  - `listo.py`, the chain check that the sessions on the physical G1 run before
    each run, and `captura_gemelo.py`, which it imports.
- **Thirteen data and configuration files** that the modules name and that exist
  at the commit:
  - in `config/`: `pila_comun_g1.env` and three JSON files;
  - in `data/`: four files;
  - in `sim/`: two maps and a waypoint file;
  - `summit/ref_map_g1.json`;
  - `dataset/objetos_vistos.json`.
- **Three package lists:** `requirements.txt` and `requirements-perception.txt`,
  which give no versions, and `reproducibility/requirements-frozen.txt`.

Some of these files are read only under a switch or a scenario. The twin runs set
none of these:

| File | Read only |
|:---|:---|
| `sim/emulador_deteccion.py`, `dataset/objetos_vistos.json` | with `G1_SIM_PERC=1` |
| `config/emulador_atlas_CANDIDATA.json` | with `G1_EMU_V2=1` |
| `config/canal_suelo_CANDIDATA.json` | with `G1_SIM_SUELO` set |
| `config/config_meta2_g1door.json` | with the META reasoner on |
| `tools/detecta_carril.py` | with `PARADA_REF=cintas` |
| `sim/ref_map_room.json`, `sim/waypoints_sim.json` | in the twin adapter's room scenario; the default is the lab |
| `data/reloc_cloud.json` | never: a diagnostic command (`cloudgrab`) writes it, and no module reads it |

32 of the 37 files were already in this repository, with the same bytes, in
other folders. Five are new here:

- `sim/emulador_deteccion.py`;
- `tools/semaforo_robot.py`;
- `tools/listo.py`;
- `config/canal_suelo_CANDIDATA.json`;
- `config/emulador_atlas_CANDIDATA.json`.

`config/pila_comun_g1.env` sets the stack's switches. With it, the META
reasoner, the choice of door variant, the automatic escape and retreat and the
aggressive mode are all off. It turns the door routine on (`G1_DOOR_ENGAGE=1`);
the twin runs turned it off (next section).

## Which launcher started which runs

- **The twin runs.** The runtime starts each crossing with `humo_travesia.sh`
  and `HUMO_ENGAGE=0` (lines 274–278 of `fase13c_g1sim.py`). That script loads
  `config/pila_comun_g1.env` and then changes it:
  - it turns the door routine off (`G1_DOOR_ENGAGE=0`) and unsets `G1_PERC`;
  - it sets `G1_DOOR_HOLD_S=2.0`, `G1_DOOR_HOLD_REF=map`, `G1_VCAP=0.30`,
    `G1_NOGATE=1` and `G1_ENV=sim`, and the run's set-up and label
    (`G1_SETUP`, `G1_ARM`);
  - it runs the stack with the system Python, `/usr/bin/python3`.

  The round-3 code record (`ACTA_R3.json`) gives the SHA-256 of
  `humo_travesia.sh` and `humo_gemelo.py`. The files with those bytes are in
  [`despliegue_p30/g1/`](../working_folders/exp2-g1sim-prueba30-2026-12-15/despliegue_p30/g1/);
  `despliegue_r3/g1/`, next to the runtime, does not have them.
- **The sessions on the physical G1 with the models.** They ran through
  [`g1_paso.sh`](../working_folders/exp2-g1-real-llm-2026-12-18/pila/g1_paso.sh).
  It stops unless the stack folder is a git checkout at `d880bab` with `src/`,
  `config/` and `tools/` unchanged, and unless the patched runner
  `src_decide/g1_goto.py` has its approved SHA-256. Before a run it takes the
  app's command channel with `~/exp2_g1_enganche/engancha_canal.py` and runs
  `tools/listo.py`.
- **`tools/pila_comun.sh` and `tools/pila_parada.sh`** are the stack's own
  launchers, sourced in a shell on the workstation. `pila_parada.sh` adds a hold
  at the pre-entry point: see its header.

## Not copied

- **The rest of the stack's repository.** At that commit it holds 23,952 files
  and 782,094,129 bytes (counted with `git ls-tree -r -l` on 31 December 2026).
  Left out:
  - the recordings under `dataset/`, and the `state/`, `tasks/`, `archive/` and
    `attic/` folders;
  - calibrations, crash dumps, logs (`goto.log` among them) and analyses;
  - the other modules in `src/` and launchers in `tools/`, which these runs do not
    import or start;
  - other configuration files that only switches the env file leaves off would
    select, such as `config/capa_colornear_rclamp03.json` and three other META
    reasoner configurations;
  - the Summit XL tools and maps;
  - the commit's own copy of the Gazebo twin: `sim/g1_sim_pkg/`,
    `sim/Dockerfile`, `sim/docker-compose.yml`, `sim/setup_g1.sh`,
    `sim/regen_g1_nav.sh` and `sim/g1_nav.urdf`. The twin ran from the workspace
    in [`../gpuedge/g1_ws/`](../gpuedge/g1_ws/) instead. Its two setup scripts
    and its navigation URDF are the same files as those at the commit. Its
    `g1_sim/urdf/g1_base.urdf` is not the same as the commit's
    `sim/g1_sim_pkg/urdf/g1_base.urdf`; the twin loads that box model only when
    `G1_SIM_MODEL` is set to something other than `full`, its default;
  - the Isaac Sim scripts and the documentation.
- **`dataset/map_full.json`.** The stack reads it with `G1_REFMAP=g1`, or when
  `summit/ref_map_g1.json` cannot be read. The env file does not set that
  variable, and by default the stack reads `summit/ref_map_g1.json`. The same
  file is in this repository as
  [`first_design/dataset/map_full.json`](../../../first_design/dataset/map_full.json).
- **The rest of `meta-reasoner-2.0/`.** Only the module that
  `src/g1_meta2_bridge.py` imports is here, and the env file sets `G1_META2=0`.
  The whole folder is in
  [`first_design/meta-reasoner-2.0/`](../../../first_design/meta-reasoner-2.0/).
- **Files the stack reads only if they exist, and which the commit does not
  hold:**
  - `assist_memory.json`;
  - `config/capa_colornear_CANDIDATA.json` and `config/nav_map.json`, read only
    with `G1_SIM_COLORNEAR=1`;
  - `sim/nav_map_sim.json`, used only by a synthetic scenario of the twin
    adapter.
- **Files the runs write:**
  - `goto.log`, which every run appends to;
  - the run records under `dataset/`, and `dataset/runs_stats.csv`;
  - `assist_memory.json`, after a human assist;
  - the launchers' marks file under `tasks/`;
  - the twin adapter's scene log in `/tmp`;
  - the semaphore file `~/.g1_semaforo.json`.

  Diagnostic commands also write `appsniff.log`, `appsniff.json`,
  `dataset/map_loaded.json`, `dataset/map_full.json`, `data/reloc_cloud.json`
  and crash dumps.
- **The perception models.** The perception server loads `yolo11x.pt` and two
  models from the Hugging Face Hub, by name and without a fixed revision:
  `depth-anything/Depth-Anything-V2-Metric-Indoor-Large-hf` and
  `nvidia/segformer-b2-finetuned-ade-512-512`. `yolo11x.pt` is not in the
  commit, and where it came from on the workstation was not checked. The twin
  runs load no model: they unset `G1_PERC`, and the twin adapter sets
  `G1_NOVIS=1`. `yolov8m.pt`, `yolov8s.pt` and MiDaS are loaded only by the
  vision commands of `src/g1_nav_v2.py`, which the runs do not start.

## To run from here

**Uncertain:** the stack has not been run from this folder.

- **Python.**
  - The twin runs used the system Python 3.10.12 (`/usr/bin/python3`), as the
    notes of `humo_travesia.sh` say.
  - `tools/arranca_percepcion.sh` starts the perception server with
    `/usr/bin/python3.10` and the site-packages of the workstation's virtual
    environment `~/g1env`.
  - `requirements.txt` and `requirements-perception.txt` give no versions;
    torch and torchvision are installed first, as `requirements-perception.txt`
    explains.
  - `reproducibility/requirements-frozen.txt` is the only list at the commit
    with versions. It is a `pip freeze` of the machine that produced the first
    design's campaigns (see
    [`first_design/REPRODUCIBILITY.md`](../../../first_design/REPRODUCIBILITY.md)),
    and it does not list torch, ultralytics or transformers.
  - The versions in `~/g1env` were not recorded.
- **Fixed paths.** The launchers start by changing into the workstation's
  worktrees, and stop if the folder is missing: `pila_comun.sh` into
  `~/Documents/g1_pila_comun`, `pila_parada.sh` into `~/Documents/g1_pila_parada`.
  `pila_parada.sh` writes its marks to `~/Documents/g1_pila_comun/tasks/` and its
  cuts to `~/exp2_g1_enganche/cortes_<day>`. `arranca_percepcion.sh` changes
  into `~/Documents/G1_UNITREE_ROBOT_META_REASONING`. To run this copy, edit
  those lines. `semaforo_robot.py` reads `/proc`, so it runs only on Linux.
- **The integrity checks.** Before it scores a crossing, the twin runtime checks
  three things in the run record (lines 351–362 of `fase13c_g1sim.py`):
  - the door routine was off (`G1_DOOR_ENGAGE=0`);
  - the commit is `d880bab`;
  - the fingerprint of the stack's `G1_*` settings is `e035316e7071`.

  The settings of `humo_travesia.sh`, with the twin adapter's defaults, give
  that fingerprint; it was recomputed on 31 December 2026. The env file sets
  `G1_DOOR_ENGAGE=1`, and the two stack launchers keep it, so a run started
  with them fails the first check. A run from this folder also records the
  commit of this repository, so it fails the second; that check was not changed
  here. On the physical G1, `g1_paso.sh` also needs a git checkout at `d880bab`.
- **Two scripts outside the stack.** `pila_parada.sh` calls
  `~/exp2_g1_enganche/corte_alineado_g1.py`, and `g1_paso.sh` calls
  `~/exp2_g1_enganche/engancha_canal.py`.
  - `corte_alineado_g1.py` on the workstation has the same SHA-256 as
    [`corte_alineado_g1_v04.py`](../../../summit_xl/experiment2_sim/working_folders/summit-sim-c123-2026-10-03/sesion_2026-11-17/herramientas/corte_alineado_g1_v04.py)
    in this repository (`a77ae46d…`, compared on 31 December 2026).
  - `engancha_canal.py` is in
    [`../gpuedge/exp2_g1_enganche/`](../gpuedge/exp2_g1_enganche/engancha_canal.py).
    It imports `g1_goto` from the workstation's worktree by an absolute path.
- **`src/g1_goto.py`** here is the same file as
  [`../working_folders/exp2-g1-real-llm-2026-12-18/pila/d880bab/src/g1_goto.py`](../working_folders/exp2-g1-real-llm-2026-12-18/pila/d880bab/src/g1_goto.py).
  `g1_paso.sh` runs a patched copy instead. A patched file is in that folder's
  `pila/parcheada/`, and its SHA-256 (`634dae46…`) is the runner's that
  `pila/banco_real/banco_real_juzga.py` checks. `g1_paso.sh` reads the approved
  hash from `sesion_llm.env`, which is not in this repository.
