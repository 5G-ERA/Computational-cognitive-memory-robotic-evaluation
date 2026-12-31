# Experiment 2 on the simulated Summit XL: the code that ran

The code of the simulated Summit XL branch of Experiment 2, from the sessions of
November 2026 to the tests of December: choosing and freezing the baseline
navigation, recording the events, the runs through the relays to the models, the
test of the releases, the recounts and the bounds. Comments are mostly in Spanish.

[`MANIFEST.json`](MANIFEST.json) gives the SHA-256 and the origin of each of the
982 files.

- **Each distinct file is stored once.** The sessions copied the same scripts
  into many run folders; `same_file_also_at` lists the other places where the
  same file was.
- **Local-network addresses are replaced** by `<lan-ip>` in 38 files, and each of
  those keeps its `original_sha256`. Every other file is a byte-for-byte copy.

The simulator and the bench that ran the December test, with its maps, launch
scripts, trial lists and batches, are in [`test_bench/`](test_bench/), with their own manifest.
The bench scripts source a workspace with the TEB local planner, built from
source. The December test does not use it: its parameters select DWB. The build
script, its versions and the build steps are in [`teb_build/`](teb_build/README.md).

**This copy has not been run from the repository.**

## The folders, by name and date

The folder names are the ones used during the work. The descriptions below come
from the folder names and dates. This README does not map each figure of the
paper to the run that produced it.

| Folder | What it holds |
|:---|:---|
| `summit-sim-c123-2026-10-03/sesion_2026-11-17`, `…11-18`, `…11-23` | Sessions of 17 to 23 November: recordings and their analysis |
| `summit-sim-c123-2026-10-03/sesion_2026-11-24_preparacion` | Preparation of the collection |
| `summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2` | Choosing and freezing the baseline Nav2 configuration (named B1 in the code; see [`../b1/`](../b1/)) |
| `summit-sim-c123-2026-10-03/sesion_2026-11-25_recogida_b1`, `…11-26_b1_fiable` | Collection with the baseline, and its reliability check |
| `summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13` | Phases 4 to 13: the runtime, its tests and the model runner |
| `summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2` | Second collection: the code frozen on 25 November, and the C2 and C3 runs through the local, `mantle` and `terra` relays |
| `summit-sim-c123-2026-10-03/F3a_registro`, `F41_…`, `F42_…`, `F42b_transferencia` | The recorder, comparative processing, a preliminary light check, transfer |
| `exp2-fase8-2026-11-29` | Phase 8, step by step |
| `exp2-prueba-v11-summit-sim-2026-12-10` | Test of the v1.1 releases on the simulated Summit XL |
| `exp2-renxi-clopper-pearson-2026-12-10` | The Clopper–Pearson bounds |
| `exp2-criterios-summit-sim-2026-12-11` | Recount under the labelling rule |
| `exp2-exploracion-limites-2026-12-11` | Exploration of the declarations' limits |
| `exp2-otros-llm-2026-12-13/prueba_summit_brazos_2026-12-15` | Test of the model arms on the simulated Summit XL, with its blind recount |
| `exp2-otros-llm-2026-12-13/cruce_laser_2026-12-26` | A contrast about the laser crossing |

Not here: the material of the earlier designs (October to 10 November 2026), and
the G1 branch, which is in [`../../g1/experiment2/`](../../g1/experiment2/).

## Declarations

[`declarations/`](declarations/) holds the declarations of the two December tests,
frozen before the runs: the test of release v1.1 on new simulated crossings
(10 December) with its Deviation 1, and the test of the Opus and GPT arms
(15 December). Quotes of private messages are replaced by what they asked, in
plain words; [`declarations/MANIFEST.json`](declarations/MANIFEST.json) keeps
the hash of each frozen original. The declarations of the November collection
are not here: they are not needed to rerun the tests.

## What is not here

- Everything else the models produced: their requests and answers and their
  reasoning. Supplementary Note 4.9 describes blind counting and reports two
  breaches of blindness; their records are not included here. The frozen releases and calibrations the
  tests ran with are in the G1 tree, copied unopened: see
  [`../../g1/experiment2/`](../../g1/experiment2/README.md#frozen-releases-and-calibrations).
- Records and data: raw run folders, events, labels, logs, results. In
  `working_folders/` only code and configuration were copied (`.py`, `.sh`,
  `.yaml`, `.yml`, `.urdf`, `.world`, `.sdf`), and the 42 zone files of the
  model-arm test (`prueba_summit_brazos_2026-12-15/salida/`); `test_bench/` also
  has its maps and JSON inputs.
- Python virtual environments, internal reviews, dated dry runs, scratch folders,
  drafts, backups and notes.
- Credentials. A pattern scan finds no keys, tokens or account identifiers in
  these files.
