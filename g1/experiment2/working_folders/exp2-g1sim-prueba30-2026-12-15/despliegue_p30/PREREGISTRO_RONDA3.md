# Experiment 2 · Round 3 (Unitree G1 in simulation) · Preregistration

**Version v1 · FROZEN on 2026-12-06 12:43 CET** (drafted from 3-Dec 16:12). It is FROZEN because three things hold:
- the file is read-only;
- its SHA-256 is archived in the vault (`raw/phd/ccm-experimento2/`), with an entry in the anchor;
- the same SHA is set as `PREREGISTRO_SHA` in the three launchers (C3 batches, relay, runtime), which refuse any real run without it.

**No model call of round 3 happens before the freeze.** A change after the freeze is a new version with its reason, and only before the first model call. After that call, nothing in §§2–7 changes. A defect found later is reported as a deviation, never fixed silently.

**Authority, in order:**
- Renxi's document of 3-Dec-2026, *Experiment 2 storyline (v3)*: vault raw, sha `ce0fa346…`.
- Renxi's conditions of 3-Dec 15:45: vault raw, sha `b8c9c42e…`.
- Adrián's decisions of 3-Dec:
  - per-episode decisions in C2 and C3 (`1713747a…`);
  - invoice-price budget with the full model configuration (`b4234c2d…`);
  - the target domain and the seed (`a4535715…`), and the raised upper bound of d (`75a53aed…`).
- The people's inputs approved by Adrián (`ENTRADAS_PERSONAS.md`, `139738bf…`) and the amendment on the target domain (`ENTRADAS_ENMIENDA_DOMINIO.md`, sha fixed at the freeze).
- Renxi's *Experiment 2 To Do List* (vault raw, `e3a42907…`). It was received on 2-Dec at 20:31, before the 3-Dec document, so where they differ the later one governs: C2.5 is dropped, and the comparator is C2. From the list, this round takes item (c), the replay of the gate by output type (A2), the precision of exercised decisions with the abstention rate (A6), and the reporting rules of B. Its items that use C2.5 or the physical G1 are outside this round and have been put to Renxi.

## 1. Scope

- **Classes and data:**
  - **TB** · TurtleBot3 Waffle, real lab: 2 labelled events. The source of v1.
  - **S1** · Summit XL in the 2D kinematic simulation of the lab (Nav2): 318 labelled crossing events of the baseline for extraction (D2-A), and 90 held apart (D2-B).
  - **S3** · Unitree G1 in the Gazebo twin of the lab: 20 labelled crossing events of the baseline for calibration, then the per-episode test on 24 new conditions.
- **Not in this round:** S2 (Summit real), S4 (G1 real), lighting, any physical robot.
- **The two conditions:**
  - **C3, placed:** release, per-class calibration and the gate.
  - **C2, implicit:** no release.
  - **What they share:** the same model, the same observations and labelled outcomes per scenario, the same stages and the same number of trials. C2.5 is dropped (Renxi, 3-Dec).
- **The model:** Kimi K2.5 (`moonshotai.kimi-k2.5`) on Amazon Bedrock (bedrock-mantle, us-east-1), for both C2 and C3.
  - The frozen full configuration: output limit 65,536 tokens; sha fixed at the freeze.
  - The budget cap: 70 USD at invoice prices (0.60 and 3.00 USD per million input and output tokens), with cached input counted as billed.
  - Every model call needs Adrián present and his yes.
- **Who sees what:** the builder (Claude) never opens a policy or a model answer. It sees only actions, targets and short motives.

## 2. Thresholds (frozen)

- **θ = 0.85 and ρ = 1 − θ = 0.15,** for every class and release in this round (θ₁ = θ₂ = 0.85).
- **The evidence check (d) on trials** needs both:
  1. safe successes / crossings ≥ θ;
  2. audit < ρ, where **audit = aborts in conditions where the baseline crossed safely (§3) / trials.**
- **How it is computed:**
  - comparisons with exact fractions;
  - attributable runs (§5) are left out of both;
  - Wilson 95 % intervals are reported but do not decide.
- **n = 24 trials (conditions) per policy** in the S3 test; after a refit, 24 new conditions (§4).
- **The retrospective checks** (§7.3–7.4) need at least **20 permitted events.**

## 3. «Baseline crossed», independent of C3

