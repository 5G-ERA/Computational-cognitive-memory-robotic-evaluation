#!/usr/bin/env python3
"""Encargo «azar_gpuedge» (24-nov-2026): ensayo.py de b1v1 SIN cambios en lo que manda, más registro de llegadas.

Hereda Ensayo y sólo añade suscripciones que apuntan la hora de pared de llegada (y el sello, si lo hay) de cada
mensaje mientras graba el ensayo:
  cmd_nav   /robot/cmd_vel_nav           (una por ciclo del controller_server)
  fp_l/fp_g /robot/{local,global}_costmap/published_footprint
  cm_l/cm_g /robot/{local,global}_costmap/costmap  (sello del mensaje)
  paso      /sim/holgura                 (una por paso de física del simulador)
  scan      /robot/top_laser/scan        (sello = captura)
  amcl      /robot/amcl_pose
Lo añade a las trazas como «llegadas». Lo demás es ensayo.main tal cual.
"""
import time
import ensayo
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import PolygonStamped, PoseWithCovarianceStamped, Twist
from nav_msgs.msg import OccupancyGrid
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Float32

TOPICS = dict(cmd_nav=(Twist, "/robot/cmd_vel_nav"), fp_l=(PolygonStamped, "/robot/local_costmap/published_footprint"),
              fp_g=(PolygonStamped, "/robot/global_costmap/published_footprint"),
              cm_l=(OccupancyGrid, "/robot/local_costmap/costmap"), cm_g=(OccupancyGrid, "/robot/global_costmap/costmap"),
              paso=(Float32, "/sim/holgura"), scan=(LaserScan, "/robot/top_laser/scan"),
              amcl=(PoseWithCovarianceStamped, "/robot/amcl_pose"))


class EnsayoAz(ensayo.Ensayo):
    def __init__(self):
        super().__init__()
        self.lleg = {k: [] for k in TOPICS}
        for k, (tipo, top) in TOPICS.items():
            self.create_subscription(tipo, top, self._cb(k), qos_profile_sensor_data if k == "scan" else 50)   # el láser del simulador va best effort

    def _cb(self, k):
        def f(m):
            if self.grab:
                st = None
                h = getattr(m, "header", None)
                if h is not None:
                    st = round(h.stamp.sec + h.stamp.nanosec * 1e-9, 4)
                self.lleg[k].append((round(time.time(), 4), st))
        return f

    def navega_b1(self):
        self.lleg = {k: [] for k in TOPICS}
        d = super().navega_b1()
        if d.get("_trazas") is not None:
            d["_trazas"]["llegadas"] = self.lleg
        return d


ensayo.Ensayo = EnsayoAz

if __name__ == "__main__":
    ensayo.main()
