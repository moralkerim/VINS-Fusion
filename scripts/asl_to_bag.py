#!/usr/bin/env python2
"""Write an ASL folder (as converted for ORB-SLAM3) to a ROS1 bag, so VINS-Fusion gets the same input.

    python2 scripts/asl_to_bag.py ASL_DIR OUT.bag

Reads mav0/cam0 (mono8 /cam0/image_raw), mav0/imu0 (/imu0) and, if present, mav0/baro0
(/baro0 FluidPressure, Pa). Timestamps are taken as they are in the csv files, so any time
offsets the ASL conversion applied carry over unchanged.
"""
import csv
import os
import sys

import cv2
import rosbag
import rospy
from cv_bridge import CvBridge
from sensor_msgs.msg import FluidPressure, Imu


def rows(path):
    with open(path) as f:
        for r in csv.reader(f):
            if r and not r[0].startswith("#"):
                yield r


def stamp(ns):
    ns = int(ns)
    return rospy.Time(ns // 1000000000, ns % 1000000000)


def main(asl, out):
    mav = os.path.join(asl, "mav0")
    bridge = CvBridge()
    n = {"cam0": 0, "imu0": 0, "baro0": 0}
    with rosbag.Bag(out, "w") as bag:
        for r in rows(os.path.join(mav, "imu0/data.csv")):
            m = Imu()
            m.header.stamp, m.header.frame_id = stamp(r[0]), "imu0"
            m.angular_velocity.x, m.angular_velocity.y, m.angular_velocity.z = map(float, r[1:4])
            m.linear_acceleration.x, m.linear_acceleration.y, m.linear_acceleration.z = map(float, r[4:7])
            bag.write("/imu0", m, m.header.stamp)
            n["imu0"] += 1
        baro = os.path.join(mav, "baro0/data.csv")
        if os.path.exists(baro):
            for r in rows(baro):
                m = FluidPressure()
                m.header.stamp, m.header.frame_id = stamp(r[0]), "baro0"
                m.fluid_pressure = float(r[1])
                bag.write("/baro0", m, m.header.stamp)
                n["baro0"] += 1
        for r in rows(os.path.join(mav, "cam0/data.csv")):
            img = cv2.imread(os.path.join(mav, "cam0/data", r[1].strip()), cv2.IMREAD_GRAYSCALE)
            m = bridge.cv2_to_imgmsg(img, "mono8")
            m.header.stamp, m.header.frame_id = stamp(r[0]), "cam0"
            bag.write("/cam0/image_raw", m, m.header.stamp)
            n["cam0"] += 1
    print("%s -> %s: %s" % (asl, out, n))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
