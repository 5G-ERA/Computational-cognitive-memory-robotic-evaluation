# Experiment 2 on the physical Summit XL: the code that ran it

This folder holds the code and configuration behind the physical Summit XL
episodes of Experiment 2 (21–23 December 2026): the robot kit that drives
A → door → B, the Kalman filter with laser odometry used for localisation, the
session conductor and the relay to the models, the "robot in A" gate, and the
declarations fixed before the episodes. Comments are mostly in Spanish.

Natan Rybacki contributed to Experiment 2 as an on-site research technician,
providing hands-on technical and research support throughout the physical
robotic experiments. His responsibilities included robot preparation and
positioning, execution of experimental runs in coordination with the remote
research team, and supervision of safe robot operation, including
responsibility for the emergency stop. He is referred to as Natan in the
scripts and session messages.

Files are copied **byte for byte** from the working folders, so their SHA-256
matches the hashes recorded during the sessions. The exception is
[`session/declarations/`](session/declarations/), described below.
[`MANIFEST.json`](MANIFEST.json) lists every file with its SHA-256 and its source.

## Two ways through the door

The kit ([`kit/summit_ab_robusto.sh`](kit/summit_ab_robusto.sh)) has two
crossing algorithms:

- **Nav2** (ROS 2): one goal through the doorway, with the map and AMCL, and
  Nav2's own recoveries.
- **Laser-guided door crossing**, written for this project by Claude
  ([`kit/cruza_vano_v2.py`](kit/cruza_vano_v2.py)): it finds the doorway in
  the laser scan, fits its axis and steers along it. It does not use the map or
  AMCL; it uses wheel odometry for the distance covered.

`CRUCE_MODO` selects the algorithm. In laser mode, the default, Nav2 drives the
robot to the stop in front of the door, and the kit then hands over to the
laser crossing automatically. With `CRUCE_MODO=nav2`, Nav2 crosses on its own.
**The scored episodes ran with `CRUCE_MODO=nav2`**, as decided on 23 November
2026: basic Nav2, with nothing that optimises the door crossing. The session
script ([`kit/sesion.sh`](kit/sesion.sh)) sets the mode.

## What is here

| Folder | What it holds |
|---|---|
| [`kit/`](kit/) | The robot kit: door script, laser crossing, Nav2 parameters of the frozen baseline B1 and of its arrival variant, stop adjustment, deployment and session scripts |
| [`kit/script_versions/`](kit/script_versions/) | Each version of the door script that was in the kit, named by the first 16 hex digits of its SHA-256 |
| [`ekf_laser/`](ekf_laser/) | Kalman filter (`robot_localization` EKF) fed by laser odometry (`rf2o`): install, activation, configuration, containers with their environment file, the laser-odometry patch ([`ekf_laser/rf2o_parche/`](ekf_laser/rf2o_parche/)), and the offline benches in the 2D simulator |
| [`shadow_recorder/`](shadow_recorder/) | The shadow that froze the eleven stops of November read by Supplementary Note 4.7 |
| [`working_folders/`](working_folders/) | Other scripts of the sessions and the model-client configurations used from 21 December, with their own `MANIFEST.json` |
| [`session/conductor/`](session/conductor/) | Episode conductor, relay to the models, message builder, order template |
| [`session/puerta/`](session/puerta/) | The gate that lets an order run only after the operator confirms the robot is in A, with its tests, and the relay scripts |
| [`session/analisis_23dic/`](session/analisis_23dic/), [`session/analisis_24dic/`](session/analisis_24dic/) | Analysis scripts of the session records |
| [`session/declarations/`](session/declarations/) | The declarations in force for each day |

**Door script versions.** `caf3ed1ceede4a3d` was on the robot for the
episodes of 23 December. `9bb92a997edef9c7`, the kit's current version, never
ran a scored episode. The other versions are earlier states of the kit.

**Declarations.** Published values-only copies. For the five files in
`session/declarations/`, `MANIFEST.json` records the frozen original's hash,
matching `_original_sha256`, not the hash of the published JSON. A direct hash
check of those published copies against that manifest therefore differs by
design. The originals' note fields are withheld because they quote private
messages. The order template
[`session/conductor/ordenes_kit_20261218.json`](session/conductor/ordenes_kit_20261218.json)
has the SHA-256 that the declarations record.

## What is not here, and why

- **What the models received and returned**: requests, answers, reasoning,
  the releases each model built, and the message templates built from them.
  Publishing them is for the authors to decide.
- **Raw session records**: per-episode decisions, positions requested by a
  model, robot logs, and the chat with the operator.
- **Internal notes** of the working folders, and backups.
- **The prebuilt `rf2o` package** (a binary). How it was built is in
  [`ekf_laser/binario_MONTAJE.txt`](ekf_laser/binario_MONTAJE.txt), and the
  patch it was built from is in [`ekf_laser/rf2o_parche/`](ekf_laser/rf2o_parche/).

## Running it

The scripts expect the lab machine, the robot and the vendor's containers,
with ROS 2 Humble and Nav2. Some paths are those of the machines they ran on.
This copy has not been run from the repository.
