"""Synthesize music + SFX for the AI Video Editor short and mix them under the voiceover.

Run with the workspace venv:  .venv/bin/python tools/make_ai_editor_short_audio.py
Outputs go to projects/ai_video_editor_short/assets/audio/.
"""
import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "projects/ai_video_editor_short/assets/audio"
SR = 48000
DURATION = 62.5
RNG = np.random.default_rng(7)  # seeded: generation is repeatable

# Bar length chosen so a downbeat lands on "A video." (60.42 s, bar 28).
FINAL_HIT = 60.42
BAR = FINAL_HIT / 27
BEAT = BAR / 4


def tone(freq, length, harmonics=((1, 1.0),), decay=3.0, attack=0.005):
    t = np.arange(int(length * SR)) / SR
    wave_ = sum(a * np.sin(2 * np.pi * freq * h * t) for h, a in harmonics)
    env = np.minimum(t / attack, 1.0) * np.exp(-decay * t)
    return wave_ * env


def add(track, clip, at, gain=1.0):
    i = int(at * SR)
    if i >= len(track):
        return
    clip = clip[: len(track) - i]
    track[i : i + len(clip)] += clip * gain


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def lowpass(x, cutoff):
    # one-pole low-pass, good enough for soft hats and pads
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def music():
    n = int(DURATION * SR)
    left, right = np.zeros(n), np.zeros(n)
    # I - V - vi - IV in C, voiced around middle C
    chords = [(48, [60, 64, 67, 72]), (43, [59, 62, 67, 71]), (45, [60, 64, 69, 72]), (41, [60, 65, 69, 72])]
    ep = ((1, 1.0), (2, 0.35), (3, 0.12))
    pluck = ((1, 1.0), (2, 0.5), (4, 0.15))
    kick_t = np.arange(int(0.25 * SR)) / SR
    kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-30 * kick_t)) * kick_t) * np.exp(-14 * kick_t)
    hat = lowpass(RNG.standard_normal(int(0.05 * SR)), 9000)
    hat = (hat - lowpass(hat, 5000)) * np.exp(-90 * np.arange(len(hat)) / SR)
    snap = RNG.standard_normal(int(0.12 * SR)) * np.exp(-40 * np.arange(int(0.12 * SR)) / SR)
    snap = snap - lowpass(snap, 1500)

    for bar in range(27):
        t0 = bar * BAR
        bass, notes = chords[bar % 4]
        for b in (0, 2, 2.5):  # bouncy bass
            add(left, tone(midi(bass), BEAT * 1.2, ((1, 1), (2, 0.25)), decay=4), t0 + b * BEAT, 0.55)
        for b in (0, 1.5, 2, 3.5):  # e-piano stabs
            for k, note in enumerate(notes[:3]):
                c = tone(midi(note), BEAT * 1.6, ep, decay=3.5)
                add(left, c, t0 + b * BEAT + k * 0.004, 0.10)
                add(right, c, t0 + b * BEAT + k * 0.006, 0.10)
        if bar >= 1:  # pluck arpeggio, 8ths, panned alternately
            arp = [notes[0] + 12, notes[1] + 12, notes[2] + 12, notes[3] + 12, notes[2] + 12, notes[1] + 12, notes[3] + 12, notes[2] + 12]
            for i, note in enumerate(arp):
                c = tone(midi(note), 0.3, pluck, decay=12)
                add(left if i % 2 else right, c, t0 + i * BEAT / 2, 0.06)
        if bar >= 1:
            for b in range(4):
                add(left, kick, t0 + b * BEAT, 0.35 if b in (0, 2) else 0.18)
                add(right, kick, t0 + b * BEAT, 0.35 if b in (0, 2) else 0.18)
            for b in (1, 3):
                add(left, snap, t0 + b * BEAT, 0.10)
                add(right, snap, t0 + b * BEAT, 0.10)
            for i in range(8):
                add(right if i % 2 else left, hat, t0 + i * BEAT / 2 + BEAT / 4 * (i % 2 == 0), 0.12)

    # final button: full C chord that rings out under "A video."
    for k, note in enumerate([36, 48, 60, 64, 67, 72, 76]):
        c = tone(midi(note), DURATION - FINAL_HIT, ep, decay=1.4)
        add(left, c, FINAL_HIT + k * 0.01, 0.12)
        add(right, c, FINAL_HIT + k * 0.012, 0.12)
    add(left, kick, FINAL_HIT, 0.4)
    add(right, kick, FINAL_HIT, 0.4)

    out = np.stack([left, right], axis=1)
    fade = np.ones(n)
    fade[: int(0.2 * SR)] = np.linspace(0, 1, int(0.2 * SR))
    fade[-int(0.6 * SR) :] = np.linspace(1, 0, int(0.6 * SR))
    return out * fade[:, None]


