# Experiment 2 on the Unitree G1: the code that ran

The code of the Unitree G1 branch of Experiment 2, simulated and physical: the
twin and how it is started, the runtime that ran each trial, the relay to the
models, the batches and their tests, the recounts, and the sessions on the
physical G1. Comments are mostly in Spanish.

Files are copied **byte for byte** from the working folders where they ran and
from the GPU workstation that hosts the twin. [`MANIFEST.json`](MANIFEST.json)
gives the SHA-256 and the origin of each of the 1,187 files. Many are the same
file in several folders (622 distinct files): each round and each model arm
carried its own copy of the machinery. Twenty-one files are edited copies, each
marked `edited` in the manifest with the hash of the original and a note of what
changed: the seventeen authorisation records of the construction batches (the
agent's question and the literal yes withheld), `EXCLUIDOS.md` (three rows
withheld), and three documents whose quotes of private messages are in plain
words.

**This copy has not been run from the repository.**

## Layout

### [`gpuedge/`](gpuedge/): from the GPU workstation

| Path | What it is |
|:---|:---|
| [`arranca_gemelo.sh`](gpuedge/arranca_gemelo.sh) | Starts the twin: loads the image if missing, starts the container, launches the lab world headless, and installs rosbridge |
| [`g1_ws/src/g1_sim/`](gpuedge/g1_ws/src/g1_sim/) | The twin package: launch files, the lab and room worlds, the base URDF |
| [`g1_ws/src/setup_g1.sh`](gpuedge/g1_ws/src/setup_g1.sh), [`regen_g1_nav.sh`](gpuedge/g1_ws/src/regen_g1_nav.sh) | Workspace setup and regeneration of the navigation URDF |
| [`g1_ws/src/g1_description_files.txt`](gpuedge/g1_ws/src/g1_description_files.txt) | The files of Unitree's G1 description in the twin's workspace, each with its git blob id and source, to check a rebuilt copy |
| [`exp2_g1_enganche/engancha_canal.py`](gpuedge/exp2_g1_enganche/engancha_canal.py) | Takes the G1 app's command channel for the workstation; the sessions on the physical G1 with the models call it before each run |

Not copied:

