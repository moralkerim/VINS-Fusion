# VINS-Fusion in Docker (CoopSLAM baro paper baseline)

Unmodified upstream VINS-Fusion (`be55a93`) plus a Docker setup laid out like the `orbslam3`
container (`~/ORB_SLAM3`). Used for baro paper item C4/E5 (`moralkerim/ORB_SLAM3#14`).
Full notes: CoopSLAM vault, `vins-fusion/README.md`.

## Build and start

    docker compose build        # ros:melodic-perception + Ceres 1.14.0 + pytools (rosbags, evo)
    docker compose up -d
    docker exec -it vins-fusion bash
    ./build.sh                  # catkin build into ./ws (git-ignored)

Mounts: `./ws` -> `/workspace/catkin_ws`, repo -> `/workspace/catkin_ws/src/VINS-Fusion`,
`~/soron-container/slam/datasets` -> `/datasets` (ro, override `DATASETS=`),
`~/datasets` -> `/data` (rw, override `DATA=`).

## Run

    scripts/run_bag.sh [-l] [-r RATE] CONFIG.yaml BAG OUT_DIR
    evo_ape tum GT.txt OUT_DIR/vio_loop.tum -a

`-l` adds loop_fusion. Each run gets its own roscore (free port) and ROS_HOME, so runs can go
in parallel. Results: `vio.csv`/`vio.tum` (odometry), `vio_loop.csv`/`vio_loop.tum` (after loops).

ROS2 bags: `rosbags-convert --src /datasets/<bag> --dst /data/ros1/<bag>.bag`
(pick topics with `--include-topic` if it hits ROS2-only message types).

## Smoke test, EuRoC MH_01_easy (2026-12-11), APE RMSE [m], SE3

| arm | vio | vio_loop |
|---|---|---|
| mono + IMU | 0.181 | 0.066 |
| stereo + IMU (2 runs) | 0.261 / 0.251 | 0.184 / 0.178 |