def sfx_bank():
    t = lambda s: np.arange(int(s * SR)) / SR
    pop_t = t(0.09)
    pop = np.sin(2 * np.pi * (300 + 900 * np.exp(-50 * pop_t)) * pop_t) * np.exp(-45 * pop_t)
    tick_t = t(0.03)
    tick = np.sin(2 * np.pi * 2200 * tick_t) * np.exp(-180 * tick_t)
    wh_t = t(0.45)
    noise = RNG.standard_normal(len(wh_t))
    whoosh = lowpass(noise, 1800) * np.sin(np.pi * wh_t / wh_t[-1]) ** 2
    thud_t = t(0.22)
    thud = np.sin(2 * np.pi * (70 + 80 * np.exp(-25 * thud_t)) * thud_t) * np.exp(-16 * thud_t)
    thud += lowpass(RNG.standard_normal(len(thud_t)), 2500) * np.exp(-40 * thud_t) * 0.6
    ding = tone(1318.5, 0.9, ((1, 1), (2.76, 0.25), (5.4, 0.08)), decay=5) + tone(1975.5, 0.9, ((1, 0.5),), decay=6)
    beep = np.sin(2 * np.pi * 440 * t(0.32)) * np.minimum(1, np.minimum(t(0.32) / 0.01, (0.32 - t(0.32)) / 0.02))
    err_t = t(0.28)
    err = np.sign(np.sin(2 * np.pi * 180 * err_t)) * 0.25 * np.exp(-6 * err_t)
    err = lowpass(err, 1500)
    bank = {"pop": pop, "tick": tick, "whoosh": whoosh, "thud": thud, "ding": ding, "beep": beep, "err": err}
    return {k: v / np.max(np.abs(v)) for k, v in bank.items()}


# (time, effect, gain). Each one sits on a visible action in index.html.
CUES = [
    (0.05, "pop", 0.35), (2.70, "thud", 0.55), (5.15, "pop", 0.40),
    (7.70, "whoosh", 0.25),
    (9.90, "tick", 0.25), (10.68, "tick", 0.25), (11.32, "tick", 0.25), (12.28, "tick", 0.25),
    (13.32, "thud", 0.55), (16.70, "ding", 0.25),
    (17.75, "whoosh", 0.25), (21.40, "beep", 0.12),
    (27.10, "ding", 0.22), (28.42, "err", 0.35),
    (33.25, "whoosh", 0.25), (35.86, "thud", 0.55), (37.88, "pop", 0.35), (40.30, "ding", 0.22),
    (41.05, "whoosh", 0.25),
    (44.56, "tick", 0.25), (45.26, "tick", 0.25), (45.88, "tick", 0.25), (46.60, "tick", 0.25),
    (49.42, "thud", 0.30), (50.56, "thud", 0.30), (51.62, "thud", 0.30), (52.80, "ding", 0.22),
    (53.70, "whoosh", 0.25), (57.75, "ding", 0.22), (60.42, "pop", 0.40),
]


def sfx_track():
    bank = sfx_bank()
    n = int(DURATION * SR)
    track = np.zeros(n)
    for at, name, gain in CUES:
        add(track, bank[name], at, gain)
    return np.stack([track, track], axis=1)


def write_wav(path, data):
    data = np.clip(data, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((data * 32767).astype("<i2").tobytes())


def run(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", *args], capture_output=True, text=True, check=True)


def main():
    m = music()
    write_wav(AUDIO / "music.wav", m / np.max(np.abs(m)) * 0.8)
    s = sfx_track()
    write_wav(AUDIO / "sfx.wav", s / max(1.0, np.max(np.abs(s))))
    (AUDIO / "sfx_cues.json").write_text(json.dumps(CUES, indent=1) + "\n")

    # Music sits about 20 dB under the voice, then ducks ~4 dB more while the voice speaks.
    graph = (
        f"[0:a]aresample={SR},pan=stereo|c0=c0|c1=c0,apad,atrim=0:{DURATION},asplit=2[v][vk];"
        f"[1:a]volume=-21dB[m];"
        f"[m][vk]sidechaincompress=threshold=0.05:ratio=2.5:attack=30:release=350:makeup=1[md];"
        f"[2:a]volume=-9dB[s];"
        f"[v][md][s]amix=inputs=3:normalize=0:duration=first"
    )
    inputs = ["-i", str(AUDIO / "voiceover.mp3"), "-i", str(AUDIO / "music.wav"), "-i", str(AUDIO / "sfx.wav")]
    first = run([*inputs, "-filter_complex", graph + ",loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    stats = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", first.stderr).group(0))
    norm = (
        f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={stats['input_i']}:measured_TP={stats['input_tp']}"
        f":measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}"
        f":offset={stats['target_offset']}:linear=true,aresample={SR}"
    )
    run([*inputs, "-filter_complex", graph + "," + norm, "-c:a", "pcm_s16le", str(AUDIO / "mix.wav")])
    check = run(["-i", str(AUDIO / "mix.wav"), "-af", "loudnorm=I=-14:TP=-1.5:print_format=json", "-f", "null", "-"])
    final = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", check.stderr).group(0))
    print(f"mix.wav: {final['input_i']} LUFS-I, {final['input_tp']} dBTP, LRA {final['input_lra']}")


if __name__ == "__main__":
    main()
