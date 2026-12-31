# Deviation 1 · the first start pointed at the old relay folder · written 2026-12-15 11:43 CET

**What happened.** The harness has the relay folder fixed in its code (the folder of 8 December on gpuedge). The relay on the Mac was
listening on the new folder of this test. The loop was started at 10:37:16 GMT, began start C01 with policy C3, and wrote its
first request into the old folder, where nobody answered.

**What was done.** The loop was stopped (SIGTERM) at 10:38:49 GMT, before any answer and before any model call.
The unanswered request was moved aside (`~/exp2_g1_p30_prueba_op/peticion_sin_atender_del_primer_arranque/`). The relay files of
8 December were renamed to `relevo_del_8dic` (175 files, untouched; a copy with hashes is on the Mac). The old path now links to
the new relay folder. No line of code was changed. The loop was restarted at 10:40:09 GMT.

**How the harness scored it (its own frozen rule, A19/A20).** Trial C01 · C3 was cut before its first decision: a setup fault,
attributable, repeated once. The repetition is the trial that counts. Its single allowed repetition is now spent: a second
attributable fault on C01 · C3 would leave that pair with no data.

**What it does not change.** Starts, release, calibration, rule, evaluator, declaration. No result had been seen.

**Why it was not caught.** The trial without a model was run with an explicit relay folder, so the fixed path was not exercised.
