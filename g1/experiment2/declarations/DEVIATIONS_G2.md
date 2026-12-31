# Experiment 2 · 04_notes · deviations from the template (G2)

Prepared by Claude for Adrián, written 11 December 2026, 00:42 CET. Each line: what differs, when, and its cause as the record has it. Sources: the 25 amendments to the pre-registration of round 3, the deviation note of the test of 10 Dec, and the template (`00_ccm_template`). The amendments were each written and frozen before the calls or runs they governed, except where a line says otherwise.

## A · Rules that changed after the pre-registration (6 Dec 12:43)

| # | Deviation | When | Cause on record |
|---|---|---|---|
| 1 | The task text for the Summit step got an instruction to be conservative, reworded twice (A1, A2, A3). | 6 Dec 14:57 to 15:03 | Renxi's instructions, after the first attempt gave no release. |
| 2 | An evaluation tool was given to the model, then fixed, then given a training bar; one frozen answer replaced a 4-of-5 vote (A4, A5, A6, A7). | 6 Dec 15:33 to 18:59 | Attempts S1b to S1d gave no release; a defect of the tool (A6). |
| 3 | The Summit step examines the stability of the added role, not the coverage of the events; the retrospective audit no longer decides; the first answer that works is used (A8, A9, A10). | 7 Dec 10:37 to 10:44 | Renxi's instructions. |
| 4 | The admission on the 90 held-out events, planned in the pre-registration, was dropped (A8). | 7 Dec | Follows from A8. The 90 stayed sealed until 11 Dec (line 24). |
| 5 | Wording and checks of the task changed three more times (A11, A12, A14). | 7 Dec 11:12 to 12:29 | Our own adversarial reviews, before any call. |
| 6 | A12 told the model the distinction; A13 replaced it. No call was made under A12. | 7 Dec 12:08 | Coordinator's error, reported before any call. |
| 7 | **The release rule changed after the answers existed (A15):** from at least 22 events permitted to cross to at least 16 events in the role's region. The third answer of attempt S1e, rejected under 22, was admitted under 16 with no new call. | 7 Dec 15:51; release 16:11 | Renxi gave 16 with the counts 16 and 12 in front of him (D37). His reading (10 Dec): the value 16 came from the simulation and is not an external human intervention. |
| 8 | The G1 simulation is admitted by at least 16 new crossings with no failure, and the same 24 trials serve the admission and the comparison with C2 (A16). | 7 Dec 15:57 | Decided by Adrián; Renxi was asked and had not answered. |
| 9 | Budget cap raised from 70 to 110 USD (A17). | 7 Dec 16:02 | Adrián's decision. |
| 10 | **Blindness breach:** the coordinator printed the names and meanings of what v1.1 adds, not its numbers (A18, D43). | 7 Dec 16:13 | Coordinator's error; declared the same day. |
| 11 | A trial that is cut is never repeated in silence, and is scored by what its records show (A19, A20). | 7 Dec 23:10 and 23:52 | Written before the test, for the case of a loop that dies. |
| 12 | A computed margin from the measured localisation error was declared, tried once (attempt S1f) and withdrawn; the measurement error was a new input to the model (A21, A22, A23). | 8 Dec 12:01 to 16:26 | Renxi's request for a computed gate; S1f gave no release; Renxi then asked to finish the pipeline with the simple form. |
| 13 | **A rule changed during the test:** a comment over 200 characters is cut, not rejected (A24). The two trials already lost (C01, for C2 and C3) stay as aborts. | 8 Dec 17:35, after the first condition | Two answers of the model had been rejected on form. Decided by Adrián. |
| 24 | **The 90 held-out events were used once for the distinction ceiling, not for the admission of v1.1** (A25). The pre-registered admission on them (§7.4) is given up; prediction P4's clause on them is not computed. The ceiling was computed with two cell definitions, both written before the opening. | 11 Dec: amendment 09:29, pass 09:55 | Renxi's specification of 10 Dec (B6 and its data-use table); Adrián's decision of 11 Dec. |
| 25 | **θ lowered from 0.85 to 0.80 for every test run from 11 Dec.** It was declared after the G1 simulation test had been seen (21 safe of 22, bound 0.802). Results before this date stay against 0.85 and are not read again at 0.80, so no admission changes. | 11 Dec 13:43 | Renxi's decision. Reason: the cost of a failure under supervision (Renxi's example, confirmed by Adrián on 11 Dec). |

## B · Differences between the record and the specification of 10 Dec

| # | Difference | Cause as we see it |
|---|---|---|
| 14 | **Attribution.** The specification speaks of a capability or grounding fault; the people's inputs of 3 Dec used the same words. The pre-registration replaced it with a closed list of setup and transport faults (D2). Under the list no failed crossing is attributable. | Our choice on 6 Dec, to keep attribution checkable by code. It decides B3. |
| 15 | **What v1.1 adds.** The frozen file lists one added item as a meta-parameter set by the model, with the roles that use it. The specification says that the distinctions stay the same and the roles are extended. | The schema of round 3 (pre-registration §7.2; A13). Renxi, 9 Dec: it is a label for the derived pre-crossing role. The file was not changed. |
| 16 | **Bounds.** The protocol used Wilson. Since 10 Dec every bound is exact Clopper–Pearson, with Wilson next to it. One decision changes: the release rule (16 of 16: 0.855 Wilson, 0.829 exact). | Renxi's note of 10 Dec. |
| 17 | **The test before release was on fitting data.** The separate test (50 new trials, 49 safe) came on 10 Dec, after the release. | The release rule of A15. |
| 18 | **Classes that acted were not admitted.** C3, C2 and B1 ran the G1 simulation test while that class was under its admission test, which it did not pass (21 safe of 22 crossings). | A16 (line 8). |
| 19 | **v2.0.** No release file, no date, no S3 diagnosis of "impossible distinction" (which the pre-registration asks before people add a meta-parameter). Lighting comes from the analysis of the physical G1 events. | Not done yet. Open on our side. |
| 20 | **No deployment records under v2.0.** Group A is computed on the G1 simulation test under v1.1. | Follows from 19. |
| 21 | **Success rules differ by class.** G1: 5 mm, whole traversal. Summit: 1 cm, at the crossing. | Each class kept the rule of its own recorded events (D11). |
| 22 | **Simulators.** The Summit twin is a 2D kinematic bench with the real Nav2 and AMCL, not Isaac Sim. The G1 twin runs in Gazebo 11 (Gazebo Classic) with the ROS 2 Humble Gazebo packages: read on 11 Dec, twice, from the build history of its image `g1sim:humble`; the simulator was not started to confirm. | As built. |
| 23 | **Freeze time.** Earlier notes give 16:16 for the freeze of v1.1; the freeze record says 16:11:25. The declaration of the test of 10 Dec carries 16:16 and is frozen, so it is not edited. | Our error in copying the time. |

## C · Incident in the test of 10 Dec
- **Deviation 1** (written 10 Dec 14:37, before any evaluation): a second loop was started by mistake next to the first one and stopped after about 40 seconds. No trial of its block reached the trial stage. A sensitivity count without the affected block is in that test's folder.

## Not deviations, listed so they are not missed
- The 18 Sep and 29 Oct real Summit runs were not part of the Experiment 2 collection (session sheet).
- The frozen B1 had not run on the real robot by 10 Dec.
