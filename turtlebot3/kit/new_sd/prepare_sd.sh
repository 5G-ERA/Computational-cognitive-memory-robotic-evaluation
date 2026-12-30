#!/bin/bash
# Prepare a NEW SD card for the Waffle, after flashing "Ubuntu Server 24.04 LTS (64-bit)" for
# Raspberry Pi onto it. Linux or Mac (on Windows, edit the two files by hand: see the guide).
#
#     bash prepare_sd.sh                      # finds the card's "system-boot" partition by itself
#     bash prepare_sd.sh /path/to/system-boot # or tell it where it is
#
# It asks for three things, and never shows what you type:
#   1. the WiFi name and password, for network-config;
#   2. your public SSH key, for user-data (it finds yours, or offers to make one);
#   3. optionally, a password for logging in at the robot with a keyboard and a screen. Without it
#      the only way in is SSH with your key. Either way, sudo needs no password.
# Both files are filled and checked in a temporary folder on THIS computer. The card is written
# only at the end: the image's own copies are kept as *.orig, and the written files are compared
# with the checked ones. If you stop it before the end, the card is untouched.
#
# Written 21 Dec 2026; revised the same day after a review. Tested on a copy of a card's boot
# partition, not on a real first boot.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
B=${1:-}
if [ -z "$B" ]; then
  for c in "/Volumes/system-boot" "/media/$USER/system-boot" "/run/media/$USER/system-boot"; do
    [ -d "$c" ] && { B=$c; break; }
  done
fi
if [ -z "$B" ] || [ ! -f "$B/cmdline.txt" ] || [ ! -f "$B/config.txt" ]; then
  echo "Card not found. Insert the freshly flashed card; its partition is called 'system-boot'."
  echo "If it is mounted somewhere else:   bash $0 /path/to/system-boot"
  exit 1
fi
for f in user-data network-config; do
  [ -f "$HERE/$f" ] || { echo "Missing $HERE/$f - run this from the new_sd folder of the kit."; exit 1; }
done
W=$(mktemp -d) || { echo "Could not make a temporary folder."; exit 1; }
trap 'rm -rf "$W"' EXIT
cp "$HERE/user-data" "$HERE/network-config" "$W/" || { echo "Could not copy the kit files."; exit 1; }
echo "Card: $B   (nothing is written to it until the end)"

# Replace one placeholder in a file. Values are written as YAML double-quoted strings: backslash
# and double quote escaped; control characters are refused before we get here, so nothing else in
# a double-quoted string changes meaning. Through a temporary copy: a failure leaves the file whole.
put() {   # file  text-to-replace  replacement  [raw: write the replacement as it is]
  F="$1" OLD="$2" NEW="$3" RAW="${4:-}" perl -e '
    my ($f, $o, $n) = ($ENV{F}, $ENV{OLD}, $ENV{NEW});
    unless ($ENV{RAW}) { $n =~ s/\\/\\\\/g; $n =~ s/"/\\"/g; $n = "\"$n\""; }
    open(my $h, "<", $f) or die "cannot read $f\n"; local $/; my $t = <$h>; close $h;
    my $i = index($t, $o); die "text to replace not found in $f\n" if $i < 0;
    substr($t, $i, length($o)) = $n;
    open($h, ">", "$f.tmp") or die "cannot write $f.tmp\n"; print $h $t; close($h) or die "write failed\n";
    rename("$f.tmp", $f) or die "cannot rename $f.tmp\n";'
}
nope() { echo "$1 Nothing was written to the card. Run this again."; exit 1; }

echo
echo "1/3  WiFi (the network the robot will join; more can be added later on the robot: sudo add-wifi)"
# IFS= keeps spaces at either end: they are part of a name or a password.
IFS= read -r -p "WiFi name (SSID), exactly as your phone shows it, capitals included: " SSID || nope "No input."
IFS= read -r -s -p "WiFi password (hidden): " P1 || nope "No input."; echo
IFS= read -r -s -p "Same password again: " P2 || nope "No input."; echo
[ "$P1" = "$P2" ] || nope "The two passwords differ."
# A WPA password is 8 to 63 printable ASCII characters. A WiFi name is 1 to 32 bytes of UTF-8,
# with no control characters (a pasted line break, for example).
P="$P1" perl -e 'exit($ENV{P} =~ /\A[\x20-\x7e]{8,63}\z/ ? 0 : 1)' \
  || nope "A WPA password has 8 to 63 characters: letters, digits, spaces and ASCII symbols."
S="$SSID" perl -e 'my $s = $ENV{S}; my $ok = length($s) >= 1 && length($s) <= 32 && $s !~ /[\x00-\x1f\x7f]/;
    my $c = $s; $ok &&= utf8::decode($c) && $c !~ /[\x{80}-\x{9f}]/; exit($ok ? 0 : 1)' \
  || nope "A WiFi name has 1 to 32 bytes and no control characters."
put "$W/network-config" '"TYPE-THE-WIFI-NAME-HERE"' "$SSID" || nope "Could not fill network-config."
put "$W/network-config" '"TYPE-THE-WIFI-PASSWORD-HERE"' "$P1" || nope "Could not fill network-config."
WIFI_PASS=$P1; unset P1 P2

