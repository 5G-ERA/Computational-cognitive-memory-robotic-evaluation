# TurtleBot3 Waffle · where the behaviour starts

Experiment 2 starts from a release set by people on a TurtleBot3, v1.0
(Supplementary Note 4.1; Fig. 4a). This folder holds what is needed to run that
robot through the same lab door as the Summit XL and the G1: its software kit and
the lab map. The TurtleBot3 has no twin, and it is not one of the classes judged
in Supplementary Table S15.

## Its place in the experiment

- **Release v1.0**, set by people, from the TurtleBot3. Like every frozen release
  in this repository it is copied unopened:
  [`g1/experiment2/working_folders/exp2-g1-ronda3-2026-12-03/maquinaria/comun/liberacion_v1.json`](../g1/experiment2/working_folders/exp2-g1-ronda3-2026-12-03/maquinaria/comun/liberacion_v1.json)
  (815 bytes, SHA-256 `bfb67f6b8e30deb2…`), with byte-identical copies in the
  other working folders ([`g1/experiment2/MANIFEST.json`](../g1/experiment2/MANIFEST.json)).
- **The memory it starts** (Supplementary Note 4.5): the meta-parameters speed and
  clearance, and the meta role crossing the doorway, shared by the TurtleBot3, the
  Summit XL, the G1 and the twins of the last two.
- **Where its thresholds come from.** The Waffle's own Nav2 parameters,
  [`kit/pc/config/nav2.yaml`](kit/pc/config/nav2.yaml): robot radius 0.22 m
  (line 197) and maximum forward speed 0.20 m/s (line 146). They were frozen as a
  rule on 2 October 2026 in [`summit_xl/ccm/c1_waffle.py`](../summit_xl/ccm/c1_waffle.py):
  at least 0.22 m of clearance in every direction from the robot's centre, at
  0.20 m/s at most. That file calls the rule "C1"; it is not the C1 arm of
  Supplementary Table S14, which uses no model and always tries to cross.
- **In the gate's code** the TurtleBot is a class, `TB`, calibrated by people
  with the same two thresholds:
  [`entradas.py`](../g1/experiment2/working_folders/exp2-g1-ronda3-2026-12-03/maquinaria/comun/entradas.py),
  lines 120–124 (clearance sufficient when `laser_min_m >= 0.22`, speed controlled
  when `v_lineal <= 0.20`; it crosses by navigation, without preparing). A
  proposed release that disagrees with the TurtleBot's events is rejected
  (`desacuerdo_tb` in
  [`acuerdo.py`](../g1/experiment2/working_folders/exp2-g1-ronda3-2026-12-03/maquinaria/comun/acuerdo.py)
  and `esquemas.py`). Those events are
  [`eventos/eventos_TB_v2.jsonl`](../g1/experiment2/working_folders/exp2-g1-ronda3-2026-12-03/eventos/eventos_TB_v2.jsonl), which replaced
  [`eventos_TB.jsonl`](../g1/experiment2/working_folders/exp2-g1-ronda3-2026-12-03/eventos/eventos_TB.jsonl), and the inputs people set for
  v1.0 and for the TurtleBot's calibration are
  [`ENTRADAS_PERSONAS.md`](../g1/experiment2/working_folders/exp2-g1-ronda3-2026-12-03/ENTRADAS_PERSONAS.md) (approved on 3 December 2026).
  All three are copied unopened, with the hashes that `entradas.py` checks.

## The robot

| | |
|:---|:---|
| Robot | ROBOTIS TurtleBot3 Waffle, with a Raspberry Pi 4 (2 GB) in place of its Intel Joule |
| System | Ubuntu 24.04.4. ROS 2 Humble inside Docker: three containers that start at power-on, `tb3drv` (wheels and the OpenCR board), `tb3lidar` (LDS-02 laser) and `tb3rsp` (the robot's shape, TF) |
| ROS settings | `ROS_DOMAIN_ID=30`, `RMW_IMPLEMENTATION=rmw_fastrtps_cpp`, `TURTLEBOT3_MODEL=waffle` ([`kit/pc/env.sh`](kit/pc/env.sh)) |
| Off-board | SLAM, navigation and RViz run on a separate computer with ROS 2 Humble; in the lab, the GPU workstation |
| Clock | the Pi has no hardware clock, and SLAM fails with transform errors when the clock is off |
| Battery | do not start below 11.5 V; the OpenCR board cuts the motors at about 11.0 V |

## The task and the map

[`map/`](map/) is the lab map, built with SLAM and saved on 25 September 2026, copied
from the lab's GPU workstation on 30 December 2026 (hashes in
[`MANIFEST.json`](MANIFEST.json)).

