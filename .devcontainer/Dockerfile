FROM ros:humble-ros-base-jammy
SHELL ["/bin/bash", "-c"]
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg git cmake python3-pip python3-venv ros-humble-rosbag2 \
    ros-humble-rosbag2-storage-mcap && rm -rf /var/lib/apt/lists/*
WORKDIR /workspaces/data_collection