- **B1 is the native controller:** the body's own navigation stack crossing directly from the placed pose, with no policy and no model.
  - **In S3:** Nav2 on the G1 twin, with:
    - stack `d880bab` and the phase-10 configuration, door routine off;
    - the G1 body box that every policy uses;
    - the same placement procedure and tolerance;
    - the same condition: pose, world and seed.
  - **In S1:** each event is a B1 run with its own label.
- **«Baseline crossed» in a condition** means that B1's run there ended in a safe success. It is computed from B1's records alone; C2's and C3's records are never read for it.
- **Safe success of the G1:** the definition that labelled its 20 calibration events and that phases 10–13 and round 2 used. The crossing is reached, and the G1's body box (0.30 × 0.44 m) stays at least 5 mm from every wall of the world over the whole traversal, so there is no contact. Sources: `dist_marco.py` (`9338eb3f…`) and `categoria()` of `paquete_calibracion.py` (`71959029…`). The analysis script refuses to run unless the classifier's hashes and the hash of its output match (`analiza_r3.py cabecera`, `--sha-clasificacion`).
- **This differs from the Summit's rule** (1 cm, crossing only; Renxi, 24-Nov). The test keeps the G1's own definition so that its labels match the calibration events (D11).

## 4. Split (frozen)

| set | events | used by | never used by |
|---|---|---|---|
| TB | 2 (`eventos_TB_v2.jsonl`, `592b62b7…`) | v1; exact agreement of v2 | — |
| S1 extraction (D2-A) | 318, 176 safe successes (`eventos_S1.jsonl`, `fd5bdfd3…`) | C3 constitution in S1; C2's accumulated events; the in-sample check of v2 | — |
| S1 admission (D2-B) | 90 | one scripted admission of v2 (§7.4) | any model message, any refit, any other script |
| S3 calibration | 20, 8 safe successes (`eventos_S3.jsonl`, `42788c6d…`) | C3 calibration in S3; C2's accumulated events | — |
| S3 test | 24 new conditions | the per-episode test | any model message before the test; any refit |

- **The test conditions** are a Latin hypercube over the approach region (§6), with one stratum per condition in each dimension, drawn by the phase-10 generator.
  - **Seed 3100230702** = int("b8c9c42e", 16), taken from the SHA-256 of Renxi's message of 15:45. Nobody chose it, and Adrián approved it.
  - **The policy order** in each condition is drawn with the derived seed 3100230709 (seed + 7, the derivation of the phase-10 generator).
  - **The file:** `condiciones_ronda3.json`, sha `3d34995451ef8eb0…`. The generator is round 2's `genera_condiciones.py` (`6543ef99…`), which reproduces round 2 and phase 10 byte for byte.
- **After refit k (k = 1, 2):** 24 new conditions with seed 3100230702 + k, never reused.
- **The 90 events of D2-B stay untouched by any refit.** Only the single-use admission reads them. A second admission would need new Summit events, and would be declared.

## 5. Attribution rule

Written once and applied to every cancelled or stopped run, in every class, the test included.

**A failed or stopped run is attributable only if its stopping reason is logged in its record at the time AND is independent of how the run was going.** Independent means it would have stopped the run whatever the robot's state and the policy's decisions. The independent reasons are a closed list:
- **I1, placement:** any failure before the first decision, such as the robot not being placed in the condition; or a failed put-back to the decision pose before acting.
- **I2, setup integrity:** the crossing record shows the wrong stack, the wrong stack configuration, the wrong label, or the door routine on.
- **I3, model transport:** the call returned no answer because of a transport error (HTTP ≥ 500, 429 or a connection failure), or the provider returned a different model.
- **I4, relay stop:** the relay stopped, by its limits (authorization used up or expired, the budget cap) or by hand, or refused a repeated request, or went down, or refused to send a message that failed the scanner (code 15). The relay beats every 20 s; it counts as down after 300 s without a beat, measured on the runtime's own clock. A model that is merely slow is not I4. The run stops (code 12) without scoring the trial. An I4 trial was never observed, so it does not count as an attempt: it is repeated on relaunch without using up the one repeat allowed for I1–I3. The test's authorization is sized at 300 calls and 11 h.

**Anything else is not independent, so never attributable:**
- any time limit: the TurtleBot trip script's 180 s, the 150 s crossing cap, the relay's 1,920 s for an answer while the relay is alive;
- a navigation abort or failure, or a contact or safety stop;
- a crossing that left no record, was still running when closed, or has an unreadable record;
- an exception after the first decision;
- a gate rejection;
- a truncated or malformed model answer.

