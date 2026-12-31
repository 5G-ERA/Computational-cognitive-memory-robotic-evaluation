# Experiment 2 · counts and their verifier

The figures of Experiment 2 as reported in the paper (draft manuscript, 2026: Fig. 4b–d,
Supplementary Tables S14 and S15, Supplementary Notes 4.4 and 4.7).

| File | What it is |
|:---|:---|
| [`counts.json`](counts.json) | Aggregate counts of the final dataset. Counts only: no model answer, no release text, no trial row |
| [`verify_experiment2.py`](verify_experiment2.py) | Re-derives the bounds, tests and admission decisions of Tables S14 and S15 and Note 4.4 from those counts, and compares them and the counts with the manuscript |
| [`build_counts.py`](build_counts.py) | The script that assembled `counts.json`: it reads each count from an analysis output and records that file's hash in `sources_sha256`. It reads them from the working folders, so it does not run from here. Its hash is in [`MANIFEST.json`](MANIFEST.json) |

```bash
python3 experiment2_results/verify_experiment2.py
```

Offline, standard library only. It exits with status 0 only if every value
agrees.

## What the verifier computes

- The one-sided exact Clopper–Pearson lower bound of each admission test, at
  level 0.05 per class. For the G1 that level is nominal: its rules for counting
  successes and refusals were drawn from watching the robot, with outcomes in
  view (Supplementary Note 4.5).
- The exact one-sided binomial test behind each bound.
- The decision reported for each class under the manuscript's declaration.
  A simulated class is admitted when its
  bound reaches the threshold, 0.80. A physical class is admitted when its
  twin's bound, less the declared gap of 0.05, reaches the threshold.
- The exact McNemar test of C3 against C2 on the same starts, one-sided for C3
  crossing more.

Of its 57 checks, 18 compute a value from the counts: the 12 bounds and
decisions of Table S15, the 4 McNemar tests and the 2 bounds by light. The other
39 compare a count in `counts.json` with the manuscript. It does not re-derive
the figures under the other choices of Supplementary Note 4.5 (θ = 0.85, the
counting of refusals), Kimi's earlier G1 test of Note 4.6 (22 of 23 on 24 starts),
the error levels of Note 4.9 (0.10 and 0.15, nominal where they include the G1),
or the refutation thresholds of Note 4.8.

The verifier does not execute the archived gate or demonstrate that it used the
manuscript's declaration. Its comparisons use manuscript values transcribed into
the script, not a manuscript loaded at runtime.

The threshold, the level and the gap are fixed with the memory but are not part
of it (Supplementary Note 4.5; see the root README,
[The CCM of this experiment](../README.md#the-ccm-of-this-experiment)). People
declared all three. The declarations they explored with results in view differed
in the threshold and the twin gap, among other rules; the recorded outcomes were
not changed, and no model could change any of them. The prompts with which the
models built their roles and calibrations stated θ = 0.85, the archived gate's
value; no model was told 0.80. The
bounds depend on neither the threshold nor the gap. They are constants at the top
of the script. No dated declaration in this repository fixes that complete set
of reported values. The simulation-test declarations published here fix θ = 0.85;
the G1 declaration explicitly leaves its twin gap undeclared (see the root README,
[Status](../README.md#status)).

## What is in `counts.json`

| Key | Content |
|:---|:---|
| `summit_xl_simulation_test` | Crossings of the Summit XL simulation test, per model |
| `g1_simulation_test` | Successes and counted trials of the simulated G1 test, per model, under the trial-level rules of Supplementary Note 4.6 |
| `g1_simulation_crossed_24_starts`, `..._30_starts_kimi` | Crossed under C1 (key `B1`), C2 and C3, trials with no attempt, and the paired table of C3 against C2 |
| `actions_outside_the_release_...` | Actions the frozen gate of the model's own release would not have admitted, under C3 and C2 |
| `c3_replay_...` | C3 decisions replayed against the release, comparisons made, differences found |
| `real_records_read_against_the_releases` | Recorded real states inside, outside or unresolved against each release, and the control on simulation events |
| `physical_g1_recorded_events` | The physical G1's recorded events, crossed or not, by light |
| `sources_sha256` | SHA-256 of each analysis output a count was read from |

## Limits

- **The counts are not recounted here.** Admission counts, the
  governed-against-ungoverned comparison, the real-record reading and the
  physical G1's events were counted twice, the second time blind and with
  separate code; actions outside the release, with two scripts; replay, from the
  run records. Those records are not yet in this repository, so
  `sources_sha256` names files you cannot yet open. Much of the counting code
  is here, in the working folders of [`g1/experiment2/`](../g1/experiment2/) and
  [`summit_xl/experiment2_sim/`](../summit_xl/experiment2_sim/), but nothing yet
  maps each count to its script, and the scripts behind `recalculo_v7` and
  `significacion_v7` are not here.
- The counters worked from codes, counts and hashes, not from the models'
  answers.
- The construction counts of Fig. 4a and Supplementary Table S13 are not in this file.
