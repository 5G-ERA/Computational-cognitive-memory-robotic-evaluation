#!/usr/bin/env python3
"""Independent second count (B): laser beam points vs occupied cells of a ROS map,
plus AMCL covariance of the last pose. Written from the brief's definitions only."""
import hashlib
import json
import math
import os
import sys

import numpy as np
import yaml
from PIL import Image

HOME = os.path.expanduser("~")
IN_JSON = os.path.join(HOME, "summit_sesiones/20261211/rviz_renxi/muestra_cruda_1.json")
MAP_YAML = "/home/ros/Desktop/extraccion_20260917/mapa/rbk_2026_09_17_16_23_20.yaml"
OUT_DIR = os.path.join(HOME, "summit_sesiones/20261211/rviz_renxi/segundo_recuento_b")
OUT_JSON = os.path.join(OUT_DIR, "resultado.json")

R_LO_FLOOR = 0.3
R_HI_CAP = 8.0


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rot_from_quat(q):
    x, y, z, w = [float(v) for v in q]
    n = math.sqrt(x * x + y * y + z * z + w * w)
    x, y, z, w = x / n, y / n, z / n, w / n
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]), n


def load_occupied_centres(yaml_path):
    with open(yaml_path) as f:
        meta = yaml.safe_load(f)
    img_path = os.path.join(os.path.dirname(yaml_path), meta["image"])
    im = Image.open(img_path)
    mode = im.mode
    if im.mode != "L":
        # not expected; average colour channels (alpha ignored) as map_server does
        arr = np.asarray(im.convert("RGB"), dtype=np.float64).mean(axis=2)
    else:
        arr = np.asarray(im, dtype=np.float64)
    H, W = arr.shape
    res = float(meta["resolution"])
    ox, oy = float(meta["origin"][0]), float(meta["origin"][1])
    oyaw = float(meta["origin"][2]) if len(meta["origin"]) > 2 else 0.0
    thr = float(meta["occupied_thresh"])
    negate = int(meta.get("negate", 0))
    grey = 255.0 - arr if negate else arr
    p = (255.0 - grey) / 255.0
    occ = p > thr
    rows, cols = np.nonzero(occ)
    # row 0 = top of map; origin = lower-left corner of lower-left pixel
    cx = ox + (cols + 0.5) * res
    cy = oy + (H - 1 - rows + 0.5) * res
    info = {
        "image": img_path, "image_mode": mode, "width_px": W, "height_px": H,
        "resolution": res, "origin": [ox, oy, oyaw], "occupied_thresh": thr,
        "negate": negate, "mode": meta.get("mode"),
        "map_extent_x": [ox, ox + W * res], "map_extent_y": [oy, oy + H * res],
        "grey_values_present": sorted(int(v) for v in np.unique(arr)),
    }
    return np.column_stack([cx, cy]), info


def nearest_dist(points, cells, chunk=2000):
    out = np.empty(len(points))
    c2 = (cells ** 2).sum(axis=1)
    for i in range(0, len(points), chunk):
        p = points[i:i + chunk]
        d2 = (p ** 2).sum(axis=1)[:, None] + c2[None, :] - 2.0 * p @ cells.T
        j = np.argmin(d2, axis=1)
        # recompute exactly for the chosen cell to avoid cancellation error
        diff = p - cells[j]
        out[i:i + chunk] = np.sqrt((diff ** 2).sum(axis=1))
    return out


def nearest_dist_exact_check(points, cells, idx):
    best = np.full(len(idx), np.inf)
    for k, i in enumerate(idx):
        diff = cells - points[i]
        best[k] = np.sqrt((diff ** 2).sum(axis=1)).min()
    return best


