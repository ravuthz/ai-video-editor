# AI Video Editor — Local Pipeline

Verified on macOS 26.2 on 2026-12-05. FFmpeg, Whisper, and HyperFrames run locally. **edge-tts uses Microsoft's online speech service**, so the requested pipeline is free to run but not fully offline. Whisper works offline once models are cached.

## Workspace

| Folder | Purpose |
| --- | --- |
| `raw_footage/` | Original recordings and audio |
| `style_reference/` | Source references and per-video analysis |
| `style_reference/_analysis/` | Generated frames, measurements, audio, and machine transcripts; ignored by Git |
| `projects/` | Editable HyperFrames compositions |
| `export/` | Finished files; pipeline tests in `export/test/` |
| `.venv/` | Python 3.11 environment containing openai-whisper |
| `tools/` | Repeatable local analysis and title-card rendering helpers |

The approved [master style sheet](style_reference/master_style_sheet.md) governs all future production videos. See `style_reference/reference_analysis.md` for evidence and limitations; music and effect settings remain provisional until the references are auditioned. The generic title card is a tool smoke test, not a production style template.

## Doctor — check the whole toolchain

```bash
tools/doctor.sh                  # ~2 s, offline: tools, versions, venv packages, Whisper models, fonts, layout
tools/doctor.sh --full           # ~8 s: + FFmpeg encode/loudnorm, edge-tts → Whisper round trip, hyperframes doctor + lint
tools/doctor.sh --full --offline # smoke tests without the edge-tts network call
```

Each line is ✓ pass, ! warning (with a → fix hint) or ✗ failure. A version that differs from the table below is a warning, not a failure. The exit status is 1 if anything fails, so it can gate scripts: `tools/doctor.sh && python3.11 tools/render_title_card.py`. When you upgrade a tool, update the `VERIFIED_*` values at the top of the script along with the table.

## Installed versions

| Tool | Verified version | Installation found |
| --- | --- | --- |
| FFmpeg / ffprobe | 9.0.2 | Homebrew, `/opt/homebrew/bin` |
| openai-whisper | 20250625 | pip in `.venv` |
| PyTorch | 2.15.0 | pip in `.venv` |
| edge-tts | 7.4.2 | pip; executable `/opt/homebrew/bin/edge-tts` |
| HyperFrames | 0.10.15 | Local npm dependency |
| Python | 3.11.15 | Homebrew; used by `.venv` |
| Node.js | 26.13.1 | Homebrew |
| npm | 11.20.0 | With Node.js |

All required tools were already installed; no installation or upgrade was needed. Whisper `base` and `small` were already cached in `~/.cache/whisper/`.

Version checks used:

```bash
sw_vers
command -v ffmpeg ffprobe python3 python3.11 node npm edge-tts
ffmpeg -version
node --version
npm --version
.venv/bin/python --version
.venv/bin/python -m pip show openai-whisper torch edge-tts
edge-tts --version
python3.11 -c 'import json; print(json.load(open("node_modules/hyperframes/package.json"))["version"])'
```

The pip check did not find edge-tts inside `.venv`; its existing global CLI was verified separately.

## Installation on a new Mac — reference only, not run here

