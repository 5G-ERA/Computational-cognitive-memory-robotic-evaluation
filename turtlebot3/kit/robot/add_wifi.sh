#!/bin/bash
# Teach the robot one more WiFi network, without forgetting the ones it already knows.
#
#     sudo bash ~/home_kit/robot/add_wifi.sh
#
# It asks for the network name and its password (typed hidden, twice, never shown) and writes
# them to /etc/netplan/60-wifi-<name>-<code>.yaml. The networks the robot already knows stay
# exactly as they are - the one set when the card was made lives in 50-cloud-init.yaml. netplan reads every file in
# /etc/netplan, so when the robot boots it joins whichever known network is in range.
# Running it again with the same network name replaces that network's password.
#
# It also writes 55-ethernet.yaml (once): with it, a network cable from the robot's Pi to a
# router gets an address too. That is your way back in if the WiFi ever fails.
#
# It only writes the settings for the next boot and restarts nothing. To forget a network:
#     sudo rm /etc/netplan/60-wifi-<name>-<code>.yaml
#
# Every file is written to a temporary name first (mode 600), checked by netplan, and only then
# put in place. If anything fails, the previous state is restored.
#
# Written 21 Dec 2026 for the lab's TurtleBot3 Waffle; revised the same day after a review.
# Tested against netplan's own parser on a copy of the configuration, not on the robot itself.
set -u
ROOT=${NETPLAN_ROOT:-}                 # testing only: NETPLAN_ROOT=/tmp/copy bash add_wifi.sh
D=$ROOT/etc/netplan
if [ -z "$ROOT" ] && [ "$(id -u)" != 0 ]; then
  echo "Run it with sudo:   sudo bash $0"; exit 1
fi
[ -d "$D" ] || { echo "There is no $D - is this the robot?"; exit 1; }

# IFS= keeps spaces at either end: they are part of a name or a password.
IFS= read -r -p "WiFi name (SSID), exactly as your phone shows it, capitals included: " SSID || { echo; echo "No input - nothing written."; exit 1; }
IFS= read -r -s -p "WiFi password (hidden): " P1 || { echo; echo "No input - nothing written."; exit 1; }; echo
IFS= read -r -s -p "Same password again: " P2 || { echo; echo "No input - nothing written."; exit 1; }; echo
[ "$P1" = "$P2" ] || { echo "The two passwords differ - nothing written."; exit 1; }

umask 077
NEW=$D/.add_wifi.new                   # no .yaml ending: netplan ignores it until it is renamed
# Checks and writing in Python: a WPA password is 8 to 63 printable ASCII characters; a network
# name is 1 to 32 bytes with no control characters. Both are written as JSON strings (all non-ASCII
# as \u escapes), which YAML reads back exactly.
SSID="$SSID" PASS="$P1" python3 - "$NEW" <<'PY'
import json, os, sys, unicodedata
name, pw = os.environ["SSID"], os.environ["PASS"]
if not 1 <= len(name.encode("utf-8", "surrogateescape")) <= 32:
    sys.exit("A WiFi name has 1 to 32 bytes - nothing written.")
if any(unicodedata.category(c) == "Cc" or "\udc80" <= c <= "\udcff" for c in name):
    sys.exit("The WiFi name has a control or invalid character (a pasted line break?) - nothing written.")
if not (8 <= len(pw) <= 63 and all(" " <= c <= "~" for c in pw)):
    sys.exit("A WPA password has 8 to 63 characters: letters, digits, spaces and ASCII symbols - nothing written.")
with open(sys.argv[1], "w") as f:
    f.write("# Added by add_wifi.sh. The robot joins whichever known WiFi is in range at boot.\n"
            "# Delete this file to forget this network.\n"
            "network:\n"
            "  version: 2\n"
            "  wifis:\n"
            "    wlan0:\n"
            "      dhcp4: true\n"
            "      optional: true\n"
            "      access-points:\n"
            f"        {json.dumps(name)}:\n"
            f"          password: {json.dumps(pw)}\n")
PY
[ $? -eq 0 ] || { rm -f "$NEW"; exit 1; }
unset P1 P2

CODE=$(printf '%s' "$SSID" | sha256sum | cut -c1-8)
SLUG=$(printf '%s' "$SSID" | LC_ALL=C tr -c 'A-Za-z0-9' '_' | cut -c1-24)
F=$D/60-wifi-$SLUG-$CODE.yaml          # the code keeps "Casa-2" and "Casa_2" apart
E=$D/55-ethernet.yaml
BAK=$D/.add_wifi.bak
ETH_ADDED=0

fail() { echo "$1"; rm -f "$NEW" "$D/.add_wifi.eth"; exit 1; }
chmod 600 "$NEW" || fail "Could not protect the new file - nothing changed."
if [ -f "$F" ]; then cp -p "$F" "$BAK" || fail "Could not back up $F - nothing changed."; fi
mv "$NEW" "$F" || fail "Could not write $F - nothing changed."
if [ ! -f "$E" ]; then
  printf '%s\n' "# Added by add_wifi.sh: a cable from the Pi to a router gets an address by DHCP." \
    "network:" "  version: 2" "  ethernets:" "    eth0:" "      dhcp4: true" "      optional: true" \
    > "$D/.add_wifi.eth" && chmod 600 "$D/.add_wifi.eth" && mv "$D/.add_wifi.eth" "$E" && ETH_ADDED=1
fi

gen() { if [ -n "$ROOT" ]; then netplan generate --root-dir "$ROOT"; else netplan generate; fi; }
# Check with netplan itself: it reads every file in /etc/netplan and refuses a broken one.
# "generate" writes the settings for the next start; it does not restart the network.
if ! OUT=$(gen 2>&1); then
  if [ -f "$BAK" ]; then mv "$BAK" "$F"; else rm -f "$F"; fi
  [ "$ETH_ADDED" = 1 ] && rm -f "$E"
  gen >/dev/null 2>&1
  echo "netplan refused the new settings, so they were undone. Nothing changed. netplan said:"
  echo "$OUT" | grep -v -i -E 'password|psk' | head -5
  exit 1
fi
rm -f "$BAK"
W=$ROOT/run/netplan/wpa-wlan0.conf
N=$(grep -c 'ssid=' "$W" 2>/dev/null) || N="?"
echo "OK: \"$SSID\" saved in $(basename "$F"). The robot now knows $N WiFi network(s), and the Ethernet port."
echo "Nothing was restarted: it takes effect at the next boot."
