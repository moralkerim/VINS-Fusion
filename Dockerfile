# Build environment for VINS-Fusion (upstream HKUST-Aerial-Robotics, last commit 2021-07).
# Upstream targets ROS Kinetic/Melodic + Ceres; Melodic (Ubuntu 18.04) is the newest distro it
# builds on without patches (Noetic/OpenCV 4 needs CV_* constant fixes).
FROM ros:melodic-perception
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential cmake git wget ca-certificates \
        libatlas-base-dev libeigen3-dev libgoogle-glog-dev libgflags-dev libsuitesparse-dev \
        ros-melodic-cv-bridge ros-melodic-image-transport ros-melodic-message-filters ros-melodic-tf \
        python-catkin-tools gdb \
    && rm -rf /var/lib/apt/lists/*

# Ceres 1.14.0: last 1.x release, matches 18.04's Eigen 3.3.4. CMake 3.10 here: no -S/-B/--install.
ARG CERES_REF=1.14.0
RUN git clone --branch ${CERES_REF} --depth 1 https://github.com/ceres-solver/ceres-solver.git /opt/ceres \
    && mkdir /opt/ceres/build && cd /opt/ceres/build \
    && cmake .. -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF -DBUILD_EXAMPLES=OFF -DBUILD_BENCHMARKS=OFF \
    && make -j"$(nproc)" install \
    && ldconfig \
    && rm -rf /opt/ceres

# `pytools` (Python 3.12): rosbags converts ROS2 bags to ROS1, evo scores trajectories.
# Wheels only: newest sdists (e.g. apsw) do not compile with 18.04's glibc 2.27 + gcc 7.
ENV UV_PYTHON_INSTALL_DIR=/opt/uv-python
RUN wget -qO- https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh \
    && uv venv -p 3.12 /opt/pytools \
    && uv pip install -p /opt/pytools/bin/python --no-cache --only-binary :all: rosbags numpy scipy pyyaml evo \
    && printf '#!/bin/sh\nexec /opt/pytools/bin/python "$@"\n' > /usr/local/bin/pytools && chmod +x /usr/local/bin/pytools \
    && for t in evo_ape evo_rpe evo_traj rosbags-convert; do ln -s /opt/pytools/bin/$t /usr/local/bin/$t; done

RUN printf '%s\n' \
      'source /opt/ros/melodic/setup.bash' \
      '[ -f /workspace/catkin_ws/devel/setup.bash ] && source /workspace/catkin_ws/devel/setup.bash' \
      >> /etc/bash.bashrc

WORKDIR /workspace/catkin_ws/src/VINS-Fusion
CMD ["bash"]
