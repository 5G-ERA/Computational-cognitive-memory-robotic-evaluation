# TEB local planner build for the simulated Summit XL bench

**The December test does not use TEB.** The test of release v1.1 on the
simulated Summit XL (10 December) runs its trials through copies of the
collection scripts of 26 November
([`../working_folders/exp2-prueba-v11-summit-sim-2026-12-10/guiones/prepara_pv.sh`](../working_folders/exp2-prueba-v11-summit-sim-2026-12-10/guiones/prepara_pv.sh)).
Their runner, [`../test_bench/pv_guiones/corre_rc.sh`](../test_bench/pv_guiones/corre_rc.sh),
refuses any parameter file whose sha256 is not B1's (`49f9eac4…`). That file,
[`../test_bench/pv_guiones/params/A1.yaml`](../test_bench/pv_guiones/params/A1.yaml),
selects the DWB controller: it is the baseline B1 (see [`../../b1/`](../../b1/README.md)).

TEB is here for two other reasons:

- **Bench scripts source its workspace.**
  - [`../test_bench/pvg_1/banco.sh`](../test_bench/pvg_1/banco.sh) (line 13),
    `pvg_1/corre_alt.sh` (line 17) and `pvg_1/sonda_plan.sh` (line 10) run
    `source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash` unconditionally.
  - `pv_guiones/corre_rc.sh` (line 29) sources it only if that file exists.
  - None of these scripts uses `set -e`. When the workspace is missing, `source`
    prints an error and the script carries on. Whether Nav2 then starts as it did
    was not tried.
- **The bench was first set up for it.** `pvg_1/gen_params.py` (23 November)
  replaces the bench's controller server with the robot's own, unless
  `--controlador dwb` is given. The robot's controller server was dumped on
  17 September
  ([`../test_bench/pvg_1/p_controller_server_volcado17sep.yaml`](../test_bench/pvg_1/p_controller_server_volcado17sep.yaml)),
  and its plugin is `teb_local_planner::TebLocalPlannerROS`. The header of
  `banco.sh` (line 5) says its local controller is the robot's TEB. Which
  configuration each earlier run loaded is not checked here.

TEB was built from source on 3 October 2026, in a workspace in a user's home
folder on the test machine. The script refuses to run as root. Builds 2 and 3
were run by hand, and their logs do not record the user. The script's comment
says there was no apt candidate for TEB on Humble; that was not checked again
for this README.

## Files

| File | sha256 | What it is |
|---|---|---|
| `compila_teb_usuario.sh` | `f055884b4e7fbbea68100edb3ef66e82b5d8e97c3191b2e74704be2ca57f2408` | The build script. The copy on the test machine has the same sha256. |
| `versiones.txt` | `b76d24c807b0ad478e12184dcc18c31b6c9c43c27407752326ed8060ce626331` | The versions in the workspace after the build that worked. The test machine's copy has the same sha256. |

What the script does:

- It clones teb_local_planner and costmap_converter from GitHub and checks out
  the refs it is given.
- It clones and builds libg2o only if ROS does not already provide it
  (`ros2 pkg prefix libg2o` fails).
- It builds with colcon, one package at a time with two make jobs, at the lowest
  CPU priority (`MAKEFLAGS=-j2 nice -n 19`).

It refuses to start in any of these cases:

- `TEB_REF` or `COSTMAP_CONVERTER_REF` is unset or empty.
- `AUTORIZADO_PH07_PH08` is not set to `si`. This guard was for the shared
  machine: its compute window, and the approval to build from source and clone
  from GitHub.
- It runs as root.
- The workspace's `install` folder already exists.

When it fails partway:

- **Missing `LIBG2O_REF`.** If ROS does not provide libg2o and `LIBG2O_REF` is
  unset or empty, the script stops. It does so only after it has cloned
  teb_local_planner and costmap_converter into `$WS/src`; remove those clones
  before running it again.
- **A failed build or clone.** It runs with `set -euo pipefail`. The colcon build
  is piped into `tee`. `pipefail` makes that pipeline fail when colcon fails, and
  `set -e` then ends the script before the loop that writes `versiones.txt`. A
  failed `git clone` or `checkout` also ends the script.

## Versions that were built

