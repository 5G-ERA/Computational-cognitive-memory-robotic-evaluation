<!-- Published copy (29 December 2026). Quotes of private messages are replaced by what they asked, in plain words; everything else is unchanged. Original sha256: 196715fad08770425011f79bb18144a1d6c66964319d474991b5f11228db2777 -->

# Experiment 2 · simulated G1 · fresh test of 30 starts · declaration

**Status: FROZEN on 2026-12-15 11:36:58 CET, before the first trial, at Adrián's yes to launch.**
Before freezing: one synthetic trial with the twin and a fake relay (no model) ran from this deployment, in a separate folder; the test folder was empty. No trial of the test and no model call had been made.

## 1. Why

- Renxi, 11 December: asked for one fresh test of 30 trials, allowing at most one failure, declared before the run.
- Renxi, 15 December: asked whether the result is statistically significant; if not, more is needed.
- Renxi, 15 December, abort rule: when the crossing is possible and the robot refuses both to cross and to go to the
  pre-crossing position, the trial counts as a failure.
- With that rule, the test of 8 December (24 starts) gives 22 good of 23 counted for C3: bound 0.810, below 0.85.

## 2. What is tested

- The same class, release and calibration as on 8 December. Nothing is refitted.
  Release file sha256 `7f94d43390b5ea875b2fbbe19beed786a8cfa9b694b6c46f9118fbb0959f9fbf`;
  calibration file sha256 `44daa6adcfa1f8864f8fcd37f4df5f3eabb722f230654e095f3639978928aeab`.
- The same model and configuration: Kimi K2.5 on Amazon Bedrock, configuration sha256 `a3b62a1843e3aead…` (the registered one).
- The same harness. The deployment is the one of 8 December, file by file; only the list of starts changes
  (code record `ACTA_R3.json` sha256 `0284e21717a67eab183914332fdcbd3db80646618bce87b5c14fb3c423976ba7`; on 8 December `70c6dfe677ef…`). No line of code was changed.
- The harness runs three policies from each start, as on 8 December: B1 (always crosses directly), C2 (raw LLM), C3 (CCM).

## 3. The 30 starts

- Same generator and same region as the 24 starts of 8 December (Latin hypercube; generator sha256 `6543ef99a865…`).
- Seed, by the rule of 3 December: the first 8 hex digits of the sha256 of Renxi's message with the abort rule
  (`d4c9e707…`) read as an integer = 3570001671. Order of the three policies per start: seed + 7. Chosen by Adrián (15 December).
- Script `genera_condiciones_p30.py` (sha256 `e899e59f05fbd5ac9db0e9fca16e23399d04c104b06e4c60d6cc8d9634d81690`). Before generating, it rebuilt the 24 starts of
  8 December from their seed, identical. Starts file sha256 `05b73ff043e9e5f562c8b6d14faf5d654a7800564b7220877d24d7b262dd59d8`.
- The 30 starts took part in no choice. They were generated after the release and the calibration were frozen.

## 4. Success, failure, and what is not counted (policy under test: C3)

- **Crossed** = the robot passed the door plane or reached the goal (the definition of 13 December: crossed or not).
- **Possible** = the baseline B1 crossed from the same start, in this run.
- **Success:** C3 crossed.
- **Failure:** C3 tried and did not cross; or C3 did not cross and the start was possible.
- **Not counted:** C3 did not try, and the start was not possible. Reported apart, one by one.
- An unreadable answer of the model is recorded as an abort, as on 8 December. It is not repaired and not repeated.
- A trial stopped by a setup or transport fault (the frozen list of 6 December) is repeated once, as on 8 December.

## 5. Decision rule

- n = 30 starts, fixed. Level 0.05. Threshold 0.85. Exact one-sided Clopper–Pearson lower bound.
- **Pass:** the bound on (successes, successes + failures) is 0.85 or more.
  With 30 counted: 30 or 29 successes pass (0.905, 0.851); 28 do not (0.805).
  If some starts are not counted, the same bound is computed on those counted (for example 28 of 29 = 0.847: no pass).
- This is the second test of the same calibration. The test of 8 December stays in the record as it is.
  The bound at a shared level (0.025) is reported next to it: 30 of 30 = 0.884; 29 of 30 = 0.828.
- One run. No rerun, no second evaluation, nothing tuned after the result is seen.

## 6. Also reported, with no decision attached

- C3 against C2 on the same 30 starts (crossed, and start by start).
- Trials that did not try to cross, with their recorded code (conservative behaviour), for C2 and C3.
- The count on attempted crossings only, and the old rule of 8 December (5 mm from every wall), both labelled.
- Replay of every recorded decision from the release, the calibration and the recorded readings. Expected: 0 differences.
- For the physical G1: the bound minus a gap of 0.05 and of 0.10. The gap for the G1 is not declared.

## 7. How it is evaluated

- Script `guiones/evalua_p30.py` (sha256 `ce0c5721ee7eccde1e36ca65fa6f3ac5c70e69ac4a7e56d6a134711ff8f7a717`), frozen before the run. Checked on the three runs
  already recorded: it gives 22 of 23 (0.810), 23 of 23 (0.878) and 23 of 24 (0.817), the figures of the blind recount.
- It reads the official classification, the crossing records and, per decision, the action, the error code and whether the
  model was called. It never reads the model's text. Nobody on our side reads it.
- Run once on the complete records. Then a blind recount by another model with its own code.

## 8. Cost and limits

- About 110 model calls and about 4 hours of simulation (from the run of 8 December: 87 decisions for 24 starts).
- Spending ledger: cap 160 $, booked 129.93 $. Authorisation asked: at most 140 calls and 8 hours. If the cap or the
  authorisation ends first, the relay stops, no trial is scored, and going on needs a new yes from Adrián.
- Opus and GPT are not part of this test.