echo
echo "2/3  Your public SSH key (this is how you will log in to the robot)"
K=""
for k in "$HOME/.ssh/id_ed25519.pub" "$HOME/.ssh/id_ecdsa.pub" "$HOME/.ssh/id_rsa.pub"; do
  [ -f "$k" ] && { K=$k; break; }
done
if [ -z "$K" ]; then
  IFS= read -r -p "No SSH key on this computer. Make one now? [Y/n] " A || A=n
  case "$A" in n|N) nope "Without a key you could not log in." ;; esac
  ssh-keygen -t ed25519 -f "$HOME/.ssh/id_ed25519" || nope "ssh-keygen failed."
  K=$HOME/.ssh/id_ed25519.pub
fi
KEY=$(head -n1 "$K")
case "$KEY" in ssh-*|ecdsa-*) ;; *) nope "$K does not look like a public key." ;; esac
put "$W/user-data" '"PASTE-YOUR-PUBLIC-KEY-HERE"' "$KEY" || nope "Could not fill user-data."
echo "Key: $K"

echo
echo "3/3  Optional: a password for logging in at the robot with a keyboard and a screen"
IFS= read -r -s -p "Password (hidden; just Enter to skip): " W1 || W1=""; echo
CONSOLE="skipped: SSH with your key will be the only way in."
if [ -n "$W1" ]; then
  IFS= read -r -s -p "Same password again: " W2 || W2=""; echo
  [ "$W1" = "$W2" ] || nope "The two passwords differ."
  H=$(printf '%s' "$W1" | openssl passwd -6 -stdin 2>/dev/null)
  unset W1 W2
  case "$H" in
    '$6$'*) put "$W/user-data" "    lock_passwd: true
" "    lock_passwd: false
    passwd: \"$H\"
" raw || nope "Could not fill user-data."
            CONSOLE="set (stored on the card only as a hash)." ;;
    *)      CONSOLE="NOT set: this computer's openssl cannot make the hash. SSH with your key will be the only way in." ;;
  esac
fi

# Checks on the filled files, before anything touches the card.
grep -q -E '"(TYPE-THE-WIFI-NAME-HERE|TYPE-THE-WIFI-PASSWORD-HERE|PASTE-YOUR-PUBLIC-KEY-HERE)"' \
  "$W/user-data" "$W/network-config"
case $? in 0) nope "A placeholder is still there." ;; 1) ;; *) nope "Could not read the filled files." ;; esac
# If this computer has a YAML parser, read the files back and compare what comes out with what you
# typed, byte for byte.
CHECK="no YAML parser on this computer: checked by the rules above only."
if command -v ruby >/dev/null 2>&1 && ruby -ryaml -e '1' 2>/dev/null; then
  SSID="$SSID" PASS="$WIFI_PASS" KEY="$KEY" ruby -ryaml -e '
    e = ->(k) { ENV[k].dup.force_encoding("UTF-8") }
    u = YAML.load_file(ARGV[0]); n = YAML.load_file(ARGV[1]); ap = n["network"]["wifis"]["wlan0"]["access-points"]
    ok = ap.size == 1 && ap.keys[0] == e["SSID"] && ap.values[0]["password"] == e["PASS"] &&
         u["users"][0]["ssh_authorized_keys"][0] == e["KEY"]
    exit(ok ? 0 : 1)' "$W/user-data" "$W/network-config" 2>/dev/null \
    || nope "The filled files do not read back as typed."
  CHECK="read back with a YAML parser: name, password and key exactly as typed."
elif python3 -c 'import yaml' 2>/dev/null; then
  SSID="$SSID" PASS="$WIFI_PASS" KEY="$KEY" python3 -c '
import os, sys, yaml
u = yaml.safe_load(open(sys.argv[1])); n = yaml.safe_load(open(sys.argv[2])); ap = n["network"]["wifis"]["wlan0"]["access-points"]
e = lambda k: os.fsencode(os.environ[k]).decode("utf-8")
ok = len(ap) == 1 and list(ap)[0] == e("SSID") and list(ap.values())[0]["password"] == e("PASS") and u["users"][0]["ssh_authorized_keys"][0] == e("KEY")
sys.exit(0 if ok else 1)' "$W/user-data" "$W/network-config" 2>/dev/null \
    || nope "The filled files do not read back as typed."
  CHECK="read back with a YAML parser: name, password and key exactly as typed."
fi
unset WIFI_PASS

# Now the card: keep the image's own copies once, then write, then compare.
for f in user-data network-config; do
  if [ -f "$B/$f" ] && [ ! -f "$B/$f.orig" ]; then
    cp "$B/$f" "$B/$f.orig" || nope "Could not back up $f on the card."
  fi
done
for f in user-data network-config; do
  cp "$W/$f" "$B/$f.new" && mv -f "$B/$f.new" "$B/$f" || { echo "Could not write $f to the card - the card is NOT ready."; exit 1; }
done
sync || { echo "sync failed - the card is NOT ready. Run this again."; exit 1; }
for f in user-data network-config; do
  cmp -s "$W/$f" "$B/$f" || { echo "$f on the card differs from the checked one - the card is NOT ready. Run this again."; exit 1; }
done

echo
echo "Console password: $CONSOLE"
echo "Files: $CHECK"
echo "Card ready. Eject it, put it in the robot's Pi, switch on, and wait 20-30 minutes with"
echo "internet (first-boot install). Then:  ssh ubuntu@turtlebot.local   and   tb3 status"
