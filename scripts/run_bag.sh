#!/bin/bash
# Run VINS-Fusion headless on one ROS1 bag, inside the vins-fusion container.
#
#   scripts/run_bag.sh [-l] [-r RATE] CONFIG.yaml BAG OUT_DIR
#
#   -l       also run loop_fusion (writes vio_loop.csv)
#   -r RATE  rosbag play rate (default 1.0; VINS runs in real time, faster rates drop frames)
#
# The config's folder is copied to OUT_DIR/config with output_path and pose_graph_save_path
# pointed at OUT_DIR, so upstream configs stay untouched. Each run gets its own roscore on a
# free port, so several runs can go in parallel. Outputs: vio.csv (+ vio_loop.csv), and the
# same as TUM (vio.tum, vio_loop.tum) for evo, plus vins.log / loop.log / play.log.
set -eo pipefail
LOOP=0; RATE=1.0
while getopts "lr:" o; do case $o in l) LOOP=1;; r) RATE=$OPTARG;; *) exit 2;; esac; done
shift $((OPTIND-1))
[ $# -eq 3 ] || { sed -n '2,13p' "$0"; exit 2; }
CFG=$(readlink -f "$1"); BAG=$(readlink -f "$2"); OUT=$3
HERE=$(cd "$(dirname "$0")" && pwd)

source /opt/ros/melodic/setup.bash
source /workspace/catkin_ws/devel/setup.bash
set -u   # only after sourcing: the ROS setup scripts read unset variables

mkdir -p "$OUT/config" "$OUT/pose_graph"; OUT=$(readlink -f "$OUT")
rm -f "$OUT"/vio.csv "$OUT"/vio_loop.csv
cp "$(dirname "$CFG")"/*.yaml "$OUT/config/"
RUNCFG="$OUT/config/$(basename "$CFG")"
sed -i -e "s|^output_path:.*|output_path: \"$OUT/\"|" \
       -e "s|^pose_graph_save_path:.*|pose_graph_save_path: \"$OUT/pose_graph/\"|" "$RUNCFG"

PORT=$(python3 -c 'import socket;s=socket.socket();s.bind(("",0));print(s.getsockname()[1])')
export ROS_MASTER_URI=http://localhost:$PORT ROS_HOSTNAME=localhost
export ROS_LOG_DIR="$OUT/roslog" ROS_HOME="$OUT/ros"   # per run: parallel roscores race on one ROS_HOME
roscore -p "$PORT" >"$OUT/roscore.log" 2>&1 & PIDS=($!)
trap 'kill "${PIDS[@]}" 2>/dev/null || true; wait 2>/dev/null || true' EXIT
for i in $(seq 100); do rostopic list >/dev/null 2>&1 && break; sleep 0.2; done
rostopic list >/dev/null 2>&1 || { echo "roscore did not start, see $OUT/roscore.log" >&2; exit 1; }

stdbuf -oL -eL rosrun vins vins_node "$RUNCFG" >"$OUT/vins.log" 2>&1 & PIDS+=($!)
if [ $LOOP -eq 1 ]; then
  rosrun loop_fusion loop_fusion_node "$RUNCFG" >"$OUT/loop.log" 2>&1 & PIDS+=($!)
fi
sleep 2
rosbag play -q -r "$RATE" "$BAG" >"$OUT/play.log" 2>&1
sleep 3

python3 "$HERE/vio_to_tum.py" "$OUT/vio.csv" "$OUT/vio.tum"
[ -f "$OUT/vio_loop.csv" ] && python3 "$HERE/vio_to_tum.py" "$OUT/vio_loop.csv" "$OUT/vio_loop.tum"
echo "done: $OUT"
