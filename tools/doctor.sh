#!/usr/bin/env bash
# Workspace doctor: checks every tool and library the local video pipeline uses.
#
#   tools/doctor.sh            fast offline checks (presence, versions, caches, layout)
#   tools/doctor.sh --full     also run smoke tests: FFmpeg encode + loudnorm, Whisper,
#                              HyperFrames doctor + lint, and an edge-tts → Whisper round trip
#   tools/doctor.sh --full --offline   smoke tests without the edge-tts network call
#
# Exit status: 0 when every required check passes (warnings allowed), 1 otherwise.
# Written for macOS's bundled bash 3.2: no associative arrays or ${var,,}.

set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1

FULL=0
OFFLINE=0
for arg in "$@"; do
  case "$arg" in
    --full) FULL=1 ;;
    --offline) OFFLINE=1 ;;
    -h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $arg (try --help)"; exit 2 ;;
  esac
done

# Versions verified in README.md on 2026-12-05. A different version is a warning, not a failure.
VERIFIED_FFMPEG="9.0.2"
VERIFIED_PYTHON="3.11.15"
VERIFIED_WHISPER="20250625"
VERIFIED_TORCH="2.15.0"
VERIFIED_EDGE_TTS="7.4.2"
VERIFIED_NODE="26.13.1"
VERIFIED_NPM="11.20.0"
VERIFIED_HYPERFRAMES="0.10.15"

if [ -t 1 ]; then G=$'\033[32m'; Y=$'\033[33m'; R=$'\033[31m'; B=$'\033[1m'; D=$'\033[2m'; N=$'\033[0m'
else G=""; Y=""; R=""; B=""; D=""; N=""; fi
PASS=0; WARN=0; FAIL=0
pass() { PASS=$((PASS + 1)); printf "  ${G}✓${N} %-22s %s\n" "$1" "$2"; }
warn() { WARN=$((WARN + 1)); printf "  ${Y}!${N} %-22s %s\n" "$1" "$2"; [ -n "${3:-}" ] && printf "    ${D}→ %s${N}\n" "$3"; return 0; }
fail() { FAIL=$((FAIL + 1)); printf "  ${R}✗${N} %-22s %s\n" "$1" "$2"; [ -n "${3:-}" ] && printf "    ${D}→ %s${N}\n" "$3"; return 0; }
section() { printf "\n${B}%s${N}\n" "$1"; }
has() { command -v "$1" >/dev/null 2>&1; }
# version NAME FOUND VERIFIED [FIX]: pass when equal, warn when they differ.
version() {
  if [ "$2" = "$3" ]; then pass "$1" "$2"
  else warn "$1" "$2 (README verified $3)" "${4:-re-run tools/doctor.sh --full, then update README.md if it passes}"; fi
}

TMP="$(mktemp -d "${TMPDIR:-/tmp}/ave-doctor.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

VENV_PY="$ROOT/.venv/bin/python"
HF="$ROOT/node_modules/.bin/hyperframes"

printf "${B}AI Video Editor — doctor${N}  %s\n" "$(date '+%Y-%m-%d %H:%M')"
printf "${D}%s · mode: %s${N}\n" "$ROOT" "$([ $FULL = 1 ] && { [ $OFFLINE = 1 ] && echo 'full, offline' || echo full; } || echo quick)"

# ---------------------------------------------------------------- system
section "System"
if has sw_vers; then pass "macOS" "$(sw_vers -productVersion) ($(uname -m))"; else warn "macOS" "not macOS: $(uname -s)" "README commands assume macOS + Homebrew"; fi
if has brew; then pass "Homebrew" "$(brew --version 2>/dev/null | head -1 | awk '{print $2}')"; else warn "Homebrew" "not found" "https://brew.sh — only needed to install or upgrade tools"; fi
FREE_GB=$(df -g "$ROOT" | awk 'NR==2 {print $4}')
if [ "${FREE_GB:-0}" -ge 5 ]; then pass "Disk free" "${FREE_GB} GB"; else warn "Disk free" "${FREE_GB} GB" "renders and frame caches need several GB; try: $HF clean"; fi

