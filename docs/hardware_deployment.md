# WSK-to-hardware deployment runbook

This repository already lives at /home/ubuntu/interm/wsk/data_collection. On another approved
machine:

    git clone <private-repository-url> data_collection
    cd data_collection
    git checkout feature/competition-data-collection-v1

Use the devcontainer for Ubuntu 22.04 and ROS 2 Humble, or create a local venv. Install the
external X1 sdk_robot version recorded in source_audit.md. For A2, install rosbag2, the MCAP
storage plugin, vendor ROS message packages, and the official a2_aimdk protocol wheel. Do not
modify DDS or robot system configuration.

Run X1 and A2 preflight commands from README.md before recording. Scene 2 uses task
cabinet_scene_2; scene 3 uses cabinet_scene_3. Stop with Ctrl+C, then run the robot-specific
validator. Copy only closed episodes whose validation_report.json is PASS.

If preflight fails, preserve its JSON output. Check topic types/QoS, SDK version, disk space,
clock monotonicity, ffmpeg encoders, MCAP readability, TF/static TF receipt, and missing
streams. Do not substitute a different host, topic, or message schema silently.
