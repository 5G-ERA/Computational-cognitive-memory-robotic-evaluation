import re, sys, math, json
def parse(path):
    t = open(path).read()
    blocks = t.split("Feedback:")[1:]
    out = []
    for b in blocks:
        def g(p):
            m = re.search(p, b, re.S); return m
        st = g(r"stamp:\s*\n\s*sec: (\d+)\s*\n\s*nanosec: (\d+)")
        pos = g(r"position:\s*\n\s*x: (\S+)\s*\n\s*y: (\S+)")
        q = g(r"orientation:\s*\n\s*x: \S+\s*\n\s*y: \S+\s*\n\s*z: (\S+)\s*\n\s*w: (\S+)")
        nt = g(r"navigation_time:\s*\n\s*sec: (\d+)\s*\n\s*nanosec: (\d+)")
        d = g(r"distance_remaining: (\S+)")
        rc = g(r"number_of_recoveries: (\d+)")
        if not (st and pos and nt and d): continue
        out.append(dict(stamp=int(st.group(1))+int(st.group(2))*1e-9, x=float(pos.group(1)), y=float(pos.group(2)),
                        yaw=math.degrees(2*math.atan2(float(q.group(1)), float(q.group(2)))),
                        nt=int(nt.group(1))+int(nt.group(2))*1e-9, d=float(d.group(1)), rec=int(rc.group(1)) if rc else None))
    return out
if __name__ == "__main__":
    fb = parse(sys.argv[1])
    print(len(fb), "feedbacks")
    last = None
    for f in fb:
        key = (round(f['x'],3), round(f['y'],3), round(f['d'],2))
        if key != last:
            print("nt=%6.2f stamp=%.3f  (%.3f, %.3f) yaw %.1f  d=%.3f rec=%s" % (f['nt'], f['stamp'], f['x'], f['y'], f['yaw'], f['d'], f['rec']))
            last = key