- `g1_description`, Unitree's description of the G1 (URDF and MJCF) with its
  meshes: 115 MB, BSD-3-Clause (the `LICENSE` of unitree_ros, the same file at
  the commit below).
  - **Where it comes from.** Its 209 files from Unitree are identical to
    `robots/g1_description` of [unitree_ros](https://github.com/unitreerobotics/unitree_ros)
    at commit `d6f13aad60320ce1d60a07b82a76b5a553f2a0a9` (18 June 2026). This
    was checked file by file, by git blob id. The folder stays the same until
    the next change to it, on 20 July 2026.
  - **What the setup adds.** `setup_g1.sh` writes `package.xml` and
    `CMakeLists.txt`. The navigation URDF in the workspace is the same file as
    [`first_design/sim/g1_nav.urdf`](../../first_design/sim/g1_nav.urdf), and
    as `sim/g1_nav.urdf` at the stack's commit `d880bab`. It is the output of
    `regen_g1_nav.sh` with edits dated 3 July 2026 to the twin's physics:
    - a heavier `base_footprint` (60 kg instead of 35), with its centre of mass
      at 0.10 m, a larger inertia and a collision box;
    - Gazebo materials;
    - zero friction on `base_footprint`.

    The URDF that `setup_g1.sh` writes differs more.
  - **To rebuild it.** Clone unitree_ros into `g1_ws/src` and check out that
    commit. Run `setup_g1.sh` there, with `HOME` set to another folder if you
    want to keep your own. Its last step moves the clone to
    `$HOME/Downloads/unitree_ros_backup`, or deletes it if that fails; by then
    `g1_description` has been copied out. Then copy
    `first_design/sim/g1_nav.urdf` to `g1_description/urdf/g1_nav.urdf`, and
    compare the result with `g1_description_files.txt`.
  - **This was tried on 31 December 2026,** on a Mac, with a sparse clone of
    the folder. 211 of the 212 files matched the list. The navigation URDF did
    not, as written either by `setup_g1.sh` or by `regen_g1_nav.sh`; the copy in
    `first_design/sim/` has the listed blob id. The rebuilt folder was not built
    with colcon or loaded into the twin.
- The twin's container image (`g1sim:humble`), which is the original image from
  June 2026. It is never rebuilt, because a rebuilt image behaves differently: see
  [`first_design/sim/REPRODUCIBILITY.md`](../../first_design/sim/REPRODUCIBILITY.md).
  It is published unchanged in GitHub's container registry (see
  [The twin's container image](#the-twins-container-image)).
- The workspace's `build/`, `install/` and `log/`.

### [`g1_stack_d880bab/`](g1_stack_d880bab/README.md): the G1 stack

The files of the G1 navigation stack that the runs use, at commit `d880bab`,
the commit the runtime checks: the code the runs start and what it imports, the
launchers and chain check, and the data, configuration and package lists the
code names. There are 37 files, laid out as in the stack's repository and
exported from the GPU workstation; the commit is not on GitHub. The folder's
README says how the files were chosen, which launcher started which runs, and
what was left out. A run from this copy records another commit, so it fails the
runtime's integrity check. The twin runs also needed the settings that
`humo_travesia.sh` puts on top of the stack's env file.

### [`working_folders/`](working_folders/): the rounds, by folder and date

The folder names are the ones used during the work. The descriptions below come
from the folder names and dates.

| Folder | What it holds |
|:---|:---|
| `exp2-g1-prueba-pequena-2026-11-29` | First small test of the G1 branch |
| `exp2-g1-calibracion-mapa-2026-11-29` | Calibration of the twin's map, the office reconstructed from the Summit XL's laser |
| `exp2-g1-gemelo-lazo-2026-11-30` | The twin loop, with copies of the twin's sources from the workstation |
| `exp2-g1-fase10-sim-2026-11-30` … `exp2-g1-fase13-evaluacion-2026-12-01` | First round: simulation, calibration, adaptation, evaluation |
| `exp2-g1-ronda2-2026-12-01` | Second round: calibration, adaptation, test |
| `exp2-g1-ronda3-2026-12-03` | Third round: the machinery (`comun`, `runtime`, `relevo`, `tandas`, `pruebas`) and the independent recounts |
| `exp2-g1-fisico-A3-A5-2026-12-06` | Checks on the physical G1 of 6 December |
| `exp2-criterios-g1-sim-2026-12-11`, `exp2-criterios-g1-fisico-2026-12-11` | Recounts under the labelling rules, simulated and physical |
| `exp2-real-transfer-2026-12-12` | Reading of the real records against the releases, localisation and the twin gap |
| `exp2-otros-llm-2026-12-13` | The same machinery for the other model arms (Claude Opus 5.5, GPT-6 Luna, DeepSeek V3.2, Qwen3 235B), with tools and recounts |
| `exp2-g1sim-prueba30-2026-12-15` | The test on 30 new starts |
| `exp2-g1-real-llm-2026-12-18` | Sessions on the physical G1 with the models: the relays per model and the G1 stack as patched for them |

This README does not map each figure of the paper to the run that produced it.

## Declarations

[`declarations/`](declarations/) holds the declaration of the test on 30 new
starts (15 December), frozen before the first trial, its Deviation 1, and
`DEVIATIONS_G2.md`, the list of how the third round departed from its
preregistration, written on 11 December. Quotes of private messages are replaced
by what they asked or said, in plain words; its
[`MANIFEST.json`](declarations/MANIFEST.json) keeps the hash of each original.
The amendment that added the other model arms (14 December) is in
`working_folders/exp2-otros-llm-2026-12-13/`.

Not here yet:

- The 25 amendments of the third round's preregistration. They are not needed to
  run the code; `DEVIATIONS_G2.md` lists what they changed.
- The declarations of the physical-G1 sessions with the models, which stayed
  drafts: their date and approver are still "TBD".

## Frozen releases and calibrations

The releases and calibrations the tests ran with are here, where the code looks
for them. They were copied byte for byte and **unopened: nobody read them before
publication.** The models built them (Kimi, Opus and GPT), except
`liberacion_v1.json`, which is release v1.0, set by people. Each one is in
[`MANIFEST.json`](MANIFEST.json) with the note "frozen; copied unopened". A scan
that only counts finds no addresses, keys, user paths, quotes or names in the
releases or in calibrations S1 and S3.

| Arm | Release (`liberacion_v2.json`) | Calibration S1 (Summit XL) | Calibration S3 (G1) | Folder under `working_folders/` |
|:---|:---|:---|:---|:---|
| Kimi | `7f94d433…` (v1.1) | `6a2aa788…` | `44daa6ad…` | `exp2-g1-ronda3-2026-12-03/maquinaria/`, and the deployment of the 30-start test |
| Opus | `55ac7049…` | `8ec0eaaa…` | `7a6f640b…` | `exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria/` |
| GPT | `9e4afcc5…` | `ebf2c9d7…` | `6505fa03…` | `exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria/` |

In each folder the releases and calibrations are in `tandas/congeladas/` and in the deployment
`runtime/despliegue_r3/`. The scripts open them by absolute paths to the original
working folders (for example `R3 = "/Users/…/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria"`
in the Summit XL evaluation): point those paths at the same folder under
`working_folders/`.

The preregistration of the third round, frozen on 6 December
(`PREREGISTRO_RONDA3.md`, SHA-256 `e4db30b2…`), is in each deployment that checks
it, also copied byte for byte and unopened, because the runtime checks its hash:
without it, `fase13c_g1sim.py` refuses a real run (check (h), code 11). The
runtime also wants it read-only, which git does not keep: run `chmod a-w` on it
after checking out. The G1 map calibration
(`exp2-g1-calibracion-mapa-2026-11-29/calibracion_mapa_g1.json`, `97dd8fe4…`),
which the twin configuration cites, is here too.

## What is not here

- Other model outputs: requests, answers and reasoning. Supplementary Note 4.9
  describes blind counting and reports two breaches of blindness; their records
  are not included here.
- Six scripts that build or inherit release v2.0
  (`exp2-real-transfer-2026-12-12/parte0/construye_v2_0*.py` and
  `hereda_v2_0*.py`). They are held back until people decide.
- The trial records, and the run logs other than those named here. Included and
  copied as is: the 318 Summit XL and 20 G1 simulation events the
  releases were built and calibrated on (`working_folders/exp2-g1-ronda3-2026-12-03/eventos/`)
  and the files they were built from; the 24 files whose hashes
  `experiment2_results/counts.json` records; the second count of the physical G1
  events; the prompt templates and the code that fills them in; and the model
  configurations and relay clients. The TurtleBot3's two event files and the
  inputs people set for v1.0 are included too, copied unopened; see
  [`turtlebot3/`](../../turtlebot3/README.md#its-place-in-the-experiment).
  The deployment of the test on 30 new starts
  (`working_folders/exp2-g1sim-prueba30-2026-12-15/despliegue_p30/`) also has the
  inputs its runtime checks by hash: the minutes `ACTA_R3.json`, the starts, the
  range, the runtime and twin configuration, the target grid and its map. The
  minutes of the three tests on 24 starts are in their deployments
  (`despliegue_r3/ACTA_R3.json`). For the physical G1's 136 events, the rules
  fixed for them, the two amendments to those rules, the extraction and
  classification files and the 101 runs of September 2026 from the GPU
  workstation (the classification file names 47 of them) are in `working_folders/exp2-g1-fisico-A3-A5-2026-12-06/trabajo/`,
  and the 136 labelled events (`eventos_G1_fisico.jsonl`) in the folder above it.
  The logs and authorisation records of the construction batches are in each
  arm's `maquinaria/tandas/real/`, with the literal yes withheld from the
  authorisation records. The five physical G1 runs of 17 December, with no
  model, and the gate's two logs of that session (copied unopened) are in
  `working_folders/exp2-real-session-2026-12-17/`. Deviation 1 of
  the test on 30 new starts is in [`declarations/`](declarations/).
- Internal reviews, scratch folders, drafts, backups and notes.
- Credentials. A pattern scan finds no keys, tokens or account identifiers in
  these files; the simulation relays read their keys from the environment.

To launch the G1 runs you need more than this code:

- the twin image, which is published (see below);
- Unitree's G1 description, from the source and commit given above;
- a Python environment with the stack's packages, and, on the physical G1, the
  perception server's detection and depth models (see
  [`g1_stack_d880bab/`](g1_stack_d880bab/README.md#to-run-from-here));
- access to the models.

The G1 stack at commit `d880bab` is in [`g1_stack_d880bab/`](g1_stack_d880bab/README.md).
Also missing: the prompts and the frozen model configurations, and the trial
records of the tests. Many scripts hold absolute paths of the machines where they
ran.

## The twin's container image

The image the G1 simulation ran on, published unchanged on 31 December 2026:

```bash
docker pull ghcr.io/5g-era/g1sim:humble-2026-06-23
docker image inspect ghcr.io/5g-era/g1sim:humble-2026-06-23 --format '{{.Id}}'
# sha256:02c5e932e574cea8c3692e6b6a7a487969f9bb7124e7d7d79e599a4f434d16a8
```

- **Identity.** The image ID above is the digest of its configuration and does
  not change between registries. The registry's manifest digest is
  `sha256:32629c98009843ccdffa17f416fbe9289c33c264c534a6dbf4ab5b6339d43d29`.
  The saved archive of the same image, `g1sim_humble_ORIGINAL.tar.gz`, has the
  index digest `sha256:89f16c69…` that
  [`first_design/sim/REPRODUCIBILITY.md`](../../first_design/sim/REPRODUCIBILITY.md)
  cites.
- **Contents.** It is `tiryoh/ros2-desktop-vnc:humble` (Apache-2.0) with the three
  layers of [`first_design/sim/Dockerfile`](../../first_design/sim/Dockerfile),
  21 layers in all, built on 23 June 2026 for linux/amd64. It does not contain
  `ros-humble-rosbridge-suite`: [`arranca_gemelo.sh`](gpuedge/arranca_gemelo.sh)
  installs it from apt each time the container starts, so its version is not
  fixed by the image.
- **Not in the image.** The workspace (`g1_ws`) is bind-mounted from the host;
  Unitree's `g1_description` is not included.
