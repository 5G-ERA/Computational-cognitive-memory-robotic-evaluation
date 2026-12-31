# Recorded real Summit states against each arm's release · definition

Written 15 diciembre 2026, 12:17 CET, **before any value of these records was read for this purpose** (only field names, counts, the frame name, and the distance between the recorded door centre and the twin's constant were looked at). No model, no robot, no simulation. Read-only on the records.

## Why
Renxi, 15 Dec: the real robot uses pre-existing data, not new ones; transfer and replay are reported stage by stage. None of the pre-existing real Summit records ran v1.1, so there is no C3 decision to reproduce. What the records allow is this: take each recorded real state and ask whether each arm's release would have permitted crossing there. This is a reading on recorded data. It is not an admission and not a test.

## Records
The November real Summit records kept on the Mac (`datos_summit_real_2026*/sombra_2026*/T*`). A record enters if its `salidas/registro.jsonl` has one entry of type `frontera` whose `E_source` holds the AMCL pose, the 6×6 AMCL covariance, the door estimate and the laser scan (the frozen cut, robot stopped before the doorway). Records without it are counted and left out. Outcome groups are the ones already counted on 10 Dec: crossed with the laser-guided controller (T04, T05, T06, T10); did not cross with the robot's own navigation (T12–T17); the rest have no linked crossing.

## From a recorded state to the event the release reads
The same quantities, by the same code, as the twin's events (`eventos_ronda3.py`, `rt/geometria.py`), with no change to that code:

- **d, l, theta_deg**: the AMCL pose in the door frame. Two readings, both reported, none chosen:
  - **A · the twin's door**: `geometria.a_puerta(x, y, yaw)` (door centre and axis are the twin's constants). This is the rule the twin's events used.
  - **B · the door the record carries**: centre (`cx`, `cy`) and axis `eje_deg` from the record. d = −(p − c)·u, l = (p − c)·n, theta = yaw − axis, with u the unit vector of the axis and n = u turned +90°. With the twin's constants this formula gives reading A.
- **Yaw unit**: decided by code, not by eye: radians if the pose yaw in degrees agrees within 3° with the yaw written at the alignment mark of the same record, degrees if it agrees as it is; otherwise the script stops.
- **laser_min_m**: the smallest valid range of the recorded scan (finite, between `range_min` and `range_max`), rounded to 3 decimals.
- **holgura_izq_m, holgura_der_m**: `holguras()` on the twin's map with the Summit footprint, at the recorded AMCL pose (the same in A and B: it is the pose on the map).
- **cov_xx, cov_xy, cov_yy, cov_yawyaw**: entries 0, 1, 7 and 35 of the recorded covariance.
- **v_lineal, v_angular**: 0, because the cut is taken with the robot stopped. Declared limit: 176 of the 318 twin events were read with the robot moving.

## What is counted
For each arm (Kimi, Claude Opus, GPT-6 Luna), with its frozen release and its frozen Summit calibration loaded by hash: a state is **inside the release** if it meets the condition of every meta-parameter the model added (the zone rule of the Summit test, `evalua_pa.py`). If a condition cannot be resolved the state is counted apart. Reported per arm and per reading: states, inside, outside, unresolved, split by outcome group. Nothing of the release or of the calibration is printed: counts only.

## Limits, stated before
- Different controllers: none of these runs used B1 or v1.1. Crossing or not in these records goes with the controller.
- The states are stops of the November protocol, not B1's classification instant in the twin.
- The twin's map is assumed to be the robot's map frame (recorded door centre within 6 cm of the twin's constant; recorded axis −96.6° against the twin's −90°, which is why both readings are given).
- One run, no tuning. The result is recounted by a second calculator with its own conversion code.
