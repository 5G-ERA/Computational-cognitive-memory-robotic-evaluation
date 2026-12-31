# Amendment 2 to the definition of the G1 localisation estimate

Written 12 December 2026, 21:17 CET, after the run of `estima_G1_paredes.py`.

**The wall estimator of Amendment 1 is withdrawn. Its result is an artefact and is not an estimate.**

- What came out: shifts of practically zero (95th percentile 0.000 m; near the door, standard deviation 0.000 m; 8,157 of 8,251 sweeps accepted).
- Why it means nothing: the «laser sweeps» stored in the run files are not raw readings. They are snapped to a 0.20 m grid (checked today: in a sample of 53,335 stored points there are only 55 distinct x values, 0.20 m apart, and 1,209 distinct points). A pose error below about 10 cm does not move a point to another cell, so this estimator cannot see it.
- So no figure from it is offered. The run files of September cannot give the localisation error by this route.

**What stands from these files (as recorded, not an error in metres):**
- position noise with the robot still: 3 to 4 mm (14 stretches, 1.7 min; a floor, with the warning of Amendment 1);
- the localiser's own match quality: median 0.89, 5th percentile 0.49;
- no relocalisation reported in any of 27,642 samples.

**What would be needed for an estimate from history:** raw laser or depth readings with their time stamps (recordings of the sessions), or any record made against an external reference. The inventory of the vault, the graph and the repository says where such records exist.
