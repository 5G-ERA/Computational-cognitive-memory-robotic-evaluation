# Test of v1.1 on the simulated Summit · Deviation 1 (incident during the run)

Written: 2026-12-10 14:37:04 CET (Mac clock, from `date`), BEFORE any evaluation and without opening any outcome. By Claude (agent).
Adds to the frozen declaration (sha256 0508b606…); changes none of its rules.

## What happened (Claude's error)

At 14:30 CET I queued blocks 25–40 to start "when the running loop ends", but I gave the wrong process ID, so a
second loop started at once, next to the first one. It began lot 25 on benches 1 and 2 of each machine. I stopped it
after about 40 s. No trial of lot 25 reached the trial stage (only start-up logs exist; no record, no result file).

## What it touched, found from file times and the loops' own logs (no outcome read)

- gpuedge (benches share the host): the second loop's start-up stopped the simulator of the lot-8 trials running on
  benches 1 and 2. The collection's own guard then did what it is frozen to do: lot 8 failed the guard (2 system
  signals), the WHOLE lot was set aside unopened and rerun with the same seeds on half the benches. gpuedge
  continues with 2 benches, as the frozen procedure says. Lot 7 had already ended (guard passed) 87 s earlier.
- A6000 (each bench is a container): two extra containers ran for about 40 s during lot 7. Containers are isolated
  (own network, process and IPC namespaces; the simulator's messaging is bound to loopback; 2 CPUs each) and every
  file is named by its trial. The guard of lot 7 passed: 20.0 Hz, 0 sync failures, 0 system signals. Lot 7 is kept.

## Handling, fixed now

1. Lot 8 of gpuedge: the guard's rerun (same seeds) is the record. Attempt 1 stays set aside, unopened.
2. Lot 25: its start-up leftovers are set aside unopened; the lot will run whole, later, with its own seeds.
3. Lot 7 of the A6000 is kept. As a SENSITIVITY line (S2, descriptive), the result is also computed once with the
   A6000 trials of block 7 treated as not recorded.
4. Blocks 25–40 are queued again behind the first loop (process ID verified this time).

Nothing else changes: the first 50 in-zone events by candidate order, pass with at most 3 failures, run once.
