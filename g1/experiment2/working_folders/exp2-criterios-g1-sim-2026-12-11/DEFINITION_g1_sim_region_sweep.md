# G1 simulation · recorded crossings · sweep of region size, success criterion and event set · definition

Written 11 December 2026, 18:18 CET, before `barrido_g1sim.py` was written or run. Origin: Renxi, 11 Dec (he suggested doing the same for the simulated G1 and said that reducing the region would make a higher θ possible; the four variations of 18:04).

**What this is.** An exploration on recorded G1 simulation crossings. No new run, no model call, no robot. The same data are used to look for the rows, so no row is an admission.

**Already known when this was written (post hoc):** the test of 8 Dec by policy (B1 4 safe of 24 crossings, C2 17 of 23, C3 21 of 22); C3 and C2 crossings after a preparing step grouped by starting state (C3: 0.77 to 0.80 m, lateral 0 or 0.05 m, heading 0; its one failure at 0.78 m centred; C2 prepared: 0.80 m, lateral 0 or 0.08 m, 15 of 15 safe); distance to walls of those groups; the 20 calibration events are 8 safe and 12 failed; the ranges of the readings.

## Events
- **Test of 8 Dec** (`ensayos.jsonl`, hash `a84e73c6…`; class and distance from `clasificacion_r3.jsonl`): every trial whose last decision is Cross. Reading = the estimated state at that decision (`est_d`, `est_l`, `est_theta`). 69 crossings expected: B1 24, C2 23, C3 22.
- **Calibration events** (`eventos_S3.jsonl`, hash `42788c6d…`): 20 direct crossings; readings `d`, `l`, `theta_deg`; safe = `exito_seguro`. They carry no distance to walls.
- All readings are rounded to 3 decimals (heading to 1 decimal) before any comparison.

## Parameters played (every combination)
1. **Event set** (6): C3 crossings · C2 crossings · C2 and C3 crossings made after a preparing step (actions contain Target) · all crossings of the test · the 20 calibration events · test and calibration together.
2. **Success criterion** (5): safe success (the class of the test's analysis; `exito_seguro` for calibration events) · safe success and distance to walls ≥ 20 mm · ≥ 30 mm · ≥ 40 mm · distance to walls > 0 mm. The four criteria that use the distance leave out events without it (so the calibration events, and any test crossing without a recorded distance).
3. **Region** (504 = 9 × 7 × 8): |lateral| ≤ x for x = 0, 0.01, 0.02, 0.05, 0.08, 0.10, 0.12, 0.16 m, or any · |heading| ≤ t for t = 0, 2, 5, 8, 12, 16 degrees, or any · distance to the door ≥ d for d = 0.60, 0.70, 0.75, 0.77, 0.78, 0.79, 0.80 m, or any.

For each row: events, safe, rate, exact Clopper–Pearson one-sided 95 % lower bound, one-sided Wilson bound; whether the Clopper–Pearson bound reaches 0.80, 0.85, 0.90 and 0.95.

## Checks (if one fails, nothing is reported)
- File hashes; 72 trials; 69 crossings (24, 23, 22); safe 4, 17, 21; 37 crossings after a preparing step, 36 safe; calibration 20 events, 8 safe.
- Bound function: 21 of 22 → 0.8019; 49 of 50 → 0.9086; 19 of 19 → 0.8541; 14 of 14 → 0.8074.

## What is reported
All rows in an Excel file. Summary: for each event set and each θ (0.80, 0.85, 0.90, 0.95), under "safe success", the region with the most events that reaches it (ties: the widest in lateral, then heading, then distance); and a short table of nested regions for "C2 and C3 after a preparing step" and for "test and calibration together". A second model recounts from this definition before anything is called checked.
