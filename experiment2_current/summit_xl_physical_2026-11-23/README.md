# Physical Summit XL · frozen records of 23 November 2026

Seven frozen records at the aligned pre-entry point: `T10` and `T12`–`T17`.
They are seven of the eleven frozen stops that Supplementary Note 4.7 reads
against each model's release. `T09`, `T11` and `T18` have only their chained
record (`salidas/registro.jsonl`), with no frozen cut: the reading rule counts
them and leaves them out.

The folders are laid out as the records of 10 November; the table of files is in
[`../summit_xl_physical_2026-11-10/README.md`](../summit_xl_physical_2026-11-10/README.md#what-each-folder-holds).
The shadow that wrote them is in
[`summit_xl/experiment2_real/shadow_recorder/`](../../summit_xl/experiment2_real/shadow_recorder/).

| | T10 | T12 | T13 | T14 | T15 | T16 | T17 |
|---|---|---|---|---|---|---|---|
| Frozen cut | yes | yes | yes | yes | yes | yes | yes |
| Separate command listener | zero commands | zero | zero | zero | zero | zero | zero |
| Outcome group in Note 4.7's reading rule | crossed, laser-guided controller | did not cross, robot's own navigation | same | same | same | same | same |

The listener's verdict in each file is `CERO_ORDENES_DE_LA_SOMBRA`. The outcome
groups are those of the reading rule, written before any value was read:
[`DEFINITION_recorded_real_Summit_states_against_the_releases.md`](../../g1/experiment2/working_folders/exp2-otros-llm-2026-12-13/real_replay_2026-12-15/DEFINITION_recorded_real_Summit_states_against_the_releases.md).
The crossing goes with the controller of that run: none of these runs used B1
or v1.1.

No room-conditions file was written on this day.

**Not included:** the shadow safety node's log, the executor's log, the traces,
the actuation log and the other files of each traversal folder. Field names and
log text inside the records are in Spanish.

Each file is a byte-for-byte copy of the file in the working folder on
31 December 2026; [`../MANIFEST.json`](../MANIFEST.json) gives its SHA-256 and
its source.
