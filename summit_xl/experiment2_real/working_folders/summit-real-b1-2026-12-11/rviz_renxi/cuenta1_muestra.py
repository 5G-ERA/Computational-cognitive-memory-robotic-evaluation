import json, math, os, sys, yaml, numpy as np
from PIL import Image
D = sys.argv[1]; MJ = sys.argv[2]; y = yaml.safe_load(open(D + "/rbk_2026_09_17_16_23_20.yaml"))
im = np.array(Image.open(os.path.join(D, y["image"])).convert("L"), dtype=float)
occ = np.flipud((255.0 - im) / 255.0 > float(y["occupied_thresh"])); res = float(y["resolution"]); ox, oy = y["origin"][0], y["origin"][1]
iy, ix = np.nonzero(occ); W = np.stack([ox + (ix + 0.5) * res, oy + (iy + 0.5) * res], axis=1)
m = json.load(open(MJ)); ds = []
def R(q):
    x, y_, z, w = q
    return np.array([[1-2*(y_*y_+z*z), 2*(x*y_-z*w), 2*(x*z+y_*w)], [2*(x*y_+z*w), 1-2*(x*x+z*z), 2*(y_*z-x*w)], [2*(x*z-y_*w), 2*(y_*z+x*w), 1-2*(x*x+y_*y_)]])
for s in m["scans"]:
    r = np.array([np.nan if v is None else v for v in s["ranges"]], dtype=float); a = s["angle_min"] + np.arange(len(r)) * s["angle_increment"]
    ok = np.isfinite(r) & (r > max(s["range_min"], 0.3)) & (r < min(s["range_max"], 8.0))
    P = np.stack([r[ok]*np.cos(a[ok]), r[ok]*np.sin(a[ok]), np.zeros(ok.sum())], axis=1)
    M = (R(s["map_from_scan_frame"]["q_xyzw"]) @ P.T).T + np.array(s["map_from_scan_frame"]["t"])
    ds.append(np.sqrt(((M[:, None, :2] - W[None]) ** 2).sum(axis=2)).min(axis=1))
d = np.concatenate(ds); a = m["amcl"][-1]
print(json.dumps({"barridos": len(m["scans"]), "celdas_ocupadas": int(len(W)), "puntos": int(len(d)), "mediana_cm": round(float(np.median(d)*100), 1), "p75_cm": round(float(np.percentile(d, 75)*100), 1), "p90_cm": round(float(np.percentile(d, 90)*100), 1),
  "dentro_5cm": round(float((d <= .05).mean()), 3), "dentro_10cm": round(float((d <= .10).mean()), 3), "mas_de_30cm": round(float((d > .30).mean()), 3),
  "amcl_sigma": {"x_cm": round(math.sqrt(a["cov_xx"])*100, 1), "y_cm": round(math.sqrt(a["cov_yy"])*100, 1), "yaw_grados": round(math.degrees(math.sqrt(a["cov_yawyaw"])), 2)},
  "amcl_distintos": len({(round(p["x"], 4), round(p["y"], 4), round(p["cov_xx"], 6)) for p in m["amcl"]})}, indent=1))