# ---------------------------------------------------------------- ffmpeg
section "FFmpeg"
if has ffmpeg; then
  version "ffmpeg" "$(ffmpeg -version | head -1 | awk '{print $3}')" "$VERIFIED_FFMPEG" "brew upgrade ffmpeg changes loudness numbers slightly; re-measure mixes"
  ENC="$(ffmpeg -hide_banner -encoders 2>/dev/null)"
  FIL="$(ffmpeg -hide_banner -filters 2>/dev/null)"
  for e in libx264 aac; do
    if printf "%s" "$ENC" | grep -q " $e "; then pass "encoder $e" "available"; else fail "encoder $e" "missing" "brew reinstall ffmpeg"; fi
  done
  MISSING=""
  for f in loudnorm ebur128 sidechaincompress amix xstack scale fps showinfo; do
    printf "%s" "$FIL" | grep -q " $f " || MISSING="$MISSING $f"
  done
  if [ -z "$MISSING" ]; then pass "filters" "loudnorm ebur128 sidechaincompress amix xstack …"; else fail "filters" "missing:$MISSING" "brew reinstall ffmpeg"; fi
else
  fail "ffmpeg" "not on PATH" "brew install ffmpeg"
fi
if has ffprobe; then pass "ffprobe" "$(ffprobe -version | head -1 | awk '{print $3}')"; else fail "ffprobe" "not on PATH" "brew install ffmpeg"; fi

# ---------------------------------------------------------------- python
section "Python + Whisper"
if has python3.11; then pass "python3.11" "$(python3.11 --version 2>&1 | awk '{print $2}') ($(command -v python3.11))"
else fail "python3.11" "not on PATH" "brew install python@3.11 (render/analysis helpers run with python3.11)"; fi
if [ -x "$VENV_PY" ]; then
  version ".venv python" "$("$VENV_PY" --version 2>&1 | awk '{print $2}')" "$VERIFIED_PYTHON"
  # One interpreter start for every package: name=version, or name=MISSING.
  PKGS="$("$VENV_PY" -I - <<'PY' 2>/dev/null
import importlib.metadata as m
for p in ("openai-whisper", "torch", "numpy", "tiktoken", "numba"):
    try: print(f"{p}={m.version(p)}")
    except m.PackageNotFoundError: print(f"{p}=MISSING")
PY
)"
  pkg() { printf "%s\n" "$PKGS" | awk -F= -v k="$1" '$1==k {print $2}'; }
  for spec in "openai-whisper:$VERIFIED_WHISPER" "torch:$VERIFIED_TORCH" "numpy:" "tiktoken:" "numba:"; do
    name="${spec%%:*}"; want="${spec#*:}"; got="$(pkg "$name")"
    if [ -z "$got" ] || [ "$got" = "MISSING" ]; then fail "$name" "not installed in .venv" ".venv/bin/python -m pip install -U openai-whisper"
    elif [ -n "$want" ]; then version "$name" "$got" "$want"
    else pass "$name" "$got"; fi
  done
  if [ -x "$ROOT/.venv/bin/whisper" ]; then pass "whisper CLI" ".venv/bin/whisper"; else fail "whisper CLI" "missing" ".venv/bin/python -m pip install -U openai-whisper"; fi
else
  fail ".venv" "missing $VENV_PY" "python3.11 -m venv .venv && .venv/bin/python -m pip install -U openai-whisper"
fi
for model in base small; do
  f="$HOME/.cache/whisper/$model.pt"
  if [ -s "$f" ]; then pass "model $model" "cached ($(du -h "$f" | awk '{print $1}'))"
  else warn "model $model" "not cached" "downloads on first use (needs internet): .venv/bin/whisper --model $model ..."; fi
done

# ---------------------------------------------------------------- edge-tts
section "edge-tts"
if has edge-tts; then
  ETV="$(edge-tts --version 2>&1 | awk '{print $NF}')"
  version "edge-tts" "$ETV" "$VERIFIED_EDGE_TTS" "pip install -U edge-tts"
  pass "edge-tts path" "$(command -v edge-tts)"
elif [ -x "$ROOT/.venv/bin/edge-tts" ]; then
  warn "edge-tts" "only in .venv" "README commands call edge-tts on PATH; use .venv/bin/edge-tts"
else
  fail "edge-tts" "not found" ".venv/bin/python -m pip install -U edge-tts"
