# Experiment 2 · counts and their verifier

The figures of Experiment 2 as reported in the paper (draft manuscript, 2026: Fig. 4b–d,
Supplementary Tables S14 and S15, Supplementary Notes 4.4 and 4.7).

| File | What it is |
|:---|:---|
| [`counts.json`](counts.json) | Aggregate counts of the final dataset. Counts only: no model answer, no release text, no trial row |
| [`verify_experiment2.py`](verify_experiment2.py) | Re-derives every bound, test and admission decision from those counts and compares each with the manuscript |

```bash
python3 experiment2_results/verify_experiment2.py
```

Offline, standard library only. It exits with status 0 only if every value
agrees.

## What the verifier computes

- The one-sided exact Clopper–Pearson lower bound of each admission test, at
  level 0.05 per class.
- The exact one-sided binomial test behind each bound.
- The gate's decision for each class. A simulated class is admitted when its
  bound reaches the threshold, 0.80. A physical class is admitted when its
  twin's bound, less the declared gap of 0.05, reaches the threshold.
- The exact McNemar test of C3 against C2 on the same starts, one-sided for C3
  crossing more.

The threshold, the level and the gap were declared by people, who settled them
with results in view; no model was told them or could change them
(Supplementary Note 4.5). They are constants at the top of the script.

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
  run records. Those records, and the counting code, are not yet in this
  repository, so `sources_sha256` names files you cannot yet open.
- The counters worked from codes, counts and hashes, not from the models'
  answers.
- The construction counts of Fig. 4a and Supplementary Table S13 are not in this file.