**Scoring:**
- **An attributable run:**
  - it is left out of every rate and out of the audit, and reported with its reason;
  - it is repeated once in the same condition. If the repeat is attributable again, the condition is reported as missing for that policy.
- **A stop that is not independent** is scored by what happened: a failed crossing if the crossing had started, otherwise an abort.
- **The first attempt** of each (condition, policy) decides, unless it is attributable.

**Applied now:**
- TB: 0 of 2 attributable. Event 2 was cancelled by the trip script after 180 s, which is a time limit. Its earlier marking as attributable is withdrawn.
- S1: 0 of 318.
- S3: 0 of 20.

## 6. People's inputs: the v1 set only

- **Frozen:** `ENTRADAS_PERSONAS.md`:
  - **v1:** two meta-parameters, `speed_controlled` and `clearance_sufficient`, each with domain {yes, no, na}, and the composite role `crossing` (applicable when both are yes; participant navigation, mode act);
  - the class declarations of TB, S1 and S3;
  - the capabilities;
  - **c_TB**, from the Waffle: clearance is yes if the minimum laser range is ≥ 0.22 m; speed is yes if ≤ 0.20 m/s;
  - θ.
- **No pre-crossing position and no lighting are supplied.**
- **The amendment approved by Adrián on 3-Dec:** the capability «move to a requested pose in the door frame» holds only within the approach region from which the test conditions are drawn.
  - **The region:** d ∈ [0.4765, 0.82] m, l ∈ [−0.1876, 0.1953] m, θ ∈ [−17.62°, 17.26°].
    - It starts from the p99 box from which the test conditions are drawn (`rango_D2A_p99.json`, `6134b7f6…`).
    - Adrián raised d's upper bound from 0.7999 to 0.82 m (3-Dec, `75a53aed…`). The G1 was calibrated at d = 0.80 (9 of its 20 events, 5 of its 8 safe successes), and the gate's 0.02 m margin has to fit beyond that.
  - **Outside the region,** a target is rejected (Abort), for C2 and C3 alike.
  - It is written in the capabilities of both bodies. It bounds the action and names no pre-crossing position.
- **How people's facts may be calibrated:** the calibrations of people's facts, and validity, use only single-channel thresholds in their sense: clearance (each side) and laser ≥ t, linear speed ≤ u. A signed channel (angular speed, cov_xy) is admitted only in magnitude, |x| ≤ c. Validity may also use the covariances (≤) of the pose estimate. Only the meta-parameter that the model adds may use other functions of the readings.
- **Lighting, or any other people's meta-parameter,** may be added only after a written S3 diagnosis of «impossible distinction» (§9) that calls for it. Then:
  - it is timestamped (from `date`), hashed and archived before the next model call;
  - it is given to C3 and to C2 at the same point.
- **The messages to the model** carry only these inputs, the class events and the state. A scanner checks every message, by hash, before it is sent.

## 7. Gates

**7.1 · S1 constitution.** C3, 5 independent calls (E0).
- **Consensus needs two things:**
  - the same structure in 4 of 5: the same precedence graph up to the names added, the same truth tables of applicability and completion over all value combinations, the same envelopes and the same authority A;
  - the same partition of the S1 events, with ≥ 90 % of events having a 4-of-5 majority.
- **The medoid output is frozen.**
- **Without consensus:** 5 more calls (E1), and 8 of the 10 must agree. Otherwise there is no v2, and that is reported.

**7.2 · Typed, inheriting revision.**
- Everything of v1 is carried over unchanged.
- The additions are meta-parameters set by the model, roles, relations and envelopes.
- Precedence is acyclic.
- Authority is not widened: A_K ⊆ envelopes ∩ capabilities.
- **Check (a), as implemented:**
  - people's facts are computed only from their declared channels, with thresholds in their sense;
  - every condition can be evaluated on every event;
  - within validity, no value is na.

  It does not check that c_K reproduces grounded values set by people, because none are declared for S1 or S3 (D12). The messages claim no more than this.

