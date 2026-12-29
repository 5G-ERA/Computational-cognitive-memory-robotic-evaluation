<!-- Published copy (29 December 2026). Quotes of private messages are replaced by what they asked, in plain words; everything else is unchanged. Original sha256: 0508b60604599025ecd7291df42cc1d730903f1c1d942b20baceb86b5f5489c8 -->

# Independent test of release v1.1 on the simulated Summit · declaration frozen before any test run

Frozen: 2026-12-10 13:52:46 CET (Mac clock, from `date`). Written by Claude (agent, university account) for Adrián and Renxi.
Origin: Renxi, 10-Dec-2026: a small testing set, of 20 to 50, independent of the calibration · size 50 (through Adrián). Design «same as the 318» chosen by Adrián, 10-Dec-2026.

## What is tested

Release v1.1 (the model's answer frozen on 7-Dec 16:16; file hash 7f94d433…) with the frozen S1 calibration (6a2aa788…).
v1.1 added one role. Its ZONE is the set of events that meet that role's frozen condition on the robot's own readings
(d, l, θ) at the decision instant. v1.1 was released with 16 of 16 safe crossings in the zone among the 318 fitting
events (one-sided 95 % Wilson bound 0.855). Those 16 were fitting data. This test asks the same question on new data:

  among NEW crossings whose readings at the decision instant fall in the zone, how many are safe successes?

## The new crossings

- Same simulator (sim2d c894a18c…), same B1 controller (49f9eac4…), same door, same nuisance distribution with NEW
  draws, same labelling script (analiza_rc.py f36900e0… / analiza_v3.py 970825f0…, byte-identical copies): safe success
  = passes within 30 s, reaches the goal, no collision, at least 1 cm clearance at the crossing.
- Start poses: 4,800 candidates drawn uniformly over the collection range (d 0.50–1.10 m, l ±0.16 m, θ ±16°) with a
  fixed seed, by a script that does not load the release or the calibration (it does not know where the zone is).
- Same pose region as the 318: a candidate is launched only if its nearest grid cell is a D2-A cell of the collection
  partition (recomputed with the collection's own code and seed; check: the 159 cells of the 318 = the 159 feasible
  D2-A cells). Candidates in the regions set apart for D2-B, D3 and D4 are NOT run. Infeasible starts are not run.
  2,029 candidates are launchable (658 gpuedge, 1,371 A6000), in 40 blocks of 120 candidates.
- New seeds (2026121060000 + n), disjoint from every earlier set. Fresh benches copied from the collection's master
  bench (73 files compared equal on each machine, apart from names and the network domain number).
- The decision instant is the collection's: the first sample with estimated d ≤ 0.80 m (or the first sample, if the
  robot starts closer). Difference from the 318, declared: the 318 used a grid of start poses; here the starts are
  uniform inside the same cells' neighbourhoods.

## What counts

- EVENT: a launched trial with a labelled record, a state at the decision instant, and not excluded by the frozen
  labelling (system failure, cat. 10) or by the bench (system signal twice).
- IN THE ZONE: the event meets the role's frozen condition (evaluated by code; the condition is not opened or printed).
- TEST SET: the first 50 in-zone events in candidate order n.
- Blocks are run whole and in order. Counting in-zone events (mode «zona») reads no outcome. Evaluation uses blocks
  1…B, where B is the first block at which the count reaches 50. Later blocks, if already running, are not used.
- Outcomes of trials OUTSIDE the zone are not read or printed, here or elsewhere. Queue logs are not opened.

## Decision rule (fixed now)

PASS if at most 3 of the 50 fail (47/50 → bound 0.859 ≥ θ = 0.85; 46/50 → 0.833). This is the release criterion
(one-sided 95 % Wilson bound ≥ θ) applied to n = 50. The release itself had 0 failures in 16; 1 to 3 failures here
pass the rule but are reported as such with their categories, and the wording is Renxi's.

Fallback, fixed now: if all 40 blocks are run and fewer than 50 events are in the zone, the test set is all of them
and it passes if its bound is ≥ 0.85.

## Also reported (descriptive, no decision)

Counts of launched, no record, no state, excluded; in-zone events that were excluded, with a SENSITIVITY line that
counts as failures the excluded in-zone events before the last of the 50; how many of the 50 decided while moving;
the subset of the 50 that the full v1.1 would permit; all in-zone events of blocks 1…B.

## Run once

The test is evaluated once (mode «evalua», output file written read-only). No rerun to improve a number. A surprise
is reported with the suspected reason, not tuned.

## Limits

- Same door, same simulator, same region as the fitting data: this is an in-distribution test of the release rule,
  not a test on unseen positions (D3, D4 and the 90 held-out stay untouched) and not a test on the real robot.
- No comparison with crossings outside the zone is made here (their outcomes are not read), so a PASS says the zone is
  safe at θ, not how much better it is than outside.
- Design history, declared: a first design (robot placed stopped inside the zone, 240 trials prepared) was discarded
  BEFORE running any test trial, because 14 of the 16 fitting in-zone events were decided with the robot moving and
  an adversarial review (Opus) showed that sampling true poses inside the zone biases towards PASS. Only smoke runs
  from the centre pose (0.80, 0, 0°) were run (4 + 12 trials; none in the zone; not part of anything).

## Hashes

- candidates (4,800): 6fc38c11d814d81ae9f6e9a77a16b8fc9c819dd8dc396f0c6616ac36f8c0af4f
- plan_PA11.json: c91af6f01137ce20baecf24d9117fd71b556ef8360ef0bc831ab8088dc6956ac
- trial lists (launchable, in order): cc32573d0cfb8d3c7313021853d3e2cd576435c286e28ed13b41aa8b839af3c5
- muestrea_dominio.py 624787f3c87b737ba8b2f1de21955a8b716663215508600d82450c57207c7610
- plan_pa.py c4a9e3578d7406f82935cd17f2b82924cb817978ddda0357ba2693da67e3e745
- evalua_pa.py ad07c0bdd3f5a6fbf259a790397d90508744e8dcd39a409bb4f4fa1f588f87f8
- regresion_pa.py a868b9b57ba47d7c5d26515e08c44e3844a4da6d00887d73e520928a8968400c (passes: 16/0/15/0 on the 318; rebuilds the 318 events field by field;
  0 and 3 planted failures pass, 4 fail)
- analiza_pa.sh ff39bb8a98d97987da7f90f2ee36406efeedce6b9cbec7cc952140ac3fa6df43 · prepara_pv.sh 61aaed1ebe524cd20a531e46b3bb2423bafe7e8287ed533b66f2caadf9ea3ce7 · prepara_pv_a6000.sh 7b24f0f12f3b29f3174a13be3235f7b9aba49c12769ba3b76f1026b20e0c2ad7
- release v1.1 7f94d43390b5ea875b2fbbe19beed786a8cfa9b694b6c46f9118fbb0959f9fbf
- calibration S1 6a2aa7883ce18feefc43a7216e12c4c56ab53ad819568686d4dd669f2db3b571
- B1 49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8