fi

# ---------------------------------------------------------------- node + hyperframes
section "Node + HyperFrames"
if has node; then version "node" "$(node --version | tr -d v)" "$VERIFIED_NODE"; else fail "node" "not on PATH" "brew install node"; fi
if has npm; then version "npm" "$(npm --version)" "$VERIFIED_NPM"; else fail "npm" "not on PATH" "brew install node"; fi
if [ -x "$HF" ]; then
  version "hyperframes" "$("$HF" --version 2>/dev/null | tail -1)" "$VERIFIED_HYPERFRAMES" "projects pin hyperframes@$VERIFIED_HYPERFRAMES in their package.json"
  GSAP="$(ls "$ROOT"/node_modules/hyperframes/dist/vendor/npm/ 2>/dev/null | grep '^gsap@' | tr '\n' ' ')"
  if [ -n "$GSAP" ]; then pass "bundled gsap" "$GSAP"; else warn "bundled gsap" "not found in hyperframes dist" "projects vendor their own copy in assets/vendor/"; fi
  CHROME="$(ls -d "$HOME"/.cache/hyperframes/chrome/chrome-headless-shell/*/ 2>/dev/null | tail -1)"
  if [ -n "$CHROME" ]; then pass "render Chrome" "$(basename "$CHROME")"; else warn "render Chrome" "not cached" "$HF browser ensure (downloads on first render)"; fi
else
  fail "hyperframes" "node_modules/.bin/hyperframes missing" "npm ci"
fi

# ---------------------------------------------------------------- fonts + workspace
section "Fonts + workspace"
FONT="$(ls "$HOME"/Library/Fonts/KantumruyPro* /Library/Fonts/KantumruyPro* 2>/dev/null | head -1)"
if [ -n "$FONT" ]; then pass "Kantumruy Pro" "$(basename "$FONT")"; else warn "Kantumruy Pro" "not installed system-wide" "projects bundle it in assets/fonts/; install from fonts.google.com for other tools"; fi
for d in raw_footage style_reference projects export tools; do
  if [ -d "$d" ]; then pass "$d/" "present"; else warn "$d/" "missing" "mkdir -p $d"; fi
done
for f in style_reference/master_style_sheet.md style_reference/reference_analysis.md; do
  if [ -s "$f" ]; then pass "$(basename "$f")" "present"; else fail "$(basename "$f")" "missing" "AGENTS.md requires it before any production edit"; fi
