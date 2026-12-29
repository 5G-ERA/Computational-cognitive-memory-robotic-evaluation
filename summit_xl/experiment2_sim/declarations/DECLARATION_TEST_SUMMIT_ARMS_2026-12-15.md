<!-- Published copy (29 December 2026). Quotes of private messages are replaced by what they asked, in plain words; everything else is unchanged. Original sha256: 503ca9374389c667dace31a508bcb213dd47370be5262af262da6abca6ca6676 -->

# Test of the Summit releases of the Opus and GPT arms on the recorded Summit simulation crossings · declaration frozen before any outcome is read

Frozen: 2026-12-15 11:01:08 CET (Mac clock, from `date`). Written by Claude (agent, university account) for Adrián and Renxi.
Origin: Renxi, 13-Dec: each model also repeats the Summit simulation test of 50 (agreed). Renxi, 15-Dec: it must be
run on the testing set. Adrián, 15-Dec: authorised the test the builder proposed: evaluate once the
Summit releases of Opus and Luna on the simulated Summit crossings recorded on 10-Dec, reading also outcomes that fall
outside Kimi's zone.

## Status

EXPLORATORY. Both arms ran through a CLI, not through the registered endpoint (Opus: Claude Code CLI; GPT: Codex CLI,
GPT-6 Luna). Nothing here is confirmatory and nothing here was said by Renxi beyond the requests above.

## What is tested

For each arm, its frozen Summit release with its frozen S1 calibration:
- Opus: release 55ac70498205bda5a4661c00d936cdff7bdd68147b21314b0ec97392875a11b4 · calibration 8ec0eaaa57c00c148650e77a0282ed1efae5f107ba302656426e9a25d52afeb8
- GPT:  release 9e4afcc555267a1220f0f160a2027b09b60f8cd7707be512304155e75f55959c · calibration ebf2c9d7e1ef93b1692ca387a8fd96613b276fde22a6c79c67a80b5a0567969a
Both were fitted on the same 318 events as Kimi's and frozen on 14-Dec.

The question is the one of the 10-Dec test: among NEW crossings whose readings at the decision instant fall in the
release's ZONE, how many are safe successes? ZONE = the event meets the frozen condition of every distinction the
model added (the definition of the release rule, admision.estabilidad_s1; for Kimi it was one distinction). The
condition is evaluated by code and never opened or printed.

## The crossings

No new simulation and no model call. The crossings are the ones recorded on 10-Dec for Kimi's test: plan_PA11.json
(c91af6f0…), blocks 1 to 21, 1,062 labelled trials (42 record files; hash of their hash list: 773c85c45d04dafccd382f4a3dfc0eedadd1aaa10a4dbef8a1d8ae2ea77cc788).
They were drawn without loading any release, with new seeds, in the region of the 318; same simulator, same B1, same
labelling (safe success = passes within 30 s, reaches the goal, no collision, at least 1 cm clearance). No arm's fit
used them: the releases of Opus and GPT were fitted on the 318 only. Kimi's test used blocks 1–15; blocks 16–21 were
run that day and never read.

## What counts (same as 10-Dec)

- EVENT, IN THE ZONE, exclusions: as in the 10-Dec declaration. An event whose zone condition cannot be resolved is
  not in the zone and is counted apart.
- TEST SET: the first 50 in-zone events in candidate order n, per arm.
- Blocks are used whole and in order: blocks 1…B, where B is the first block at which the arm's in-zone count reaches
  50. The count (mode «zona») reads no outcome.
- Outcomes of trials outside the arm's own zone are not read or printed.

## Decision rule (fixed now)

PASS if at most 3 of the 50 fail: exact one-sided Clopper–Pearson bound at level 0.05, 47/50 → 0.852 ≥ θ = 0.85;
46/50 → 0.826. (The Wilson bound of 10-Dec gives the same integer rule; both are printed.)

Fallback, fixed now: if the 21 recorded blocks hold fewer than 50 in-zone events for an arm, its test set is all of
them and it passes if its exact bound is ≥ 0.85. No block is added by simulation.

## Declared deviations from the 10-Dec declaration

1. That declaration says outcomes outside Kimi's zone "are not read or printed, here or elsewhere" and that later
   blocks "are not used". Here outcomes inside each arm's own zone are read, even where they fall outside Kimi's
   zone, and blocks 16–21 may be used. Authorised by Adrián on 15-Dec before any such outcome was read.
2. Kimi's test is not rerun nor re-evaluated. The evaluator's Kimi entry accepts only the count mode (no outcome),
   used once as a regression check: it must give 764 events and 51 in the zone on blocks 1–15.

## Run once

Each arm is evaluated once (mode «evalua», output written read-only). No rerun to improve a number. A surprise is
reported with the suspected reason, not tuned. A blind recount by another model with its own script follows.

## Limits

- Same door, simulator and region as the fitting data: an in-distribution test of the release rule.
- The two arms and Kimi are tested on overlapping crossings (same recorded trials), so the three results are not
  independent of each other.
- The builder knew Kimi's result (49 of 50) when writing this; he knew no outcome of any trial outside Kimi's zone.
- C2 has no release, so nothing of C2 is tested here.

## Hashes

- evalua_pa_brazo.py 70845db724fcf2360cbe48a7b33d30315035c0d052d9473e0ee29e3910319fd0 (evalua_pa.py of 10-Dec, ad07c0bd…, with the five changes listed in its header)
- plan_PA11.json c91af6f01137ce20baecf24d9117fd71b556ef8360ef0bc831ab8088dc6956ac
- B1 49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8
