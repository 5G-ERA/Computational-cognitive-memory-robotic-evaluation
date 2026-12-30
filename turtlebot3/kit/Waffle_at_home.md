# The TurtleBot3 Waffle at home

> **Published copy, 30 December 2026.** This guide was written for the lab's technician, to run
> the lab's Waffle away from the lab. Changed from the copy that was handed over: the robot's
> login user is shown as `ubuntu`, the lab machines' SSH keys are removed from
> `new_sd/user-data`, the addressee's name is removed, and the PDF renders and the exercises in
> `pc/docs/` are not included (they hold the robot's address on the lab network). For the
> robot's place in Experiment 2, see [`../README.md`](../README.md).

*For the lab's technician — 21 December 2026. How to run the lab's Waffle at home, with or without your own
computer, and how to give it a new SD card if you need one.*

## How to use this document

Read section 0 **in the lab, before you leave**. It is fifteen minutes and it decides whether
the robot finds your WiFi at home. The rest you can read at home, in order. Sections 5 and 6
are your Exercises 1 and 2 again, adapted to your house, so this guide does not repeat them.
It only lists what is different.

Everything comes with a **kit**, which is on the robot in `~/home_kit` and in the folder you
got with this guide:

| folder | goes to | what it is |
|---|---|---|
| `robot/` | stays on the robot | `add_wifi.sh` (one more WiFi network) and `tb3w` (everyday commands) |
| `pc/` | your computer, as `~/tb3_slam` | the lab tools from gpuedge: SLAM, navigation, RViz, the scan relay, your exercises |
| `new_sd/` | only if you make a new card | the first-boot recipe for a fresh card (section 8) |

## What was checked on 21 December, and what was not

| how | what |
|---|---|
| **Checked on the robot** | Pi 4 (2 GB), Ubuntu 24.04.4, the three containers up and restarting by themselves, `/scan` at about 13.4 Hz and `/odom` at about 20 Hz seen from gpuedge, battery 12.4 V. The pilot recording on the card (1 October) is also on gpuedge, byte for byte. |
| **Checked on a copy** | `add_wifi.sh`, against netplan's own parser, with awkward names and passwords, and undoing itself when netplan refuses. The new-card files, against cloud-init 26.2's schema. `prepare_sd.sh`, on a copy of a card's boot partition: it leaves the card untouched if you stop it or a value is wrong. The new card's final check (the three containers steady, `/scan`, `/odom`, `/tf`) was run on this robot. The scripts were also reviewed by a second AI model. |
| **Checked on the robot, read-only** | `tb3w status`, `battery`, `torque`, `topics`, `logs`, `clock`, and a short `record`. |
| **Never tested** | Your home network. Your computer. A virtual machine. The first boot of a new card: the recipe in `new_sd/` has never run on a robot. |

If something you measure contradicts this document, the measurement wins. Tell Adrián.

---

# 0. Before you leave the lab

## 0.1 Teach the robot your home WiFi

At home the robot will look for the lab's WiFi, not find it, and be unreachable. So add your
home network now, while you can still log in. On the robot (`ssh ubuntu@<its address>` from
gpuedge, as in Exercise 1):

```bash
sudo bash ~/home_kit/robot/add_wifi.sh
```

It asks for your home WiFi name and its password. The password is hidden as you type it,
asked twice, and never shown.

**CHECK:** it ends with `OK: "<your network>" saved in 60-wifi-....yaml. The robot now knows
2 WiFi network(s), and the Ethernet port.` If it says anything else, nothing was changed: read
its message and run it again. It refuses a password that a WPA network could not have (fewer
than 8 or more than 63 characters, or letters such as `é`), and keeps spaces at either end:
type the name and password exactly.

**Understand.** The robot's network settings are files in `/etc/netplan/`. The lab WiFi is in
`50-cloud-init.yaml`. The script adds a file of its own, `60-wifi-<name>-<code>.yaml`, and netplan
reads them all, so at boot the robot joins whichever known network is in range. Nothing is
removed: when the robot comes back, the lab WiFi works as before. The script also adds
`55-ethernet.yaml`, which lets a **network cable** from the Pi to your router give it an
address. That is your way back in if the WiFi ever fails at home.

It only writes the settings for the next boot and restarts nothing, so your SSH session should
stay up (if it drops, log in again: the lab WiFi is still there). Because it takes effect at
the next boot, you will only find out at home whether it worked. That is why the cable matters.

## 0.2 Charge the battery, and take the charger

Fully charge it, and take the LiPo charger. If the lab has the robot's 12 V power brick
(the SMPS from the kit), take it too. With it, you can work at a desk for hours without the
battery (Exercise 1, section 0.1).

## 0.3 You do not need to back anything up

The only recording on the robot's card, `~/bolsas/piloto_robot_20261001_1628`, is also on
gpuedge, in `~/tb3_slam/piloto/bolsas_robot/`, and the two copies are byte for byte the same
(SHA-256, checked 21 December). There is nothing on the card that exists only there.

Keep the card anyway. It is the one that is known to work.

## 0.4 Switch it off properly

```bash
sudo shutdown now
```

Wait until the Pi's green LED stops flickering, about ten seconds, then switch the robot
off. Cutting the power while the Pi is running can corrupt the SD card, and that is the
commonest reason anyone ever needs a new one.

---

# 1. What you are taking home

| part | on this robot |
|---|---|
| **Computer** | Raspberry Pi 4 with 2 GB, Ubuntu 24.04, hostname `turtlebot`, user `ubuntu` (your lab password) |
| **ROS** | ROS 2 **Humble**, inside Docker: three containers that start by themselves at power-on |
| **The three containers** | `tb3drv` (wheels and the OpenCR board), `tb3lidar` (LDS-02 laser), `tb3rsp` (the robot's shape, i.e. TF) |
| **ROS settings** | `ROS_DOMAIN_ID=30`, `RMW_IMPLEMENTATION=rmw_fastrtps_cpp`, `TURTLEBOT3_MODEL=waffle` |
| **Name on the network** | `turtlebot.local` (the Pi announces it with avahi) |

The split is the one you know from the lab. The robot runs only what touches hardware.
SLAM, navigation and RViz run on a bigger computer, which was gpuedge and at home is yours
(section 4). Without a computer of your own you can still drive the robot and record data
(section 3).

---

# 2. First power-on at home

## Step 1 — Power on, and find it

Battery connected, switch on, wait about **90 seconds**. Then, from any computer on your home
network (Linux, Mac, or Windows 10/11 in PowerShell):

```bash
ping turtlebot.local
ssh ubuntu@turtlebot.local
```

It asks for your password, the same as in the lab. (From gpuedge it did not ask, because
gpuedge has a key. Your own computer does not have one yet.)

**CHECK:** a prompt like `ubuntu@turtlebot:~$`.

*If `turtlebot.local` is not found*, the robot may still be fine and only the name lookup is
failing. Some routers and some Windows setups do not pass `.local` names. Look in your router's
page for the list of connected devices: one is called `turtlebot`. Use its address instead:
`ssh ubuntu@192.168.x.y`.

*If it is not in that list either*, it did not join your WiFi. Plug a **network cable** from
the robot's Pi to your router, power-cycle the robot (section 7), and look again. Then see
section 9.

## Step 2 — Optional: log in without a password

On your computer (not on the robot), once:

```bash
ssh-keygen -t ed25519          # only if you have never made a key; Enter accepts the defaults
ssh-copy-id ubuntu@turtlebot.local
```

From then on `ssh ubuntu@turtlebot.local` does not ask. On Windows `ssh-copy-id` does not
exist. Skip this step there, the password works.

## Step 3 — Install `tb3w`, once

On the robot:

```bash
mkdir -p ~/.local/bin && install -m 755 ~/home_kit/robot/tb3w ~/.local/bin/tb3w
exit
```

Log in again (the new folder joins your `PATH` at login), then:

```bash
tb3w
```

It prints its list of commands. Use `tb3w`, **not** the older `tb3` script you may find on the
robot. That one is set up for a Burger, and with no argument it starts a second driver on the
same serial port as `tb3drv`.

## Step 4 — Is everything up?

```bash
tb3w status      # three containers, all "Up"
tb3w battery     # volts; do not start a session below 11.5
tb3w clock       # the time, and whether it is synchronised
```

**CHECK:** three lines `Up`, a voltage, and the correct time.

**About the clock.** You know from Exercise 1 why the Pi's clock matters: it has no hardware
clock, and SLAM fails with a "transform" error, not a time error, when the clock is off. In
the lab NTP never worked, so a small job set the clock from gpuedge every five minutes. At
home that job cannot reach gpuedge. It fails silently and changes nothing. Your home network
will very probably let NTP work, so `tb3w clock` should say `System clock synchronized: yes`
a minute or two after boot. If it says `no` and the time is wrong, set it from your computer.
On Linux or Mac:

```bash
ssh -t ubuntu@turtlebot.local "sudo date -s @$(date +%s)"
```

On Windows, in PowerShell (`date` there is a different command):

```powershell
$e = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
ssh -t ubuntu@turtlebot.local "sudo date -s @$e"
```

---

# 3. Driving it with nothing but SSH

This works from any computer that can SSH to the robot: no ROS, no Linux needed.

```bash
tb3w teleop
```

**Press `x` seven times before anything else**, until `speed` reads below 0.25. The motors
silently discard any command above about 0.26 m/s, and teleop starts at 0.5 (Exercise 1,
section 3). Then `i` forward, `,` back, `j` and `l` turn, **`k` stop**. The terminal window
must have keyboard focus. `Ctrl-C` leaves.

The front of the robot is the side **without** the ball casters.

**Recording.** While someone drives, in a second SSH session:

```bash
tb3w record
```

It records the robot's topics into `~/bolsas/home_<date>_<time>` until you press `Ctrl-C`,
which stops it and saves it properly. About 6 MB per minute and a half. The files belong to
`root`, because Docker wrote them: you can read and copy them, and deleting them needs `sudo`.
Copy one to your computer with:

```bash
scp -r ubuntu@turtlebot.local:bolsas/home_20261222_101500 .
```

A recording lets you replay a run into SLAM later with the robot switched off (Exercise 1,
appendix B, point 3).

---

# 4. A computer for RViz, mapping and navigation

## 4.1 What you need

A computer running **Ubuntu 22.04** with **ROS 2 Humble**. It must be Humble, because the
robot is Humble, and two ROS versions talking to each other is not supported. Ubuntu 24.04
comes with Jazzy, which is why the robot runs Humble inside Docker (Exercise 1, step 3).

If your computer runs Windows or macOS, the reliable way is a real Ubuntu 22.04 install
(a second boot, or a spare laptop). Other ways, none tested with this robot:

- A virtual machine may work if its network is set to **bridged**, so that it is a separate
  machine on your WiFi. With NAT networking ROS 2 discovery does not get through.
- Docker Desktop and WSL2 usually cannot do ROS 2 discovery to another machine. They are not
  worth the afternoon.

## 4.2 Install

Install ROS 2 Humble Desktop by following the official guide: docs.ros.org, Humble,
Installation, Ubuntu (deb packages). Then the extra packages:

```bash
sudo apt install ros-humble-slam-toolbox ros-humble-navigation2 ros-humble-nav2-bringup \
  ros-humble-teleop-twist-keyboard ros-humble-tf2-tools ros-humble-rmw-fastrtps-cpp tmux
```

## 4.3 The kit, as `~/tb3_slam`

The lab tools expect to live in `~/tb3_slam`, exactly as on gpuedge. With the kit there, every
command in your exercises works as written. Copy the `pc` folder of the kit you got with this
guide, **if `~/tb3_slam` does not exist yet**:

```bash
cp -r <where you put the kit>/home_kit/pc ~/tb3_slam
```

Or take it from the robot, which has the kit with the **old** card only (a new card does not):

```bash
scp -r ubuntu@turtlebot.local:home_kit/pc ~/tb3_slam
```

(If the folder already exists, either command puts the kit inside it as `~/tb3_slam/pc`. Move
or rename the old folder first.)

What is in it: the same `scan_fijo.py`, `go_to.py`, `save_pose.py`, `set_pose.py`, `stop.sh`,
`config/slam.yaml`, `config/nav2.yaml` and RViz views as gpuedge, unchanged. Eight
scripts are home versions: `env.sh`, `ver.sh`, `1_slam.sh`, `2_nav.sh` and `3_rviz.sh` now
speak English. `4_rviz_waffle.sh` and `6_rviz_nav.sh` start RViz in your own terminal instead
of on the lab screen. `5_nav_map.sh` takes the map as an argument (section 6). Your three
documents are in `docs/` (not included in the published copy).

## 4.4 See the robot

```bash
source ~/tb3_slam/env.sh
~/tb3_slam/ver.sh
```

**CHECK:** the same as Exercise 1, step 4. It lists the robot's nodes and topics, `/scan`
runs at about 13 Hz, `/odom` at about 20 Hz.

*If the topics list is empty*, go down this list in order. It is Exercise 1, section 0.2,
plus two things that only happen at home:

1. Did you `source ~/tb3_slam/env.sh` in **this** terminal?
2. Are the computer and the robot on the **same** network? A guest network is a different
   network.
3. Some routers have **client isolation** ("AP isolation"), which stops devices on the WiFi
   from talking to each other. Mesh systems and WiFi extenders sometimes block the multicast
   messages that ROS 2 uses to find other machines. The quickest test is to plug your computer
   into the router with a cable.
4. A firewall on your computer. On Ubuntu, `sudo ufw status` should say `inactive`.

---

# 5. Mapping your home — Exercise 1, at home

Do Exercise 1 from step 5, with your computer in the role of gpuedge. What changes:

| Exercise 1 says | at home |
|---|---|
| `ssh ubuntu@<lab address>` | `ssh ubuntu@turtlebot.local` |
| step 2, set the clock | `tb3w clock`, and the command in section 2, step 4 if needed |
| 0.3, do not disturb the Summit | there is no Summit: ignore it |
| step 8, the RViz window opens on the gpuedge screen | `~/tb3_slam/4_rviz_waffle.sh` runs in your terminal and opens RViz on your desktop |
| section 3, the teleop command | `tb3w teleop` on the robot |
| section 6, save as `~/tb3_slam/lab` | save as `~/tb3_slam/home` (below) |

The order on your computer, each in its own terminal or tmux session, exactly as in the
exercise:

```bash
# the scan relay
tmux new -d -s tb3scan "source ~/tb3_slam/env.sh && python3 ~/tb3_slam/scan_fijo.py"
# SLAM
tmux new -d -s tb3slam "bash ~/tb3_slam/1_slam.sh"
# RViz
~/tb3_slam/4_rviz_waffle.sh
```

Never point SLAM at the raw `/scan`. The relay exists because the LDS-02 changes its beam
count from scan to scan (Exercise 1, step 6), and that has not changed at home.

When the map looks right:

```bash
source ~/tb3_slam/env.sh && ros2 run nav2_map_server map_saver_cli -f ~/tb3_slam/home
```

**CHECK:** `~/tb3_slam/home.pgm` and `~/tb3_slam/home.yaml` exist.

**A house is not a lab**, and the laser sees less than you think:

- **Stairs going down are invisible.** The laser scans a flat plane about 13 cm above the
  floor, so to it the top of a staircase looks like open floor. Block stairs before the robot
  moves, every time.
- Glass, mirrors and very dark or shiny furniture return little or nothing. The map shows a gap
  there, or a wall in the wrong place.
- Thick rugs, door thresholds and cables can stop the small wheels or the ball casters.
- Pets and people walking through the scan leave marks on the map. Map when the house is quiet.

---

# 6. From A to B at home — Exercise 2, at home

## 6.1 The map fix, again

Navigation needs the same fix as in the lab, for the same reason (Exercise 2, section 0.2): the
map saver writes unknown space as grey 205, and with `free_thresh: 0.25` navigation reads that
grey as free floor. Make a navigation copy of your map that keeps it unknown:

```bash
sed 's/^free_thresh: .*/free_thresh: 0.196/' ~/tb3_slam/home.yaml > ~/tb3_slam/home_nav.yaml
```

**CHECK:** `grep thresh ~/tb3_slam/home_nav.yaml` shows `free_thresh: 0.196`.

## 6.2 Then Exercise 2 as written

```bash
bash ~/tb3_slam/5_nav_map.sh              # uses ~/tb3_slam/home_nav.yaml
~/tb3_slam/6_rviz_nav.sh
```

`5_nav_map.sh` stops SLAM if it is running, as in the lab. Your A and B go into a new
`~/tb3_slam/poses.yaml` with `save_pose.py`, and `go_to.py`, `set_pose.py` and `stop.sh` work
as in the exercise.

Two things to know:

- `go_to.py` refuses to start below **10.9 V**. That is below the voltage where the OpenCR
  cuts the motors (about 11.0 V), so it does not protect you. Check `tb3w battery` yourself
  before a series of runs, and stop at 11.5.
- `config/nav2.yaml` was tuned for the lab and its door: maximum speed 0.20 m/s, goal tolerance
  0.25 m, robot radius 0.22 m. It is a reasonable start for a house. Changing one value and
  measuring the difference is Exercise 2, section 5.

**How to stop the robot** is the same as in the lab: `Ctrl-C` in `go_to.py`, or
`bash ~/tb3_slam/stop.sh`, or pick it up. Software is the second line of defence, not the first.

---

# 7. Battery, charging and switching off

- **About 80 minutes** of light driving from full (11.74 V to 10.95 V, measured 22 September).
- **Do not start a session below 11.5 V.** Below about 11.0 V the OpenCR cuts the motors and
  stops answering. The driver then restarts over and over, which looks like a software fault
  and is not one. `tb3w torque` says `False` when that has happened.
- The driver reports a battery **percentage** that is meaningless: it said 106 % on
  21 December. Go by the voltage.
- Charge with the LiPo charger that came with the robot, on a hard surface, and do not leave it
  charging unattended. If the battery ever looks swollen, stop using it and tell Adrián.
- For hours at a desk, power the robot from the 12 V brick instead of the battery, if you
  have it.
- **Switching off:** `sudo shutdown now`, wait for the green LED to stop, then the switch.
  **Switching on:** battery or brick, switch, 90 seconds.
- Not using it for a week or more: unplug the battery from the robot.

---

# 8. A new SD card

The OpenCR board keeps its own firmware, and the robot's wiring does not change. The card is
the Pi's whole system: Ubuntu, Docker, the ROS image, the containers, the WiFi. There are two
ways to make another one.

## 8.1 Way A — an exact copy of the card you have

This is the safe way, because the copy is the system that works. It needs a card reader and a
second card **at least as big** as the robot's (118.2 GB). Careful: two cards sold as
"128 GB" are not always the same size, and the copy fails on a smaller one. A 256 GB card
avoids the question.

1. Shut the robot down (section 7) and take the card out of the Pi.
2. Copy the card to an image file on your computer. On Linux, find the card with `lsblk` (here
   `/dev/sdX`, check the size) and run `sudo dd if=/dev/sdX of=waffle.img bs=4M status=progress`.
   On a Mac, find it with `diskutil list`, then `diskutil unmountDisk /dev/diskN` and
   `sudo dd if=/dev/rdiskN of=waffle.img bs=4m status=progress`. On Windows, use Win32 Disk
   Imager, "Read". It takes a while, and your computer needs about 120 GB free: the image is
   the whole card.
3. Write the image to the new card the same way (`of=` the new card on Linux or Mac, "Write"
   in Win32 Disk Imager), or with balenaEtcher.
4. Put the **old** card back in the robot, and keep the new one as the spare (or the other
   way round).

Check the device twice before `dd`: pointed at the wrong disk, it overwrites that disk
without asking.

## 8.2 Way B — a fresh card, built from the recipe

This gives a clean system built by a script. **This recipe has never been run on a robot.**
It installs the same image, the same three containers and the same settings as the card you
have, because it was written from that card on 21 December, but its first boot is untested.
Keep the old card safe until the new one works.

What you need: a card of 16 GB or more, a card reader, internet for the robot during the first
boot, and the `new_sd/` folder of the kit.

**Step 1 — Flash Ubuntu.** In Raspberry Pi Imager: *Raspberry Pi 4*, then *Other
general-purpose OS*, *Ubuntu*, **Ubuntu Server 24.04 LTS (64-bit)**, then your card. When it
asks whether to apply OS customisation settings, answer **No**: our files do that job.

**Step 2 — Put our two files on the card.** When Imager finishes, take the card out and put it
back in. A partition called `system-boot` appears.

On **Linux or Mac**, from the `new_sd/` folder:

```bash
bash prepare_sd.sh
```

It copies `user-data` and `network-config` onto the card, keeping the image's own copies as
`*.orig`, and asks for three things. It never shows what you type.

1. Your WiFi name and password.
2. Your public SSH key. It finds yours, or offers to make one. **This is how you will log in:**
   the new card does not accept passwords over SSH.
3. Optionally, a password for logging in at the robot with a keyboard and a screen. It is
   worth setting: it is your way in if the WiFi fails.

**CHECK:** it ends with `Card ready`.

On **Windows**, edit the two files by hand with Notepad (not Word):

- Copy `user-data` and `network-config` from `new_sd/` onto `system-boot`, replacing the ones
  there.
- In `network-config`, replace `TYPE-THE-WIFI-NAME-HERE` and `TYPE-THE-WIFI-PASSWORD-HERE`,
  keeping the double quotes around each. If the name or the password contains a double quote
  `"` or a backslash `\`, put a backslash before it: `\"` and `\\`. Nothing else needs it.
  Save as UTF-8 (Notepad's default).
- In `user-data`, replace `PASTE-YOUR-PUBLIC-KEY-HERE`, keeping its quotes, with the one line
  of your public key. Make the key in PowerShell with `ssh-keygen -t ed25519`, then open
  `C:\Users\<you>\.ssh\id_ed25519.pub` in Notepad and copy its line.
- The console password cannot be set this way. Without it, SSH with your key is the only way
  in, which is fine as long as the WiFi works.

**Step 3 — First boot.** Card in the Pi, the robot charged (or on the 12 V brick) with the
LiDAR and the OpenCR cables in, switch on, and wait **20 to 30 minutes**. It installs Docker,
downloads ROS 2 Humble, builds the robot's image and starts the three containers. At the end it
checks that the robot really publishes `/scan`, `/odom` and `/tf`; if not, it tries again every
minute, and `tb3 log` says why. It needs internet the whole time. If it is interrupted it starts
again by itself at the next boot.

**Step 4 — Check.**

```bash
ssh ubuntu@turtlebot.local
tb3 status       # three containers Up; it also says if the install has not finished
tb3 log          # the install log, live (Ctrl-C to leave)
```

On the new card the everyday command is **`tb3`**: it is the same as `tb3w`, plus `tb3 log`
and `tb3 recreate`. It is installed for you.

How the new card differs from the old one:

| | old card | new card |
|---|---|---|
| SSH login | password | your key only |
| `sudo` | asks for your password | does not ask |
| everyday command | `tb3w` (install it, section 2) | `tb3`, already installed |
| another WiFi | `sudo bash ~/home_kit/robot/add_wifi.sh` | `sudo add-wifi` |
| clock | from gpuedge in the lab, NTP at home | from Ubuntu's web servers, every 5 minutes, anywhere with internet |
| WiFi it knows | the lab's and the one you added | only the one you gave it |

*If it does not come up* after 40 minutes: plug in a network cable (the new card also gets an
address by cable) and look again. If you set a console password, a keyboard and a screen on
the Pi's micro-HDMI port work too. If it still does not come up, put the old card back. Send
Adrián `/var/log/tb3-install.log` from the new card if you can reach it.

---

# 9. When something does not work

| symptom | likely cause | what to do |
|---|---|---|
| `turtlebot.local` not found | name lookup blocked, or the robot not on the WiFi | router's device list; then a network cable |
| not in the router's list | it did not join your WiFi | cable to the router; or keyboard + screen: log in, `ls /etc/netplan`, check your file |
| `ssh` says `Permission denied (publickey)` | a new card: it takes keys only | use the computer whose key you gave `prepare_sd.sh` |
| robot fine, computer sees no topics | `env.sh` not sourced, a different network, client isolation, firewall | section 4.4, in order |
| `tb3w status`: a container restarting | battery low (OpenCR) or a USB cable loose | `tb3w battery`, `tb3w logs` |
| forward does nothing, turning works | teleop speed above 0.26 | press `x` seven times |
| motors dead, no error | the OpenCR cut torque: battery below about 11 V | `tb3w torque` says `False`; charge |
| SLAM: `LaserRangeScan contains ... expected ...` | the scan relay is not running | `tmux ls`, restart `tb3scan` |
| SLAM: "transform", "extrapolation", "dropping message" | the robot's clock is off | `tb3w clock`, and the fix in section 2, step 4 |
| the map looks mirrored | the starting pose in RViz is 180° off | your case study of 26 September |

When properly stuck: Exercise 1, section 8.1, the method. Find where the chain breaks before
you change anything.

---

# 10. Bringing it back to the lab

**With the old card**, nothing to do. It still knows the lab WiFi, and the clock job finds
gpuedge again. Your home WiFi can stay in its file (it does no harm), or remove it on the
robot: `ls /etc/netplan` shows its file, `60-wifi-<name>-<code>.yaml`, and
`sudo rm /etc/netplan/60-wifi-<name>-<code>.yaml` removes it.

**With a new card**, before you leave home:

1. Add the lab WiFi on the robot with `sudo add-wifi`. You will need the lab WiFi's password:
   ask Adrián, it is not in this kit.
2. gpuedge can log in to the new card already: its key is in the recipe. (In this published copy the lab machines' keys are removed from `new_sd/user-data`: add your own.)
3. The robot may get a different address in the lab. The lab scripts use its address, so tell
   Adrián the new one (`hostname -I` on the robot).

---

# Appendix — the kit

| file | where | what it does |
|---|---|---|
| `robot/add_wifi.sh` | robot | adds one WiFi network, and DHCP on the cable port; keeps the others |
| `robot/tb3w` | robot | `status`, `battery`, `torque`, `topics`, `teleop`, `record`, `shell`, `restart`, `logs`, `clock` |
| `pc/env.sh` | computer | domain 30, Fast DDS, waffle; source it in every terminal |
| `pc/ver.sh` | computer | what this computer sees of the robot |
| `pc/scan_fijo.py` | computer | the scan relay: fixed 180-beam grid for SLAM |
| `pc/1_slam.sh` | computer | slam_toolbox with `config/slam.yaml` (reads `/scan_fijo`) |
| `pc/4_rviz_waffle.sh` | computer | RViz for mapping |
| `pc/5_nav_map.sh` | computer | map server + AMCL + nav2 on a saved map (default `home_nav.yaml`) |
| `pc/6_rviz_nav.sh` | computer | RViz for navigation |
| `pc/save_pose.py`, `set_pose.py`, `go_to.py` | computer | save A and B, tell AMCL where the robot is, go there |
| `pc/stop.sh` | computer | cancel every navigation goal and send zero velocity |
| `pc/2_nav.sh`, `3_rviz.sh` | computer | navigation while mapping, and nav2's default RViz |
| `pc/docs/` | computer | Exercise 1, Exercise 2, the case study of 26 September (not included in the published copy) |
| `new_sd/user-data` | new card | first boot: user, clock, Docker, the ROS image, the three containers, `tb3`, `add-wifi` |
| `new_sd/network-config` | new card | WiFi and cable, by DHCP |
| `new_sd/prepare_sd.sh` | your computer | fills the two files on a freshly flashed card |

The tool scripts print a few messages in Spanish. Exercise 1, section 0.5, has the
translations.
