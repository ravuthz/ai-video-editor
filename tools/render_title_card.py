"""Render the silent three-second smoke test via HyperFrames snapshots + FFmpeg."""
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "projects/test_title_card"
OUTPUT = ROOT / "export/test"
FRAMES = OUTPUT / "title_card_frames"
FPS = 30
COUNT = 90


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "HYPERFRAMES_HISTORY_ROOT": str(PROJECT / ".hyperframes/history")}
    times = ",".join(f"{i / FPS:.9f}" for i in range(COUNT))
    command = [str(ROOT / "node_modules/.bin/hyperframes"), "snapshot", "--at", times,
               "--no-end", "--output", str(FRAMES), "--json"]
    result = subprocess.run(command, cwd=PROJECT, env=env, capture_output=True, text=True)
    (OUTPUT / "title_card_capture.json").write_text(result.stdout)
    (OUTPUT / "title_card_capture.log").write_text(result.stderr)
    if result.returncode:
        raise RuntimeError(result.stderr + result.stdout)
    images = sorted(FRAMES.glob("frame-*-at-*.png"), key=lambda p: int(re.search(r"frame-(\d+)-", p.name)[1]))
    if len(images) != COUNT:
        raise RuntimeError(f"Expected {COUNT} frames, got {len(images)}")
    sequence = FRAMES / "sequence"
    sequence.mkdir(exist_ok=True)
    for i, path in enumerate(images):
        target = sequence / f"frame-{i:04d}.png"
        if target.is_symlink():
            target.unlink()
        target.symlink_to(path)
    video = OUTPUT / "hyperframes_title_card_verified.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(FPS),
                    "-i", str(sequence / "frame-%04d.png"), "-frames:v", str(COUNT),
                    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video)], check=True)
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)]))
    stream = next(s for s in probe["streams"] if s["codec_type"] == "video")
    assert int(stream["nb_frames"]) == COUNT
    assert (stream["width"], stream["height"]) == (1080, 1920)
    assert abs(float(probe["format"]["duration"]) - 3) < 0.01
    (OUTPUT / "title_card_probe.json").write_text(json.dumps(probe, indent=2) + "\n")
    print(f"Verified: {video} — 90 frames, 1080x1920, 3.000 seconds")


if __name__ == "__main__":
    main()
