#!/usr/bin/env python
"""Convert a VINS-Fusion result csv to TUM.

vio.csv / vio_loop.csv rows are `t_ns,x,y,z,qw,qx,qy,qz[,vx,vy,vz],` with the IMU (body) pose in
the VINS world frame (gravity-aligned, z up). TUM is `t_s x y z qx qy qz qw`.
Works with Python 2.7 and 3 (the container's system python is ROS Melodic's).
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
n = 0
with open(src) as f, open(dst, "w") as g:
    for line in f:
        v = [s for s in line.strip().split(",") if s]
        if len(v) < 8:
            continue
        t = int(float(v[0])) / 1e9
        x, y, z, qw, qx, qy, qz = v[1:8]
        g.write("%.9f %s %s %s %s %s %s %s\n" % (t, x, y, z, qx, qy, qz, qw))
        n += 1
print("%s: %d poses -> %s" % (src, n, dst))