| Package | Repository | Commit | Tag or `git describe` |
|---|---|---|---|
| teb_local_planner | https://github.com/rst-tu-dortmund/teb_local_planner | `630a22e88dc9fd45be726a762edbb5b776bef231` | `0.8.4-59-g630a22e` (59 commits after tag 0.8.4) |
| costmap_converter | https://github.com/rst-tu-dortmund/costmap_converter | `9565858432664e9cfe0b3556e1809336c4ab06d4` | tag `0.1.2` |
| libg2o | https://github.com/ros2-gbp/libg2o-release | `116030e56f7241794c9f0a1f0c82f08cdf39b51e` | tag `release/humble/libg2o/2020.5.29-4` |

`git diff` against each commit is empty, so no tracked file was changed. The
libg2o tree also holds the untracked folders `bin/` and `lib/`.

## How it was built

The colcon logs and the git history of the workspace show three builds on
3 October 2026. All times are UTC+01:00, the machine's local time as it records
them.

1. **13:20, the script.**
   - teb_local_planner was at `e4562a62bac75f6004b74661ba1538be9cd07608`.
   - Four packages finished: costmap_converter_msgs, libg2o, costmap_converter
     and teb_msgs.
   - teb_local_planner failed because `g2o/config.h` was not found.
2. **13:27, teb_local_planner alone, by hand.**
   - The command was the script's colcon command, with
     `--packages-select teb_local_planner` in place of `--packages-up-to` and
     `-DG2O_INCLUDE_DIR=<workspace>/install/libg2o/include` added.
   - It failed again. At that commit `teb_local_planner_ros.cpp` includes
     `nav2_core/controller_exceptions.hpp` (line 57), and the compiler did not
     find that header in the Nav2 (Humble) on that machine.
3. **13:54, the same command by hand.** teb_local_planner had been checked out
   at `630a22e` at 13:54. It finished.

Whether builds 2 and 3 ran with `MAKEFLAGS=-j2` and `nice -n 19` is not recorded.

`versiones.txt` was last modified at 13:55, after build 3. The script stopped at
build 1, before its last loop, so it did not write that file. The file has the
format of that loop's output.

The script is dated 3 October. Its header still says it was not run; that line
was not updated after build 1.

## To build it again

**Uncertain:** these steps put the three builds together. They were not run as
one sequence, and no build of `630a22e` without `-DG2O_INCLUDE_DIR` is recorded
in this workspace.

Before you start:

- **Start from an empty workspace folder.** The script refuses to run if
  `install` exists, and `git clone` fails if the clones are already in `src/`.
- **Use an ordinary shell, not one with `set -e`.** Step 1 is expected to end
  with an error.
- **Set the workspace path.** The script writes to a fixed path: `WS=` on its
  line 19 is `summit_sim2d_v2/teb_ws` inside the home folder of the account that
  built it on the test machine. For another account, change that line first, and
  use the same folder as `WS` below.

```bash
source /opt/ros/humble/setup.bash
WS=~/summit_sim2d_v2/teb_ws      # the same folder as WS= in the script

# 1. The script. If ROS does not provide libg2o, as on the test machine on
#    3 October, it builds libg2o too. teb_local_planner is expected to fail on
#    g2o/config.h, as it did with the earlier commit, and the script then exits
#    with an error.
TEB_REF=630a22e88dc9fd45be726a762edbb5b776bef231 \
COSTMAP_CONVERTER_REF=9565858432664e9cfe0b3556e1809336c4ab06d4 \
LIBG2O_REF=release/humble/libg2o/2020.5.29-4 \
AUTORIZADO_PH07_PH08=si \
  bash compila_teb_usuario.sh

# 2. teb_local_planner again, with the g2o include folder: the colcon arguments
#    recorded for builds 2 and 3. On a shared machine, prefix it with
#    MAKEFLAGS=-j2 nice -n 19, as the script does.
cd "$WS"
colcon build --parallel-workers 1 --packages-select teb_local_planner \
  --cmake-args -DCMAKE_BUILD_TYPE=Release -DG2O_INCLUDE_DIR="$WS/install/libg2o/include"

# 3. The versions, as the end of the script writes them.
for p in src/*/; do echo "$(basename "$p") $(git -C "$p" rev-parse HEAD) $(git -C "$p" describe --tags --always 2>/dev/null)"; done > versiones.txt
source install/setup.bash
```

If ROS already provides libg2o (`ros-humble-libg2o`), the script does not build
it, and `install/libg2o/include` does not exist. Step 2 then needs the include
folder of the installed libg2o; that case was not tried.
