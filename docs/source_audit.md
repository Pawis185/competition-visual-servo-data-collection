# Source and interface audit

Audit date: 2026-08-05.

## Revisions

- Creater618/data-collection: https://github.com/Creater618/data-collection
  - HEAD: 4f065eceaa0ec22714eff0ccaee7295f29083010
  - Imported only the effective data_collection Python sources.
- X-Square-Robot/sdk_robot: https://github.com/X-Square-Robot/sdk_robot
  - repository HEAD: b6b0c54c97239eef0eaed237974d225a4885f258
  - VERSION file: 1.0.5, source commit d1c4736df37adfaa7d3412a81c95ab95c72c84bf.
  - External dependency only; the SDK tree is not committed.
- A2 Ultra v2.1 guide:
  https://open.agibot.com/docs/aimdk/a2/v2_1/dev_guide
- AimRT devcontainer:
  https://docs.aimrt.org/tutorials/quick_start/devcontainer.html

## Runtime requirements

AimRT documents Ubuntu 22.04, ROS 2 Humble, and Python 3.10 in its devcontainer.
This repository supports Python 3.10+. The WSK offline test host uses Python 3.12.
A2 hardware execution requires ROS 2 Humble, rosbag2, the MCAP storage plugin, vendor message
packages, and any official a2_aimdk protobuf definitions used for decoding.

## Confirmed from source/documentation

The X1 reference exposes CollectionConfig switches and DataCollector SDK subscriptions for
joint states/actions, RGB/depth, end poses, master arms, wrench, gripper positions, odometry,
and IMU. A2 documentation identifies RosMsgWrapper for protobuf-backed motion interfaces and
requires the official protocol package to decode McWaistValue. ROS 2 unknown types can be
captured raw by rosbag2 without application-level payload guessing.

## Hardware-unverified

All X1 SDK stream availability, array dimensions, firmware compatibility, rates, effort and
velocity population, wrench calibration and frames are unverified. All A2 topic existence,
types, QoS, rates, H.265 payload format/header fields, TF frames, depth scale, waist protobuf
version, and MCAP plugin availability are unverified. Topic types must be learned with
ros2 topic list -t and ros2 topic info -v; names are never used to guess payload structures.

## Compatibility risk

The X1 reference bundles older third-party copies that were deliberately excluded. sdk_robot
release/source revisions differ, so robot firmware compatibility must be checked in preflight.
A2 vendor protocol wheels and ros2_plugin_proto builds are architecture/version specific.