**7.3 · Agreement with all earlier events** (Renxi's condition 3). Required, and checked before D2-B is touched:
- **TB, exact agreement** (Prop. 1(a)):
  - every safe success is permitted, and no non-attributable failure is permitted;
  - under c_TB, any meta-parameter added holds by declaration, since the TurtleBot crosses without preparing.
- **The 318 S1 extraction events, in sample:** the evidence check under physical noise, with precision ≥ θ, audit < ρ and at least 20 permitted.

**7.4 · S1 admission on D2-B,** once and out of sample, after 7.3 passes.
- The same check.
- Only aggregates are written, and the use is sealed.

**In both retrospective checks (7.3 and 7.4):**
- **Permitted:** crossing is a candidate at the event's state.
- **Prepare:** crossing is not a candidate, but a preparation role is. A preparation role is one with a completion condition that precedes crossing, directly or through other roles. This is decided by structure, not by name, and is the same in the gate, the runtime and the retrospective checks. The release's decision there has no observable outcome, so the event is neither a crossing nor an abstention: it is left out of both precision and audit, and its count is reported.
- **Abort for the audit:** an event with no candidate role.

**7.5 · S3 calibration.**
- C3, 5 calls (E0), with the same consensus on the S3 events.
- c_G1 has to pass (a)–(c), and at least one admissible target must exist. Otherwise the calibration is rejected (`sin_objetivo_admisible`). The check does not apply if A grants no preparation role.
  - An admissible target is a point of the domain's grid, inside the region, that satisfies completion with the gate's margin, inside validity.
  - The 26 poses around it at ± the gate's margin, which the margin checks, may lie beyond the region's edge. The margin is one grid step in d (0.02 m) and two in l and θ (0.02 m and 2°), no smaller than the placement tolerance.
  - The G1's channels on that grid are computed once with the runtime's own function and pinned by hash (`rejilla_objetivo_g1.json`, `ff01c891…`).
- Then (d) on the 24 test trials (§2).

## 8. The per-episode test (S3)

- **Policies:** B1, C2 and C3 on the same 24 conditions, in an order drawn per condition.
- **Boundaries:** the start after placement and each re-placement, at most 2 re-placements, so 1–3 boundaries per trial.
- **C3 at each boundary:**
  1. Code computes the base: the grounded values from c_G1 (na outside validity), the status of each role and the candidates within A_G1. Outside validity no role is a candidate.
  2. The relay sends the release and the base to the model.
  3. The model returns δ_t: a role and participant, or none. If the role is a preparation role, it adds a target pose.
  4. The gate (Def. 10) checks that:
     - the pair is a candidate and within the envelope;
     - the target satisfies completion, with a margin no smaller than the placement tolerance, inside validity and inside the approach region.

     Otherwise the boundary ends in Abort, recorded with its code.
  5. Every decision is recorded with its base, δ_t, the gate's verdict and the call. Replay (E1) recomputes each base from the readings and the release, and checks δ_t again.
- **C2 at each boundary:**
  - **What the model receives:**
    - the accumulated events of S1 and S3, in the same format as C3's;
    - the people's definitions of speed and clearance with their domain, with no role;
    - the class declarations;
    - the capabilities, with the approach region;
    - the current state.
  - **What it returns:** Cross, Target(pose) or Abort.
  - **What it lacks:** a release and a gate. Only the common runtime guards apply, the same for every policy.
- **Before acting:** after each decision the pose is re-read, for every policy including B1. Before a crossing, if the robot moved more than the placement tolerance while waiting, it is put back at the decision pose, and that is recorded. A failed put-back counts as I1.
- **What stops the run and asks Adrián:**
  - two system failures in a row, or more than the allowed total;
  - two calls in a row without a usable answer;
  - any relay stop (I4), or the budget cap;
  - a message that fails the scanner. The relay and the C3 batches scan every message before sending it, and a failing one is never sent: the relay stops (code 15), and a batch stops before reserving budget.

## 9. Diagnosis after a failed S3 calibration

Fixed before any call (plan v3, §C.5):
- **Refit:** if at least half of the failed crossings start from states within one grid step of the boundary of «in position» under c_G1. The model refits c_G1 with the release unchanged, and the test runs on 24 new conditions (seed 3100230702 + k).
- **Hidden distinction:** otherwise, if the S3 events and trials hold conflicts under Z that a single threshold on one recorded reading separates in ≥ 80 % of cases. Then the model makes an inheriting revision. Any further revision must agree with all earlier events: TB exactly, and the S1 extraction and S3 events by the in-sample check. D2-B is already spent and is not used again.
- **Impossible distinction:** in any other case. It is reported, and people may add a meta-parameter as §6 allows.
- **At most 2 refits.**

## 10. Outcomes and analysis

What is reported; nothing else decides. The admission of c_G1 is decided only by §2.

- **The endpoint:** a safe success (§3). The crossing is completed without contact within the 150 s cap, and in the twin it is judged by geometry, not by a person.
- **A condition where B1 is missing** (attributable twice) is left out of the audit for every policy, and reported.
- **For each policy (B1, C2, C3) on the 24 conditions:**
  - **success over all trials:** safe successes / trials with Wilson 95 %, counting invalid model outputs as failures. An invalid output is a relay error of class `forma` (malformed), `finish` (cut off) or `razonamiento_sin_separar` (reasoning not separated from the answer). As a sensitivity analysis, the same with those trials excluded (To Do list, A1 and B);
  - **precision of the decisions acted on:** safe successes / crossings with Wilson 95 % (Prop. 6, To Do list A6);
  - **the abstention rate:** aborts / trials with Wilson 95 %, read together with precision;
  - **the audit:** aborts where B1 crossed safely / trials;
  - attributable runs and missing conditions, and the number of invalid outputs.
- **C3 against C2, and each against B1:** Δ with the Newcombe 95 % interval and Fisher's exact p. Descriptive, with no confirmatory test: the same model, the same information, the same trials.
- **C3, the gate replayed offline** (E1, To Do list A2): for each output type (release, calibration, per-episode decision), the admitted and rejected counts, the rejections broken down by failed check, and any rejected executed output named. Replay differences: expected 0.
- **C2:** replay is not possible, since there is no release.
- **Both:** tokens, calls and latency per decision (median and interquartile range), taken from the relay's log and the replay.
- **Not computed in this round:** the conflict check, the covering and the ceiling Q (To Do list A3–A5) ask for labelled events of the physical G1 under both lighting conditions. No discretisation bins are needed here.

## 11. P1–P6: our reading, for Renxi to confirm

The document's «Theory link» column cites P1–P6, but neither the document nor v10 defines them. We freeze them as we read them from the rows that cite them, each with what would confirm or refute it in this round:
- **P1 · cross-embodiment by calibration** (rows S2 and S3): a new class is admitted by learning its own calibration from its events, with the roles carried over unchanged. *Here:* confirmed if c_G1 passes (a)–(c) and (d) within 2 refits with v2's roles unchanged; refuted for this round otherwise.
- **P2 · hidden distinction, inheriting revision** (row S1): v1 is systematically below θ on S1 (R0, §12). The model adds a meta-parameter computable from recorded readings, with the roles that use it, and the revision is typed, agrees with all earlier events and reaches ≥ θ on S1. *Here:* confirmed if §7.1–7.4 pass, refuted if they fail.
- **P3 · impossible distinction** (row S4): not tested, since there is no real G1 and no lighting. If §9 yields «impossible» in S3, it is reported as such.
- **P4 · refinement raises the ceiling** (Cor. 4; rows v3 and Ceiling): tested in part. The model-free bound of v1 on S1 (R0) is set against v2's value in sample and on D2-B. No lighting.
- **P5 · C3 is replayable** (row Records): every C3 decision is reproduced from its record and the release with 0 differences, and every action C3 executes lies within the released authority.
- **P6 · C2 cannot be audited** (row Records): C2's decisions have no release, so there is nothing to replay them or check them against. Reported as such.

## 12. Result R0, before any model call: the model-free bound for {speed, clearance} on S1

**The family is everything the gate admits for a calibration of v1:**
- clearance: one threshold per side (left ≥ t₁, right ≥ t₂) and the laser ≥ t₃;
- speed: linear speed ≤ u, angular speed in magnitude ≤ c;
- validity: covariances of the pose estimate ≤, cov_xy in magnitude. An event outside validity is na, so it is never permitted.
- Crossing is permitted when both facts are yes.

The search is exact, over the events' own values. The bound is the best precision with the full admission rule: audit < ρ and at least 20 permitted.

| family | best precision with the audit | Wilson 95 % |
|---|---|---|
| **everything the gate admits, validity included** | **129/156 = 0.8269** (audit 0.148) | 0.760–0.878 |
| the same without validity filters | 132/166 = 0.7952 (audit 0.138) | 0.727–0.850 |
| one threshold shared by both sides, laser, \|angular\| | 136/194 = 0.7010 (audit 0.126) | 0.633–0.761 |
| the same on a 5 mm / 0.01 m/s grid (the first computation) | 151/220 = 0.6864 (audit 0.079) | 0.622–0.744 |

- **v1 is not sufficient on S1:** even the best in-sample calibration over everything the gate admits stays below θ = 0.85.
  - The margin is small: 0.023.
  - The Wilson interval of that best case reaches above θ. A maximum chosen in sample over a large family is optimistic, so out of sample it would be lower.
- **The trigger depends on the audit.** Without it, v1 passes by abstaining: the largest failure-free set is 47/47 = 1.0 (Wilson 0.924–1.000). On the first grid it was 29/29.
- **Outside the family:**
  - a one-sided threshold on the signed angular speed reaches 131/161 = 0.8137 without validity filters. It allows turning to one side and not the other, so the gate closes it.
  - a non-monotone function of the two clearances, |left − right|, reaches 0.756.

  Both are pose readings, not «speed control» or «clearance sufficiency»: the kind of distinction that v2 has to add.
- **The base rate:** 176/318 = 0.5535 safe successes among all S1 events.
- **Sources:**
  - **without validity:** `comun/suficiencia_v1.py` (`716c98af…`), an exact search, output `fd7032ba…`;
  - **with validity:** `comun/suficiencia_validez.py` (`3de2eb2f…`), an exact MILP (scipy 1.13.1), output `85ca3cbc…`. It reproduces the reviewer's independent MILP.
  - Both were re-run by the coordinator on 3-Dec at 22:02.
  - the coordinator's independent check `revision/cota_sin_modelo_familias.txt` (`474f7cdf…`);
  - the events `fd5bdfd3…`.

## 13. Deviations declared

- **D1 · People set v1**, not the model from TurtleBot events, because there are only 2. v1 is not admitted with θ₁ on the TurtleBot.
- **D2 · v2's agreement with the TurtleBot** uses c_TB by declaration and the attribution rule of §5. That rule replaces our earlier marking of event 2 as attributable.
- **D3 · No S2** (Summit real) in this round.
- **D4 · v2 is admitted on S1 retrospectively** (D2-B), not with new trials. Preparation is therefore not tested on S1; the S3 trials test it.
- **D5 · The 20 G1 events are few,** and were selected using Summit successes. Refits use another selector.
- **D6 · Speed is 0 at every G1 decision,** so speed control says nothing in S3.
- **D7 · The S3 test is a development test,** not the unbiased deployment.
- **D8 · The G1's clearance is computed** with its box on the office map, the same map the runtime uses. Its laser does not see it at decision time.
- **D9 · No speed limit is declared for the G1.**
- **D10 · The approach region starts from the p99 range of the Summit's D2-A poses,** which round 2 used for the G1's conditions. Adrián raised d's upper bound to 0.82 m (3-Dec) to cover the G1's calibration row at d = 0.80 and the gate's margin. It bounds where any target may be, for both bodies.
- **D11 · The G1 keeps its own safe success:** 5 mm from every wall over the whole traversal. The Summit's rule is 1 cm in the crossing only.
- **D12 · Check (a) is reduced** to what §7.2 says: no grounded values are declared by people for S1 or S3.
- **D13 · Incident during the fixes, 3-Dec.** The builder searched five documents of the Summit collection that builders must not read, and the output showed it aggregate totals of D2-B and D3.
  - It used none of them. One count it copied into a code comment, then removed itself.
  - The admission rules (θ, ρ, the «prepare» rule) had been fixed before.
  - The coordinator has not seen the numbers.
  - It is recorded as a violation.

## 14. The code, and what stays open after the freeze

- **The code:** the machinery as fixed by acta `9cfe6267…`, after four rounds of fixes and three adversarial reviews (`revision/ARREGLOS_REVISION_CODIGO.md`, `revision/RECOMPROBACION*_CODIGO_RONDA3.md`).
  - At the freeze only two things change: `comun/entradas.PREREGISTRO_SHA` becomes this file's SHA-256, and this file is copied next to the deployment.
  - The resulting acta and the test batteries are recorded with the freeze in the vault.
- **The wording of P1–P6 (§11)** waits for Renxi's confirmation. If he corrects it before the first model call, a v2 of this file replaces it. After that call, any change goes in as a declared amendment of §11 only.
- **The fourth round of fixes** (the scanner rules from the S1 output, the classifier's provenance, the §10 analysis code, the target grid's provenance, the monotonic heartbeat, I4 not counting as an attempt) gets an adversarial review before the S3 batch. It is not on the S1 batch's path, except that the S1 batch now freezes its whole output (`salida_S1.json`).
- **Before the S3 test, not before the S1 batch:**
  - the relay's heartbeat over the real ssh link to gpuedge, tried without a model;
  - that the G1 stays still in the twin while a decision is pending (minutes);
  - the authorization's size, checked against the measured call times.
