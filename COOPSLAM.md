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
`~/datasets` -> `/data` (rw, override `DATA=`), `~/ORB_SLAM3/datasets/asl` -> `/asl`
(ro, override `ASL=`).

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

## Baro-paper comparison (same input as ORB-SLAM3)

    source /opt/ros/melodic/setup.bash
    python2 scripts/asl_to_bag.py /asl/insane/mars_12_fov /data/ros1/asl/mars_12_fov.bag
    python3 scripts/batch.py config/coopslam/insane/mono_imu.yaml /data/ros1/asl/mars_12_fov.bag \
        mars_12_fov /data/runs/vins_fusion_baseline --n 6 --jobs 6
    # orbslam3 container: score with the paper's metric code
    pytools scripts/harness.py /data/runs/vins_fusion_baseline/harness.yaml --eval-only

`asl_to_bag.py` writes the ASL folders ORB-SLAM3 runs on (rectified images, IMU with offsets
applied, baro) to a ROS1 bag. `batch.py` stores runs in the ORB-SLAM3 harness layout as two arms,
`vins_vio` (odometry) and `vins_loop` (after loop_fusion); a run that reboots is split and its
longest segment kept, like ORB-SLAM3's largest map. Harness config:
`config/coopslam/harness/vins_baseline.yaml`.

Configs in `config/coopslam/`: calibration copied from the ORB-SLAM3 settings of the same
sequences. IMU noise was picked on one sequence per dataset, because the two systems define it
differently: Gazebo uses the VINS EuRoC defaults (the ORB-SLAM3 values mapped over diverge on the
near-ideal sim IMU), INSANE uses the ORB-SLAM3 values x the VINS/ORB EuRoC ratio (the VINS
defaults diverge on the vibrating PX4 IMU).

Results 2026-12-11 (N=6, median, after loop closure): APE Gazebo loops 8.44 m, Gazebo drift
17.9 m, mars_12 14.5 m, mars_3 2.26 m, mars_4 28.7 m, mars_11 diverged. Full table and comparison
with ORB-SLAM3: CoopSLAM vault, `vins-fusion/README.md`.

## Barometer in global_fusion (literature placement baseline)

`global_fusion` can take the barometer instead of GPS (off by default; upstream GPS behaviour
unchanged):

    rosrun global_fusion global_fusion_node _use_baro:=true _baro_sigma:=1.0 _output_path:=OUT
    # params: use_baro (false), baro_topic (/baro0, FluidPressure), baro_sigma (1.0 m),
    #         output_path (upstream default /home/tony-ws1/output/)

Each VIO pose gets an altitude-only factor, (t_z - z_datum - (h - h0)) / sigma with Huber(1.0),
where h is ISA pressure altitude interpolated at the pose time and the first reading is the datum.
With no GPS the first pose is held fixed (altitude leaves x, y and yaw free). Outputs:
`vio_global.csv` (causal, per pose, as upstream) and, at shutdown, `vio_global_final.csv` (the
final smoothed graph). `run_bag.sh -g SIGMA` / `batch.py --baro-sigma S` run it and add the arms
`vins_baro` (final) and `vins_baro_online` (causal).

Results 2026-12-11 (N=6, median, sigma 0.35 m Gazebo / 1.0 m INSANE), altitude RMSE / APE,
odometry -> baro final: Gazebo loops 8.05 / 10.4 -> 0.061 / 7.6 m; Gazebo drift 1.35 / 17.8 ->
0.32 / 17.4 m; mars_12 4.37 / 14.9 -> 0.96 / 14.5 m; mars_3 0.92 / 1.78 -> 0.65 / 1.83 m;
mars_4 3.31 / 30.3 -> 0.89 / 30.2 m; mars_11 diverged (altitude 1418 -> 3.5 m). Height is fixed,
scale and horizontal error are not.