done
for p in projects/*/index.html; do
  [ -e "$p" ] || continue
  dir="$(dirname "$p")"; name="$(basename "$dir")"; note=""
  grep -q 'cdn.jsdelivr' "$p" && note="loads GSAP from a CDN (needs internet)"
  if [ -n "$note" ]; then warn "project $name" "$note" "copy gsap.min.js into $dir/assets/vendor/"; else pass "project $name" "offline-ready"; fi
  if grep -q 'assets/audio/mix.wav' "$p" && [ ! -s "$dir/assets/audio/mix.wav" ]; then
    warn "  $name mix.wav" "missing (ignored by Git)" ".venv/bin/python tools/make_ai_editor_short_audio.py"
  fi
done

# ---------------------------------------------------------------- smoke tests
if [ $FULL = 1 ]; then
  section "Smoke tests"
  if has ffmpeg && ffmpeg -hide_banner -loglevel error -y -f lavfi -i 'testsrc2=size=1080x1920:rate=30' \
       -f lavfi -i 'sine=frequency=440:sample_rate=48000' -t 1 -c:v libx264 -pix_fmt yuv420p -preset veryfast \
       -c:a aac "$TMP/t.mp4" 2>"$TMP/ffmpeg.log"; then
    FR="$(ffprobe -v error -select_streams v -show_entries stream=nb_frames -of csv=p=0 "$TMP/t.mp4")"
    if [ "$FR" = "30" ]; then pass "ffmpeg encode" "1080×1920, 30 frames, H.264/AAC"; else fail "ffmpeg encode" "expected 30 frames, got $FR"; fi
    LUFS="$(ffmpeg -hide_banner -nostats -i "$TMP/t.mp4" -af loudnorm=print_format=json -f null - 2>&1 | grep '"input_i"' | tr -dc '0-9.-')"
    if [ -n "$LUFS" ]; then pass "loudnorm" "measured ${LUFS} LUFS"; else fail "loudnorm" "no measurement"; fi
  else
    fail "ffmpeg encode" "failed" "see: $(head -3 "$TMP/ffmpeg.log" 2>/dev/null)"
  fi

  SPEECH=""
  if [ $OFFLINE = 0 ] && has edge-tts; then
    if edge-tts --voice en-US-AndrewNeural --text "This is a test of the local video editing pipeline." \
         --write-media "$TMP/tts.mp3" >"$TMP/tts.log" 2>&1 && [ -s "$TMP/tts.mp3" ]; then
      DUR="$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$TMP/tts.mp3")"
      pass "edge-tts synth" "Andrew, $(printf "%.1f" "$DUR") s"; SPEECH="$TMP/tts.mp3"
    else
      warn "edge-tts synth" "failed (needs internet)" "$(tail -1 "$TMP/tts.log")"
    fi
  elif [ $OFFLINE = 1 ]; then
    printf "  ${D}- %-22s skipped (--offline)${N}\n" "edge-tts synth"
  fi

  if [ -x "$VENV_PY" ] && [ -s "$HOME/.cache/whisper/base.pt" ]; then
    OUT="$("$VENV_PY" -I - "$SPEECH" <<'PY' 2>&1
import sys, whisper
model = whisper.load_model("base", device="cpu")
if len(sys.argv) > 1 and sys.argv[1]:
    print("TEXT:" + model.transcribe(sys.argv[1], language="en", fp16=False)["text"].strip())
else:
    print("LOADED")
PY
)"
    case "$OUT" in
      *TEXT:*pipeline*) pass "whisper base" "round trip ok: \"${OUT##*TEXT:}\"" ;;
      *TEXT:*) warn "whisper base" "unexpected text: \"${OUT##*TEXT:}\"" ;;
      *LOADED*) pass "whisper base" "model loads (no speech to transcribe)" ;;
      *) fail "whisper base" "error: $(printf "%s" "$OUT" | tail -1)" ;;
    esac
  else
    warn "whisper base" "skipped (no .venv or no cached base model)"
  fi

  if [ -x "$HF" ]; then
    if "$HF" doctor --json >"$TMP/hfdoc.json" 2>/dev/null || [ -s "$TMP/hfdoc.json" ]; then
      SUMMARY="$(python3 - "$TMP/hfdoc.json" <<'PY' 2>/dev/null
import json, sys
d = json.load(open(sys.argv[1]))
checks = d.get("checks", d if isinstance(d, list) else [])
bad = [c.get("name", "?") for c in checks if isinstance(c, dict) and c.get("ok") is False and not c.get("optional")]
print("FAIL:" + ", ".join(bad) if bad else "OK")
PY
)"
      case "$SUMMARY" in
        OK) pass "hyperframes doctor" "required checks pass" ;;
        FAIL:*) fail "hyperframes doctor" "${SUMMARY#FAIL:}" "$HF doctor" ;;
        *) warn "hyperframes doctor" "could not parse JSON" "run: $HF doctor" ;;
      esac
    else
      fail "hyperframes doctor" "did not run" "$HF doctor"
    fi
    for p in projects/*/index.html; do
      [ -e "$p" ] || continue
      dir="$(dirname "$p")"; name="$(basename "$dir")"
      if (cd "$dir" && HYPERFRAMES_HISTORY_ROOT="$PWD/.hyperframes/history" "$HF" lint >"$TMP/lint-$name.log" 2>&1); then
        pass "lint $name" "no errors"
      else
        fail "lint $name" "errors" "cd $dir && $HF lint"
      fi
    done
  fi
fi

# ---------------------------------------------------------------- summary
printf "\n${B}Summary${N}  ${G}%d passed${N} · ${Y}%d warnings${N} · ${R}%d failed${N}\n" "$PASS" "$WARN" "$FAIL"
[ $FULL = 0 ] && printf "${D}Run tools/doctor.sh --full for smoke tests (FFmpeg, Whisper, edge-tts, HyperFrames lint).${N}\n"
[ $FAIL -eq 0 ]
