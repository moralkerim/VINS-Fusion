#!/usr/bin/env python3
"""Run VINS-Fusion N times on one bag and lay the runs out like the ORB-SLAM3 harness.

    python3 scripts/batch.py CONFIG.yaml BAG SEQ OUT [--n 6] [--jobs 3] [--baro-sigma S]

Each run goes to OUT/raw/SEQ/rI (run_bag.sh -l), then two harness arms are filled from it:
OUT/vins_vio/SEQ/rI (sliding-window odometry) and OUT/vins_loop/SEQ/rI (after loop_fusion), each
with f_run_world.txt, kf_run.txt, log.txt and metrics.json. --baro-sigma also runs global_fusion
with the barometer and fills vins_baro (smoothed at the end) and vins_baro_online (causal). On the
ORB-SLAM3 side
`harness.py <config> --eval-only` scores them with the same traj_metrics code.

A VINS failure reboots the estimator into a new world frame, like a new ORB-SLAM3 map. The run
is split at each "system reboot!" and the longest segment is kept (the largest map); the log
reports "There are K maps" with K the number of segments that published poses.
"""
import argparse
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))


def segments(log):
    seg, seg_of = 0, {}
    for line in open(log, errors="replace"):
        if "system reboot!" in line:
            seg += 1
        else:
            m = re.match(r"time: ([0-9.]+), t:", line)
            if m:
                seg_of[round(float(m.group(1)), 3)] = seg
    return seg_of


def split(tum, seg_of, keep):
    out = []
    for line in open(tum):
        t = float(line.split()[0])
        s = seg_of.get(round(t, 3))
        if s is None:
            s = max([v for k, v in seg_of.items() if k <= t] or [0])
        if s == keep:
            out.append(line)
    return out


def one(job):
    cfg, bag, seq, out, i, sigma = job
    raw = os.path.join(out, "raw", seq, "r%d" % i)
    flags = ["-l"] + (["-g", str(sigma)] if sigma else [])
    rc = subprocess.call([os.path.join(HERE, "run_bag.sh")] + flags + [cfg, bag, raw],
                         stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    seg_of = segments(os.path.join(raw, "vins.log")) if os.path.exists(os.path.join(raw, "vins.log")) else {}
    spans = {}
    for t, s in seg_of.items():
        lo, hi = spans.get(s, (t, t))
        spans[s] = (min(lo, t), max(hi, t))
    keep = max(spans, key=lambda s: spans[s][1] - spans[s][0]) if spans else 0
    loop = os.path.join(raw, "vio_loop.tum")
    arms = [("vins_vio", os.path.join(raw, "vio.tum")), ("vins_loop", loop)]
    if sigma:
        arms += [("vins_baro", os.path.join(raw, "vio_global_final.tum")),
                 ("vins_baro_online", os.path.join(raw, "vio_global.tum"))]
    for arm, src in arms:
        d = os.path.join(out, arm, seq, "r%d" % i)
        os.makedirs(d, exist_ok=True)
        for name, path in (("f_run_world.txt", src), ("kf_run.txt", loop)):
            lines = split(path, seg_of, keep) if os.path.exists(path) else []
            open(os.path.join(d, name), "w").writelines(lines)
        with open(os.path.join(d, "log.txt"), "w") as f:
            f.write("VINS-Fusion run %s, kept segment %d\nThere are %d maps\n" % (raw, keep, len(spans)))
        with open(os.path.join(d, "metrics.json"), "w") as f:
            f.write('{"returncode": %d}\n' % rc)
    print("%s r%d: rc %d, %d segment(s), kept %d" % (seq, i, rc, len(spans), keep), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("bag")
    ap.add_argument("seq")
    ap.add_argument("out")
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--baro-sigma", type=float, help="run global_fusion with the barometer, altitude sigma [m]")
    a = ap.parse_args()
    jobs = [(os.path.abspath(a.config), os.path.abspath(a.bag), a.seq, os.path.abspath(a.out), i, a.baro_sigma)
            for i in range(1, a.n + 1)]
    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(one, jobs))


if __name__ == "__main__":
    main()
