import json, glob, os, math, pickle, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import geo
D = geo.D; CX, CY = -3.90, 1.25
T = pickle.load(open("travesias.pkl", "rb")); R = pickle.load(open("rectas_fotos.pkl", "rb"))
toques = {"154020": "4 R", "154410": "0", "154737": "3 R", "154937": "1 R", "155136": "many", "155553": "0", "165751": "6 R", "170357": "2 R", "170754": "n/a", "171126": "0", "171427": "2 R", "172133": "n/a", "173814": "2 R"}
print("== Por donde cruzo el plano de la puerta (interpolando muestras), respecto al centro del vano del mapa ==")
print("   lateral + = a la IZQUIERDA en sentido A->B (mismo lado fisico para los dos sentidos)")
cr = {}
for f in sorted(glob.glob(os.path.join(D, "2026*.json"))):
    d = json.load(open(f)); run = os.path.basename(f)[9:15]
    if run not in toques: continue
    S = d["samples"]; o = []
    for ax in (135.0, 151.0):
        a = math.radians(ax); ux, uy = math.cos(a), math.sin(a); nx, ny = -uy, ux
        s = np.array([(p["x"] - CX) * ux + (p["y"] - CY) * uy for p in S]); l = np.array([(p["x"] - CX) * nx + (p["y"] - CY) * ny for p in S])
        idx = [i for i in range(len(s) - 1) if s[i] * s[i + 1] <= 0 and s[i] != s[i + 1]]
        if not idx: o.append((float("nan"), float("nan"))); continue
        i = idx[-1]; w = s[i] / (s[i] - s[i + 1]); o.append((l[i] + w * (l[i + 1] - l[i]), S[i]["yaw"]))
    cr[run] = o
    print("   %s %s  eje 135: lateral %+.3f m (yaw %.0f) | eje 151: lateral %+.3f m | toques (Natan): %s" % (run, os.path.basename(f)[-6], o[0][0], o[0][1], o[1][0], toques[run]))

# ---------- Figura 1 ----------
base, a9 = T["base"]["rows"], T["a9"]["rows"]; runs = sorted(set(r["run"] for r in base))
col = dict(zip(runs, ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]))
fig, ax = plt.subplots(1, 3, figsize=(17, 5.2))
for rows, mk, lab in ((base, "o", "f = 1200 px (as run)"), (a9, "s", "f = 900 px (re-computed)")):
    for r in rows:
        ax[0].scatter(r["giro"], r["eje"], c=col[r["run"]], marker=mk, s=55, alpha=0.9 if mk == "o" else 0.45, edgecolor="k", linewidth=0.5)
ax[0].axhline(135, color="k", ls="--"); ax[0].text(-17.5, 135.4, "stack door axis 135 deg", fontsize=9)
for ru in runs: ax[0].scatter([], [], c=col[ru], label="run " + ru)
ax[0].scatter([], [], c="w", edgecolor="k", marker="o", label="f=1200 (as run)"); ax[0].scatter([], [], c="w", edgecolor="k", marker="s", label="f=900 (re-computed)")
ax[0].set_xlabel("tape reading: robot yaw relative to lane axis (deg)"); ax[0].set_ylabel("lane axis in map = SLAM yaw - reading (deg)")
ax[0].set_title("Lane axis is stable: 151.0 +/- 0.5 deg (13 readings, 5 runs)"); ax[0].set_ylim(133, 155); ax[0].legend(fontsize=8, loc="center left"); ax[0].grid(alpha=0.3)
for rows, mk, lab, c in ((base, "o", "f = 1200 px (as run): slope -0.35 m/rad", "#d62728"), (a9, "s", "f = 900 px: slope +0.05 m/rad", "#1f77b4")):
    g = np.array([r["giro"] for r in rows]); e = np.array([r["res"] for r in rows]) * 100
    ax[1].scatter(g, e, c=c, marker=mk, s=50, label=lab, edgecolor="k", linewidth=0.5)
    p = np.polyfit(g, e, 1); xx = np.array([-19, 5]); ax[1].plot(xx, np.polyval(p, xx), c=c, lw=1)
ax[1].set_xlabel("tape reading: yaw relative to lane axis (deg)"); ax[1].set_ylabel("lateral(tape) - lateral(SLAM, line through map door centre) (cm)")
ax[1].set_title("Lateral reading depends on yaw only with f = 1200"); ax[1].legend(fontsize=8); ax[1].grid(alpha=0.3)
a = ax[2]
for r in a9:
    a.scatter(r["x"], r["y"], c=col[r["run"]], s=40, edgecolor="k", linewidth=0.5); a.plot([r["x"], r["px"]], [r["y"], r["py"]], c=col[r["run"]], lw=0.8)
    a.scatter(r["px"], r["py"], c=col[r["run"]], marker="x", s=40)
