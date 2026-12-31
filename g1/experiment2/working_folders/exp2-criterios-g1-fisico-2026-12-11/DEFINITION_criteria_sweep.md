# Physical G1 · recorded events · sweep of criteria and external parameters · definition

Written 11 December 2026, 17:45 CET, before `barrido.py` was written or run. Origin: Renxi, 11 Dec, who said that different criteria lead to different expectations, that criteria can be combined to see what comes out, that there is no harm in trying different criteria, and that there are a few hundred data points and 10–15 parameters to play with.

**What this is.** An exploration on the 136 recorded physical G1 events (`eventos_G1_fisico.jsonl`, hash `dbc42684…`). No new run, no model call, no robot. Every row is a count on data that were also used to look for the row, so no row is an admission: a row says what the recorded data hold under that choice of parameters. With some thousands of rows, some will look good by chance.

**Already known when this was written (post hoc):** 117 of 136 crossed; safe by the plan's two labels 38 and 108; light by the operator 89 adequate and 47 inadequate; adequate light 20 of 89 and 74 of 89; the marginal counts of contact, detector, direction, session date and "judgement recorded" printed today.

## Parameters played (sheet 1, every combination)
1. **Success criterion** (8): crossed · crossed and detector = 0 · crossed and detector ≤ 1 · crossed and no contact recorded · crossed and (no contact recorded, or contact marked doubtful) · crossed, no contact recorded and detector = 0 · the plan's primary label (6 Dec) · the plan's second label (6 Dec). An event whose detector count is missing fails the detector criteria.
2. **Events used** (2): all · only those with a human judgement recorded.
3. **Lighting rule and subset** (17): no rule (all) · operator's words: adequate, inadequate · contract threshold: adequate, inadequate (events without it are left out) · lighting number ≥ T and < T, for T = 70, 80, 90, 100, 105, 110 (events without the number are left out).
4. **Direction** (3): both · A to B · B to A.
5. **Period** (3): all · August and September · November.
6. **θ** (2 columns, not rows): 0.80 and 0.85.

For each row: events, safe, rate, exact Clopper–Pearson one-sided 95 % lower bound, one-sided Wilson bound, and whether the Clopper–Pearson bound reaches 0.80 and 0.85.

## Sheet 2: one threshold on one reading
For 4 criteria (crossed and detector = 0; crossed and no contact recorded; plan's primary; crossed) × lighting (no rule; operator's adequate) × direction (both, A to B, B to A): the region "reading on one side of a threshold", for minimum clearance ≥ h, speed ≤ v and |lateral offset| ≤ x, with the threshold at every observed value. Rows with fewer than 10 events are not listed. Events without readings are left out. Same columns.

## Checks (if one fails, nothing is reported)
- 136 events; file hash; plan's labels 38 and 108; adequate light 20 of 89 and 74 of 89 under the plan's labels.
- Bound function: 21 of 22 → 0.8019; 49 of 50 → 0.9086; 19 of 19 → 0.8541; 14 of 14 → 0.8074.

## What is reported
All rows in an Excel file. In the summary: how many rows reach 0.80 with at least 14 events, and which they are, grouped by criterion; the best row of each criterion. One count, by Claude; a second model recounts from this definition before anything goes to Renxi as checked.