Use [Homebrew's official installer](https://brew.sh/) if Homebrew is absent. Python and Node also provide installers at [python.org](https://www.python.org/downloads/macos/) and [nodejs.org](https://nodejs.org/en/download). This Mac already had both through Homebrew.

```bash
brew install ffmpeg python@3.11 node
python3.11 -m venv .venv
.venv/bin/python -m pip install -U openai-whisper edge-tts
npm ci
```

`npm ci` reproduces this workspace's lockfile; use `npm install hyperframes` in a new empty project. A fresh virtual environment uses `.venv/bin/edge-tts`; this workspace uses the existing `edge-tts` on PATH. Avoid `sudo pip` and changes to system Python.

Upstream: [Whisper setup](https://github.com/openai/whisper#setup), [edge-tts](https://github.com/rany2/edge-tts), [FFmpeg downloads](https://ffmpeg.org/download.html), [HyperFrames](https://hyperframes.heygen.com/).

## Test results

| Test | Result in this run | Output |
| --- | --- | --- |
| FFmpeg | PASS: fresh H.264/AAC, 1080×1920, 30 fps, 90 video frames, 3.000 s | `export/test/test_clip.mp4` |
| edge-tts | BLOCKED: DNS/network access to Microsoft's speech server unavailable | Fresh Andrew audio not produced; empty failed files removed |
| Whisper English | PASS: freshly transcribed the existing 7.392 s voiceover | `export/test/verification/voiceover.{txt,srt,vtt,tsv,json}` |
| HyperFrames check | PASS: fresh browser check, zero errors; existing type-size, layout, and editing-structure warnings reviewed | `export/test/hyperframes_check.json` |
| HyperFrames title card | PASS via snapshot-to-FFmpeg fallback: fresh 90-frame, 1080×1920, 30 fps, 3.000 s MP4; decoded frames inspected | `export/test/hyperframes_title_card_verified.mp4` |
| Khmer reference transcription | FAILED QUALITY REVIEW: all five jobs ran but produced unreliable text | `_analysis/refXX/whisper_small_full/audio.*`; not approved captions |

The earlier `voiceover.mp3` and `hyperframes_title_card.mp4` were preserved and probed. Existing files are not evidence of successful fresh synthesis or standard rendering in this run.

## Commands actually used

### FFmpeg

Generate a three-second portrait test pattern and 440 Hz tone:

```bash
mkdir -p export/test raw_footage
ffmpeg -hide_banner -loglevel error -y \
  -f lavfi -i 'testsrc2=size=1080x1920:rate=30' \
  -f lavfi -i 'sine=frequency=440:sample_rate=48000' \
  -t 3 -c:v libx264 -pix_fmt yuv420p -preset veryfast -crf 23 \
  -c:a aac -b:a 128k export/test/test_clip.mp4
```

### edge-tts — attempted, network blocked

Run this in a terminal with internet access to complete the fresh voice test:

```bash
edge-tts --voice en-US-AndrewNeural \
  --text 'This is a test of the local video editing pipeline.' \
  --write-media export/test/andrew_test.mp3 \
  --write-subtitles export/test/andrew_test.srt
```

### Whisper

The successful English test used the existing voiceover:

```bash
.venv/bin/whisper export/test/voiceover.mp3 \
  --model base --language en --device cpu --fp16 False --threads 4 \
  --output_dir export/test/verification --output_format all
```

It returned: “This is a test of the local video editing pipeline, cutting, voiceover, captions, and motion graphics all work.” Once fresh Andrew audio exists, repeat with `export/test/andrew_test.mp3` as the input.

### HyperFrames

The skill launcher was tried with `--cli-version latest --version`, both online and with `npm_config_offline=true`; registry access failed. The already-installed local npm executable was used without downloading packages.

From the composition folder:

```bash
cd projects/test_title_card
../../node_modules/.bin/hyperframes check --at 0.5,1.4,2.5 --json \
  > ../../export/test/hyperframes_check.json
../../node_modules/.bin/hyperframes snapshot --at 0.5,1.4,2.5
```

Standard preview and render were attempted with workspace-local state/history/locks:

```bash
XDG_STATE_HOME="$PWD/.hyperframes/state" \
HYPERFRAMES_HISTORY_ROOT="$PWD/.hyperframes/history" \
  ../../node_modules/.bin/hyperframes preview --background

HYPERFRAMES_HISTORY_ROOT="$PWD/.hyperframes/history" \
HYPERFRAMES_RENDER_LOCK_DIR="$PWD/.hyperframes/render-locks" \
  ../../node_modules/.bin/hyperframes render --quality delivery \
  --output ../../export/test/hyperframes_title_card_verified.mp4
```

This agent session denied localhost listening (`EPERM`), so neither standard command completed. They can be run in an unrestricted local terminal.

The successful fallback, from the workspace root:

```bash
python3.11 tools/render_title_card.py
```

The helper runs HyperFrames `snapshot --at <90 timestamps> --no-end`, at `frame_index / 30`, then encodes the ordered PNGs:

```bash
ffmpeg -hide_banner -loglevel error -y -framerate 30 \
  -i export/test/title_card_frames/sequence/frame-%04d.png \
  -frames:v 90 -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart \
  export/test/hyperframes_title_card_verified.mp4
```

This fallback is specifically for the silent three-second title card, not arbitrary durations or audio mixes. The helper asserts duration, resolution, and frame count using ffprobe. Evidence is in `title_card_capture.json`, `title_card_probe.json`, and `verified_contact_sheet.jpg` under `export/test/`.

### Reference analysis

```bash
python3.11 tools/analyze_references.py
```

The helper inventories source videos and images, hashes sources, and runs these FFmpeg operations for each video:

```bash
ffmpeg -i reference.mp4 -vf fps=2 -q:v 3 frames/f_%04d.jpg
ffmpeg -i reference.mp4 -vn -ac 1 -ar 16000 audio.wav
ffmpeg -i reference.mp4 -an \
  -vf "scale=270:-1,select='gt(scene,0.15)',showinfo" -fps_mode vfr -f null -
ffmpeg -i reference.mp4 -vn \
  -af 'loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json' -f null -
```

The last command measures the complete input mix and discards its processed output; references are unchanged. Scene detection misses dissolves and can mistake motion for cuts, so contact sheets and 0.1-second transition samples were inspected too.

Full-source transcription used the installed Whisper Python API, loading `small` once on CPU, setting six Torch threads, and calling:

```python
result = model.transcribe(
    str(source), language="km", task="transcribe", fp16=False,
    verbose=False, condition_on_previous_text=False,
)
whisper.utils.get_writer("all", str(output_directory))(result, "audio")
```

Equivalent single-file CLI:

```bash
.venv/bin/whisper reference.mp4 --model small --language km \
  --device cpu --fp16 False --threads 6 --condition_on_previous_text False \
  --output_dir transcript-review --output_format all
```

All five new Khmer transcripts failed review. Several contain unrelated scripts and timestamps beyond the source duration; the fifth ends early. A short SDPA-disabled, beam-size-5 retry also failed. A separate `base` comparison on an eight-second excerpt returned phonetic fragments and unrelated text. These are diagnostic outputs, not final captions. Accurate Khmer transcription still needs a better recognition result or human correction.

The final comparison command was:

```bash
.venv/bin/whisper style_reference/_analysis/ref02/listen.wav \
  --model base --language km --device cpu --fp16 False --threads 4 --temperature 0 \
  --output_dir style_reference/_analysis/ref02/base_comparison --output_format all
```

## Normal editing

A fast trim without re-encoding may align to keyframes:

```bash
ffmpeg -ss 00:00:12 -to 00:00:28 -i raw_footage/clip.mp4 -c copy export/cut.mp4
```

Re-encode for an exact cut:

```bash
ffmpeg -ss 12 -i raw_footage/clip.mp4 -t 16 \
  -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac export/cut_exact.mp4
```

Preserve originals, correct captions, follow the approved master sheet, inspect decoded final frames, and listen to the final audio before delivery.

## Production: AI Video Editor short (2026-12-05)

A 62.5 s, 1080×1920, 30 fps motion-graphics short about building this workspace, made without a camera recording.

| Step | Command | Output |
| --- | --- | --- |
| Voice | `edge-tts --voice en-US-AndrewNeural --rate=+15% --file script.txt --write-media voiceover.mp3 --write-subtitles voiceover.srt` | `projects/ai_video_editor_short/assets/audio/voiceover.{mp3,srt}` (61.2 s) |
| Word timings | Whisper `small`, `word_timestamps=True` | `assets/audio/words.json`, used to time the captions and every on-screen beat |
| Music, SFX, mix | `.venv/bin/python tools/make_ai_editor_short_audio.py` | `assets/audio/{music,sfx,mix}.wav` (ignored by Git; rerun the script before rendering); music about 19 dB under the voice with sidechain ducking; two-pass loudnorm to −14 LUFS-I |
| Render | from the project folder: `../../node_modules/.bin/hyperframes render --quality delivery --fps 30 --output ../../export/ai_video_editor_short/ai_video_editor_short.mp4` | `export/ai_video_editor_short/ai_video_editor_short.mp4` |

The standard HyperFrames render completed in this session (31 s), so the snapshot fallback was not needed. Verified: 1875 frames, 62.500 s, H.264 + AAC 48 kHz stereo, −14.0 LUFS-I, −1.4 dB peak at 4× oversampling; decoded frames inspected; a Whisper transcript of the final file matched all 174 script words, with a mean timing drift of 0.011 s. `hyperframes check` reports 0 errors. The remaining warnings are platform safe-zone notices for the approved lower caption panel (y = 1500–1720) and a few short text holds.
