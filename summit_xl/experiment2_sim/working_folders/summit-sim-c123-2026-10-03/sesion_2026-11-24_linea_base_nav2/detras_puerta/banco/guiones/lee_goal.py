#!/usr/bin/env python3
"""Lee goal.txt (feedback de NavigateToPose en texto de ros2 action send_goal) y saca una serie por mensaje."""
import math, re, sys
def lee(ruta):
    t = open(ruta).read(); out = []
    for blo in t.split("Feedback:")[1:]:
        def num(pat):
            m = re.search(pat, blo, re.S); return float(m.group(1)) if m else None
        sec = num(r"stamp:\s*sec: (\d+)"); ns = num(r"stamp:\s*sec: \d+\s*nanosec: (\d+)")
        x = num(r"position:\s*x: ([-\d.e]+)"); y = num(r"position:\s*x: [-\d.e]+\s*y: ([-\d.e]+)")
        qz = num(r"orientation:\s*x: [-\d.e]+\s*y: [-\d.e]+\s*z: ([-\d.e]+)"); qw = num(r"orientation:\s*x: [-\d.e]+\s*y: [-\d.e]+\s*z: [-\d.e]+\s*w: ([-\d.e]+)")
        nt = num(r"navigation_time:\s*sec: (\d+)"); nn = num(r"navigation_time:\s*sec: \d+\s*nanosec: (\d+)")
        dr = num(r"distance_remaining: ([-\d.e]+)"); rec = num(r"number_of_recoveries: (\d+)")
        if x is None: continue
        out.append(dict(stamp=sec + ns * 1e-9, x=x, y=y, yaw=math.degrees(2 * math.atan2(qz, qw)), t=nt + nn * 1e-9, dr=dr, rec=rec))
    return out
if __name__ == "__main__":
    s = lee(sys.argv[1]); paso = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
    print("n=%d mensajes; t de %.2f a %.2f s" % (len(s), s[0]["t"], s[-1]["t"]))
    st0 = s[0]["stamp"]; ult = -1e9; prev = None
    for e in s:
        cambio = prev is None or abs(e["x"] - prev["x"]) > 0.005 or abs(e["y"] - prev["y"]) > 0.005
        if e["t"] - ult >= paso or (cambio and e["t"] - ult >= paso / 4):
            print("t=%6.2f  stamp+%6.2f  pose=(%.3f, %.3f) yaw %7.1f  quedan %.2f  rec %d" % (e["t"], e["stamp"] - st0, e["x"], e["y"], e["yaw"], e["dr"], e["rec"]))
            ult = e["t"]
        prev = e