P = np.array([[r["px"], r["py"]] for r in a9]); c0 = P.mean(0)
for ang, st, lab in ((153.1, "-", "lane centre line fitted to x marks (153 deg)"), (151.6, ":", "same, direction from SLAM yaw (151.6 deg)")):
    u = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]); a.plot(*zip(c0 - 0.6 * u, c0 + 2.3 * u), "g" + st, lw=1.5, label=lab)
u = np.array([math.cos(math.radians(135)), math.sin(math.radians(135))]); a.plot(*zip(np.array([CX, CY]) - 2.6 * u, np.array([CX, CY]) + 0.4 * u), "k--", lw=1.2, label="stack axis: 135 deg through map door centre")
a.scatter([CX], [CY], marker="*", s=220, c="gold", edgecolor="k", zorder=5, label="map door centre (-3.90, 1.25)")
a.scatter([], [], c="gray", edgecolor="k", label="robot at each reading (SLAM)"); a.scatter([], [], c="gray", marker="x", label="lane centre implied by reading")
a.set_aspect("equal"); a.set_xlabel("map x (m)"); a.set_ylabel("map y (m)"); a.set_title("Where the tape readings put the lane in the map"); a.legend(fontsize=7, loc="upper right"); a.grid(alpha=0.3)
plt.tight_layout(); plt.savefig("fig1_tape_vs_slam.png", dpi=130); plt.close()

# ---------- Figura 2: sensibilidad sobre las fotos ----------
names = sorted(R); grp = [("pose 0 (centred)", [n for n in names if "1642" in n]), ("pose 1 (10 cm right)", [n for n in names if "1643" in n]), ("pose 2 (~10 deg left)", [n for n in names if "1644" in n or "1645" in n])]
def med(ns, **kw):
    rs = [geo.formulas(*R[n], **kw) for n in ns]; return np.mean([r["giro"] for r in rs]), np.mean([r["lat"] for r in rs]) * 100, np.mean([r["h"] for r in rs])
fig, ax = plt.subplots(1, 3, figsize=(16, 4.8)); fs = np.arange(800, 1401, 25)
cs = ["#1f77b4", "#ff7f0e", "#2ca02c"]
for (lab, ns), c in zip(grp, cs):
    v = np.array([med(ns, f=float(f)) for f in fs]); ax[0].plot(fs, v[:, 0], c=c, label=lab); ax[1].plot(fs, v[:, 1], c=c, label=lab)
    if c == cs[0]: ax[2].plot(fs, v[:, 2], "k", label="W = 0.78 m"); ax[2].plot(fs, v[:, 2] * 0.743 / 0.78, "k--", label="W = 0.743 m")
for a_, yl, tt in ((ax[0], "yaw reading (deg)", "Yaw vs assumed focal length"), (ax[1], "lateral reading (cm)", "Lateral offset vs assumed focal length"), (ax[2], "camera height implied (m)", "Camera height implied by tape spacing")):
    a_.axvline(1200, color="r", ls=":"); a_.set_xlabel("assumed focal length (px at 1280 wide)"); a_.set_ylabel(yl); a_.set_title(tt); a_.grid(alpha=0.3); a_.legend(fontsize=8)
ax[2].axhspan(1.15, 1.30, color="g", alpha=0.15); ax[2].text(810, 1.305, "plausible head-camera height of a 1.3 m robot", fontsize=8)
# barras de error para pose 0: cx +-40, roll +-2, W
g0, l0, _ = med(grp[0][1])
txt = []
for et, kw in (("cx +40 px", dict(cx=680.0)), ("cx -40 px", dict(cx=600.0)), ("roll +2 deg", dict(roll_deg=2.0)), ("roll -2 deg", dict(roll_deg=-2.0)), ("W 0.743", dict(W=0.743)), ("f 900", dict(f=900.0))):
    g, l, h = med(grp[0][1], **kw); txt.append("%-11s yaw %+.1f deg, lateral %+.1f cm" % (et, g - g0, l - l0))
ax[1].text(0.02, 0.02, "pose 0 shifts:\n" + "\n".join(txt), transform=ax[1].transAxes, fontsize=7, family="monospace", va="bottom", bbox=dict(fc="w", alpha=0.8))
plt.tight_layout(); plt.savefig("fig2_detector_sensitivity.png", dpi=130); plt.close()
print("figuras escritas")
