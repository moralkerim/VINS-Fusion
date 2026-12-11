#!/bin/bash
# Build VINS-Fusion inside the vins-fusion container: ./build.sh  (from the repo root)
set -e
source /opt/ros/melodic/setup.bash
cd /workspace/catkin_ws
# ./ws on the host is also visible as src/VINS-Fusion/ws; keep catkin from crawling it
touch /workspace/catkin_ws/CATKIN_IGNORE
catkin config --extend /opt/ros/melodic --cmake-args -DCMAKE_BUILD_TYPE=Release >/dev/null
catkin build -j"$(nproc)" "$@"
echo "Built. New shells source devel/setup.bash automatically; this one: source /workspace/catkin_ws/devel/setup.bash"