| File | What it is |
|:---|:---|
| `lab.pgm`, `lab.yaml` | the map as saved |
| `lab_nav.yaml` | the copy navigation reads: `free_thresh` 0.196 instead of 0.25, so that unknown space stays unknown (the reason is in its header) |
| `poses.yaml` | A (0.713, −1.219) and B (−1.640, −7.021), saved on 26 September 2026 |
| `puerta.yaml` | the door the Summit XL and the G1 cross: centre (0.595, −6.005), about 0.71 m wide, computed from the map on 1 October 2026 (comments in Spanish) |

## Running it

On the robot, after power-on and about 90 seconds (the kit guide, section 2,
installs `tb3w`):

```bash
tb3w status      # three containers, all "Up"
tb3w battery     # volts
tb3w clock       # the time, and whether it is synchronised
```

On the off-board computer, with Ubuntu 22.04, ROS 2 Humble, `slam_toolbox`,
`navigation2`, `nav2_bringup` and `tmux` (the kit guide, section 4.2):

```bash
cp -r turtlebot3/kit/pc ~/tb3_slam
cp turtlebot3/map/* ~/tb3_slam/
source ~/tb3_slam/env.sh
~/tb3_slam/ver.sh                                  # the robot's nodes and topics
bash ~/tb3_slam/5_nav_map.sh ~/tb3_slam/lab_nav.yaml
~/tb3_slam/6_rviz_nav.sh
python3 ~/tb3_slam/set_pose.py A                   # the robot is parked at A
python3 ~/tb3_slam/go_to.py B                      # through the door to B
bash ~/tb3_slam/stop.sh                            # to stop; or Ctrl-C in go_to.py
```

The whole procedure, with the checks at each step, is in the guide that came
with the kit, [`kit/Waffle_at_home.md`](kit/Waffle_at_home.md). It was written
for running the robot away from the lab; the commands are the same.

## What the kit is

[`kit/`](kit/) is the kit handed to the lab's technician on 21 December 2026,
stripped for publication: the robot's login user is shown as `ubuntu`, the lab
machines' SSH keys are removed from the SD recipe, and the exercises and PDF
renders are left out because they hold the robot's address on the lab network.
[`MANIFEST.json`](MANIFEST.json) gives the source and both hashes of every file,
and says which were changed.

| Folder | Goes to | What it is |
|:---|:---|:---|
| `kit/robot/` | the robot | `add_wifi.sh` (adds one Wi-Fi network; the name and password are typed at a prompt) and `tb3w` (everyday commands) |
| `kit/pc/` | the off-board computer, as `~/tb3_slam` | SLAM, navigation, RViz views, the scan relay (`scan_fijo.py`), saving and setting poses, going to a pose, stopping |
| `kit/new_sd/` | a new SD card | the first-boot recipe (`user-data`, `network-config`) and `prepare_sd.sh`, which fills in the Wi-Fi and your SSH key |

Nine files of `kit/pc/` are byte-identical to the versions on the lab's GPU
workstation: `go_to.py`, `save_pose.py`, `set_pose.py`, `scan_fijo.py`,
`stop.sh`, both RViz views and both files of `config/`. The other eight
(`env.sh`, `ver.sh` and the six numbered scripts) differ only in their comments
and messages, now in English, in `5_nav_map.sh` taking the map as an argument instead of
defaulting to the lab map, and in RViz opening in your own terminal instead of
on the lab screen.

## Not tested, and not here

- The SD recipe in `kit/new_sd/` was written on 21 December 2026 from the
  running robot and has never booted a robot. Its packages are not pinned, so a
  card built today may differ from the robot's.
- Not in this repository: the two trips recorded on 1 October 2026 (A to B and
  B to A, 40 MB, on the lab's GPU workstation), which checked the recording
  pipeline, and the evidence package the TurtleBot's events were built from.
