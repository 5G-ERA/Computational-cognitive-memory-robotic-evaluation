# Amendment 1 to the definition of the G1 localisation estimate

Written 12 December 2026, 21:12 CET, after the first run of `estima_G1.py` and before the estimator below was computed.

**What came out and why two quantities are withdrawn.**
- «Corrections» (quantity 2): 13,982 of 27,526 sample pairs exceeded the threshold. Half of all steps cannot be «corrections»: the measured speed in the file tops at 0.15 m/s and does not explain the ordinary displacement. The quantity measures walking, not localisation. **Withdrawn**, figures not used.
- «Noise while standing» (quantity 1): only 14 stretches (1.7 min), and the yaw spread was 38°: the robot turns on the spot with zero linear speed. The position noise (3 to 4 mm) is kept as a floor, with that warning; the yaw figure is **withdrawn**.
- The localiser's own numbers (quantity 3) stay as recorded: match quality median 0.89 (5th percentile 0.49); no relocalisation reported in any sample.

**Estimator that replaces them: where the believed pose puts the fixed walls.**
Each run file stores laser sweeps already placed on the map with the pose the robot believed (about 110 points per sweep, one sweep every 0.6 s; 8,297 sweeps in 116 runs on 12 days). Walls do not move. If the pose were exact, every sweep would put the same wall in the same place.
1. **Reference** for a run: the points of all the *other* runs of the same day, on a 5 cm grid; a cell counts when at least 3 sweeps hit it; the reference point of a cell is the mean of its points.
2. **For each sweep:** the rigid shift (dx, dy, turn about the robot's position) that best lays its points on the reference: iterative closest point, 8 rounds, pairs closer than 0.30 m, the best 80% of them kept, at least 30 pairs. A sweep is accepted when at least half of its points end within 0.10 m of the reference.
3. **Reported:** the shift, split along the door axis and across it (lateral), and the turn: median, standard deviation, 95th percentile of the absolute value, largest; over all accepted sweeps, per day, and for the sweeps taken within 1.5 m of the door centre. The share of sweeps not accepted is reported too.
4. **Sensitivity:** the same with the reference built from all the other runs of all days, which also sees day-to-day shifts of the map.

**What it is and is not.** It is the disagreement between one sweep and the consensus of the day: it sees noise, drift and jumps of the pose, and also laser noise and moved objects (so it errs on the large side). It does not see an offset common to the whole day, nor an error of the surveyed door frame. The estimate offered to people: the standard deviation and the 95th percentile of the lateral shift near the door.
