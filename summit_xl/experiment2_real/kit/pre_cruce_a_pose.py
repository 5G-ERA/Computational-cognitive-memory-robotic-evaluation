#!/usr/bin/env python3
"""(axial m, lateral m, rumbo rad) respecto al eje del vano del registro -> pose del mapa (x, y, yaw°). 23-nov-2026.
Convenio del registrador (H1.pose_relativa): puerta en (1.779, -4.217), eje -96.6° (A→B); axial = (p-c)·u, lateral = (p-c)·n,
con u = (cos t, sin t) y n = (-sin t, cos t); rumbo = yaw - eje.   pre_cruce_a_pose.py AXIAL LATERAL RUMBO_RAD"""
import math, sys
CX, CY, EJE = 1.779, -4.217, -96.6
def pose(s, l, h):
    t = math.radians(EJE); u = (math.cos(t), math.sin(t)); n = (-math.sin(t), math.cos(t))
    return CX + s * u[0] + l * n[0], CY + s * u[1] + l * n[1], EJE + math.degrees(h)
def rel(x, y, yaw):
    t = math.radians(EJE); u = (math.cos(t), math.sin(t)); n = (-math.sin(t), math.cos(t))
    return (x - CX) * u[0] + (y - CY) * u[1], (x - CX) * n[0] + (y - CY) * n[1], math.radians(yaw - EJE)
if __name__ == '__main__':
    s, l, h = (float(v) for v in sys.argv[1:4]); x, y, w = pose(s, l, h)
    print('PRE_X=%.3f PRE_Y=%.3f EJE=%.1f' % (x, y, w))
