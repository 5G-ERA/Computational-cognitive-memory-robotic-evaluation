# Experiment 2 · Round 3 · Amendment (DRAFT, not numbered, not signed): the same chain with two more models

**Applies to:** the frozen preregistration v1 and Amendments A1–A25. None of them is edited.
**Drafted:** 2026-12-14 09:23 CET by the builder, before any call of the chain to the new models. It is valid only when Adrián or Renxi accept it.

## Why

- The preregistration (§1, "The model") names one model, Kimi K2.5, for C2 and C3.
- Renxi, 13-Dec: several LLMs can also be tried, as in Experiment 1, and he said to go ahead; the CCM is not about performance but about consistently beating the raw LLM; the comparison is against C2.
- GPT-5.6 Terra is not available on the account (probes of 28-Nov and 13-Dec). DeepSeek V3.2 and Qwen3 235B answered (13-Dec, HTTP 200).

## What changes

1. **Two more arms.** The chain of the round is run again, once per model, with DeepSeek V3.2 (`deepseek.v3.2`) and Qwen3 235B (`qwen.qwen3-235b-a22b-2507`), same endpoint and same full configuration as Kimi. Each model is its own arm for C2 and C3. Kimi's arm is not rerun.
2. **Same inputs.** Each model receives the same task message Kimi received (same bytes) and the same labelled events. Each arm freezes its own release and its own calibrations; the fixed hashes of Kimi's are not reused for another model.
3. **The four choices Renxi agreed on 13-Dec:**
   - test conditions: the same 24 simulated G1 conditions that Kimi saw;
   - threshold: a single value, 0.85;
   - each model also repeats the Summit simulation test of 50;
   - one attempt, which is reported; a repeat only for a transport or format failure, and the repeat is declared.
4. **Success criterion for the G1:** only whether the robot crossed or not (Renxi, 13-Dec). Builder's reading: it applies to the simulated and to the real G1.
5. **Separate outputs.** Each arm writes to its own folders. Nothing of Kimi's arm is overwritten.
6. **Budget.** Cap of the book: 160 USD (Adrián, 13-Dec). Prices and reserve per call stay those of the book.
7. **Price check of the harness probe.** The probe's old check compares the book's price with GPT-5.6 Terra's. For the new arms it is replaced by the round's own rule (the book's prices rule), as the round already does since 3-Dec. Approved by Adrián on 14-Dec.

## What does not change

- Every model call needs Adrián present and his yes.
- The builder never opens a policy or a model answer.
- θ = 0.85, the labels, the stages, the number of trials and every other rule of the round.
- D3, D4 and the 90 held-out events stay closed. The Summit test of 50 with Kimi is not rerun nor re-evaluated.

## Open, for people

- The number of this amendment (a draft "A26" of 12-Dec exists and is out of date).
- **Qwen3 235B's configuration.** Harness probe of 14-Dec: with the full configuration (reasoning effort high) the endpoint gave no answer in 1,800 s (09:12–09:42); without the `reasoning_effort` field (variant `sin_reasoning_effort`, everything else equal) it passed in 1 s (09:59). DeepSeek V3.2 passed with the full configuration. Whether Qwen3 235B runs the chain with that variant, declared as a difference from Kimi and DeepSeek, is for Adrián or Renxi to accept.

## Acceptance

- **Adrián, 2026-12-14 10:02 CET:** answered yes when the builder asked whether he accepted the draft amendment for the new arms and whether to launch the DeepSeek V3.2 fit on the Summit, up to 45 calls. Accepted before the first call of the chain to a new model. Still without a number; Renxi has not read it.
