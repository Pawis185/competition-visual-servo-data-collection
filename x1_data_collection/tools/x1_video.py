from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def select_h265_encoder() -> tuple[str | None, str]:
    if shutil.which("ffmpeg") is None:
        return None, "ffmpeg unavailable; retaining original RGB frames"
    output = subprocess.run(
        ["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True, check=False
    ).stdout
    if "hevc_nvenc" in output:
        return "hevc_nvenc", "hardware NVENC"
    if "libx265" in output:
        return "libx265", "software ultrafast"
    return None, "H.265 encoder unavailable; retaining original RGB frames"

def encode_episode_rgb(episode: str | Path, fps: float = 30.0) -> dict:
    root = Path(episode)
    encoder, status = select_h265_encoder()
    result = {"encoder": encoder, "status": status, "streams": {}}
    if encoder is None:
        return result
    videos = root / "videos"
    videos.mkdir(exist_ok=True)
    for stream in ("head_rgb", "left_arm_rgb", "right_arm_rgb"):
        pattern = root / f"frame_%04d_{stream}.jpg"
        if not any(root.glob(f"frame_*_{stream}.jpg")):
            result["streams"][stream] = "no frames"
            continue
        target = videos / f"{stream}.mkv"
        command = ["ffmpeg", "-y", "-framerate", str(fps), "-i", str(pattern),
                   "-c:v", encoder]
        if encoder == "libx265":
            command += ["-preset", "ultrafast"]
        command += [str(target)]
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
        result["streams"][stream] = "encoded" if completed.returncode == 0 else "fallback_frames"
    return result
