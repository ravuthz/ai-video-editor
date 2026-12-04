"""Extract reference evidence locally; run with Python 3.11 or newer."""
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "style_reference"
OUT = SOURCE / "_analysis"
VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}
IMAGE = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".tif", ".tiff"}


def run(args):
    result = subprocess.run(args, capture_output=True, text=True, check=True)
    return result.stdout + result.stderr


def main():
    OUT.mkdir(exist_ok=True)
    files = sorted(p for p in SOURCE.rglob("*") if p.is_file() and OUT not in p.parents)
    inventory = {"videos": [], "images": [str(p.relative_to(ROOT)) for p in files if p.suffix.lower() in IMAGE]}
    for n, src in enumerate((p for p in files if p.suffix.lower() in VIDEO), 1):
        ref = f"ref{n:02d}"
        folder = OUT / ref
        frames = folder / "frames"
        frames.mkdir(parents=True, exist_ok=True)
        info = json.loads(run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(src)]))
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        print(f"{ref}: extracting {src.name}", flush=True)
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-vf", "fps=2", "-q:v", "3", str(frames / "f_%04d.jpg")])
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", str(folder / "audio.wav")])
        cuts = run(["ffmpeg", "-hide_banner", "-i", str(src), "-an", "-vf", "scale=270:-1,select='gt(scene,0.15)',showinfo", "-fps_mode", "vfr", "-f", "null", "-"])
        (folder / "scene_detection.log").write_text(cuts)
        loudness = run(["ffmpeg", "-hide_banner", "-i", str(src), "-vn", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
        (folder / "loudness.log").write_text(loudness)
        metrics, _ = json.JSONDecoder().raw_decode(loudness[loudness.rfind("{"):])
        record = {
            "id": ref, "source": str(src.relative_to(ROOT)),
            "sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
            "duration": float(info["format"]["duration"]),
            "width": video["width"], "height": video["height"], "fps": video["r_frame_rate"],
            "frame_interval_seconds": 0.5, "frames": len(list(frames.glob("f_*.jpg"))),
            "cut_candidates": [float(t) for t in re.findall(r"pts_time:([\d.]+)", cuts)],
            "mix_loudness": {key: metrics[key] for key in ("input_i", "input_tp", "input_lra", "input_thresh")},
        }
        inventory["videos"].append(record)
        (folder / "measurements.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(record, ensure_ascii=False), flush=True)
    (OUT / "inventory.json").write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
