#!/usr/bin/env python3
"""Latido DE MENTIRA: escribe $LATIDO cada 0,5 s. Con $STUB_DIR/LASER_MUDO deja de renovar «scan» (láser mudo)."""
import json, os, sys, time
lat, st = os.environ["LATIDO"], os.environ["STUB_DIR"]
scan = time.time()
while not os.path.exists(st + "/FIN_LATIDO"):
    if not os.path.exists(st + "/LASER_MUDO"):
        scan = time.time()
    open(lat + ".tmp", "w").write(json.dumps({"scan": scan, "map_odom": time.time()})); os.replace(lat + ".tmp", lat)
    time.sleep(0.5)