def main():
    in_sha = sha256(IN_JSON)
    with open(IN_JSON) as f:
        data = json.load(f)
    scans = data["scans"]
    amcl = data["amcl"]

    cells, map_info = load_occupied_centres(MAP_YAML)

    pts = []
    counts = {"beams_total": 0, "null": 0, "nonfinite": 0, "out_of_window": 0, "kept": 0}
    quat_norms = []
    per_scan_kept = []
    for s in scans:
        amin = float(s["angle_min"])
        ainc = float(s["angle_increment"])
        lo = max(float(s["range_min"]), R_LO_FLOOR)
        hi = min(float(s["range_max"]), R_HI_CAP)
        R, qn = rot_from_quat(s["map_from_scan_frame"]["q_xyzw"])
        quat_norms.append(qn)
        t = np.array([float(v) for v in s["map_from_scan_frame"]["t"]])
        kept_here = 0
        for i, r in enumerate(s["ranges"]):
            counts["beams_total"] += 1
            if r is None:
                counts["null"] += 1
                continue
            r = float(r)
            if not math.isfinite(r):
                counts["nonfinite"] += 1
                continue
            if not (lo < r < hi):
                counts["out_of_window"] += 1
                continue
            a = amin + i * ainc
            p = np.array([r * math.cos(a), r * math.sin(a), 0.0])
            pm = R @ p + t
            pts.append((pm[0], pm[1]))
            kept_here += 1
        counts["kept"] += kept_here
        per_scan_kept.append(kept_here)
    pts = np.array(pts)

    d = nearest_dist(pts, cells)
    # spot-check the vectorised distance against a plain loop on a sample
    # full check: plain per-point loop over all cells (data are small)
    sample = np.arange(len(pts))
    chk = nearest_dist_exact_check(pts, cells, sample)
    max_chk_err = float(np.max(np.abs(chk - d[sample])))

    ex = map_info["map_extent_x"]
    ey = map_info["map_extent_y"]
    outside = int(np.sum((pts[:, 0] < ex[0]) | (pts[:, 0] > ex[1]) |
                         (pts[:, 1] < ey[0]) | (pts[:, 1] > ey[1])))

    pct_linear = {q: float(np.percentile(d, q)) for q in (50, 75, 90)}
    # alternative definitions, for transparency only
    # numpy 1.21 on gpuedge: keyword is "interpolation" (renamed "method" in 1.22)
    pct_lower = {q: float(np.percentile(d, q, interpolation="lower")) for q in (50, 75, 90)}
    pct_higher = {q: float(np.percentile(d, q, interpolation="higher")) for q in (50, 75, 90)}
    n = len(d)
    A = {
        "n_scans": len(scans),
        "n_occupied_cells": int(len(cells)),
        "n_points": int(n),
        "median_d_cm": round(pct_linear[50] * 100, 1),
        "p75_d_cm": round(pct_linear[75] * 100, 1),
        "p90_d_cm": round(pct_linear[90] * 100, 1),
        "share_d_le_0.05": round(float(np.sum(d <= 0.05)) / n, 3),
        "share_d_le_0.10": round(float(np.sum(d <= 0.10)) / n, 3),
        "share_d_gt_0.30": round(float(np.sum(d > 0.30)) / n, 3),
        "percentile_method": "numpy.percentile default (linear interpolation, type 7)",
        "percentiles_alt_cm": {
            "lower": {str(k): round(v * 100, 1) for k, v in pct_lower.items()},
            "higher": {str(k): round(v * 100, 1) for k, v in pct_higher.items()},
        },
        "raw_counts_d": {
            "le_0.05": int(np.sum(d <= 0.05)),
            "le_0.10": int(np.sum(d <= 0.10)),
            "gt_0.30": int(np.sum(d > 0.30)),
        },
        "d_min_cm": round(float(d.min()) * 100, 2),
        "d_max_cm": round(float(d.max()) * 100, 1),
        "d_mean_cm": round(float(d.mean()) * 100, 1),
    }

    last = amcl[-1]
    triples = {(float(a["cov_xx"]), float(a["cov_yy"]), float(a["cov_yawyaw"])) for a in amcl}
    B = {
        "n_amcl": len(amcl),
        "last_sigma_x_cm": round(math.sqrt(float(last["cov_xx"])) * 100, 1),
        "last_sigma_y_cm": round(math.sqrt(float(last["cov_yy"])) * 100, 1),
        "last_sigma_yaw_deg": round(math.degrees(math.sqrt(float(last["cov_yawyaw"]))), 2),
        "n_distinct_cov_triples": len(triples),
    }

    # extra diagnostics (do not change A/B): range span, AMCL pose vs scan TF
    finite_r = [float(r) for s in scans for r in s["ranges"]
                if r is not None and math.isfinite(float(r))]
    poses = {(float(a["x"]), float(a["y"]), tuple(float(v) for v in a["q_zw"])) for a in amcl}
    qz, qw = [float(v) for v in last["q_zw"]]  # assumed order [qz, qw]
    amcl_yaw = math.degrees(2 * math.atan2(qz, qw))
    mb = scans[-1]["map_from_base"]
    tf_yaw = math.degrees(2 * math.atan2(float(mb["q_xyzw"][2]), float(mb["q_xyzw"][3])))
    pose_cmp = {
        "last_amcl_xy_m": [float(last["x"]), float(last["y"])],
        "last_amcl_yaw_deg_assuming_q_zw_is_qz_qw": round(amcl_yaw, 3),
        "last_scan_map_from_base_xy_m": [float(mb["t"][0]), float(mb["t"][1])],
        "last_scan_map_from_base_yaw_deg": round(tf_yaw, 3),
        "dx_cm": round((float(mb["t"][0]) - float(last["x"])) * 100, 2),
        "dy_cm": round((float(mb["t"][1]) - float(last["y"])) * 100, 2),
        "dyaw_deg": round(tf_yaw - amcl_yaw, 3),
    }

    diag = {
        "finite_range_min_max_m": [min(finite_r), max(finite_r)],
        "n_distinct_amcl_poses": len(poses),
        "amcl_vs_scan_tf": pose_cmp,
        "beam_counts": counts,
        "per_scan_kept": per_scan_kept,
        "beams_per_scan": sorted(set(len(s["ranges"]) for s in scans)),
        "quat_norm_range": [min(quat_norms), max(quat_norms)],
        "points_outside_map_extent": outside,
        "vectorised_vs_loop_max_abs_err_m": max_chk_err,
        "map": map_info,
    }

    result = {
        "input_json": IN_JSON,
        "input_sha256": in_sha,
        "input_sha256_12": in_sha[:12],
        "map_yaml": MAP_YAML,
        "script": os.path.abspath(__file__),
        "A": A,
        "B": B,
        "diagnostics": diag,
    }
    with open(OUT_JSON, "w") as f:
        json.dump(result, f, indent=2)
    json.dump(result, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
