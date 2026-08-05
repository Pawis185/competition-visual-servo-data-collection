# Repository safety rules

- This repository is a recorder only. Preflight and tests must never command robot motion.
- Hardware topics and SDK streams remain unverified until an operator runs preflight on the robot.
- Never replay collected commands to a robot from this repository.
- Preserve unknown A2 message types in MCAP; never infer payload layout from a topic name.
- Depth is lossless data and must never be encoded as ordinary H.264/H.265 video.
- Do not commit datasets, videos, models, caches, SDK trees, or reference repositories.
- Do not modify robot firmware, DDS, Tailscale, networking, firewalls, or system Python.
