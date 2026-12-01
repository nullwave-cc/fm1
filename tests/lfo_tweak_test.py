#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""A PRESET is a starting point: after it, each value it set turned on its page changes both the LFO's picture and
the sound. On the host simulator (never through the speakers): channel 3 (SAMPLE: its notes the same each time, so a
change is the LFO's) with LFO 1 at WOBBLE, a held note recorded; then, from WOBBLE again each time, one value turned on the page that has it (LFO: RATE, DEPTH, DEST; LFO SHAPE:
WAVE, SYNC, RETRIG, PHASE; ADVANCED LFO MORE: POL, FADE, DELAY, SLEW). After each turn:

  the picture: the curve drawn on that page (lfo_curve, a hash of it) is not WOBBLE's;
  the sound: the held note against WOBBLE's (the level and eight bands, frame by frame, tests/audio_features.c) moves
  by more than WOBBLE against itself (the floor) and by more than 0.2 dB on average.

    python3 tests/lfo_tweak_test.py
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "app" / "build" / "host" / "nullwave_host"
FEAT = ROOT / "app" / "build" / "host" / "audio_features"
fails = []

LFO = ["tap HOME", "wait 30", "tap LFO", "wait 30", "expect page 32"]
CHANNEL = ["turn ALGO 2", "wait 300", "expect channel 2"]
SHAPE = LFO + ["tap LFO", "wait 30", "expect page 33"]
MORE = ["tap HOME", "wait 30", "press LFO", "wait 50", "turn SELECT 1", "wait 50", "release LFO", "wait 50",
        "expect page 66"]
TWEAKS = [   # (what, its page, its knob, the turn)
    ("RATE (LFO, K2): 1/8 to 1/16", LFO, "K2", 2),
    ("DEPTH (LFO, K3)", LFO, "K3", 15),
    ("DEST (LFO, K4): CUTOFF to SHAPE", LFO, "K4", 1),
    ("WAVE (SHAPE, K1): SINE to SQUARE", SHAPE, "K1", 3),
    ("SYNC (SHAPE, K2): 1/8 to 1/4", SHAPE, "K2", -3),
    ("RETRIG (SHAPE, K3): RETRIG to FREE", SHAPE, "K3", 1),
    ("PHASE (SHAPE, K4): 0 to 180 degrees", SHAPE, "K4", 32),
    ("POL (MORE, K1): BI to UNI", MORE, "K1", 1),
    ("FADE (MORE, K2): off to ~0.5 s", MORE, "K2", 32),
    ("DELAY (MORE, K3): off to ~0.3 s", MORE, "K3", 27),
    ("SLEW (MORE, K4): off to ~0.1 s", MORE, "K4", 30),
]


def check(what, ok):
    print(("  ok " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def features(path):
    r = subprocess.run([str(FEAT), str(path)], check=True, capture_output=True, text=True)
    return [[float(x) for x in ln.split()[2:11]] for ln in r.stdout.splitlines()]


def apart(a, b):
    """the mean difference over the frames, dB (the level and the eight bands)"""
    n = min(len(a), len(b))
    return sum(sum(abs(x - y) for x, y in zip(a[i], b[i])) / 9.0 for i in range(n)) / max(n, 1)


def main():
    if not HOST.exists():
        sys.exit("lfo_tweak_test: build the host first (./build.sh --host)")
    subprocess.run(["cc", "-O2", "-o", str(FEAT), str(ROOT / "tests" / "audio_features.c"), "-lm"], check=True)
    note = ["key 7 down 110", "wait 50", "wav {}.wav", "wait 1500", "wavstop", "key 7 up", "wait 1500"]
    base = ["expect lfo_preset:2 0", "wait 100"]   # (LFO 1 to WOBBLE, as its PRESET does)
    lines = ["wait 1800", "expect swguard:0 0", "expect spkbass:0 0"] + CHANNEL + LFO + base + ["wait 200", "expect lfo_curve >-1"]
    lines += [x.format("base") for x in note] + base + [x.format("base2") for x in note]
    for i, (what, page, knob, turn) in enumerate(TWEAKS):
        lines += base + page + [f"turn {knob} {turn}", "wait 300", "expect lfo_curve >-1", "expect graph 3"]
        lines += [x.format(f"t{i}") for x in note]
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "run.txt").write_text("\n".join(lines) + "\n")
        r = subprocess.run([str(HOST), str(Path(d) / "run.txt"), d], capture_output=True, text=True)
        check("the host ran its pages (each tweak's page, its picture shown)", r.returncode == 0)
        if r.returncode:
            print("\n".join(ln for ln in r.stdout.splitlines() if "FAIL" in ln))
        curves = [int(m) for m in re.findall(r"ok lfo_curve == (\d+)", r.stdout)]
        b, b2 = features(Path(d) / "base.wav"), features(Path(d) / "base2.wav")
        floor = apart(b, b2)
        print(f"  WOBBLE against itself: {floor:.2f} dB (the floor)")
        for i, (what, _, _, _) in enumerate(TWEAKS):
            a = apart(b, features(Path(d) / f"t{i}.wav"))
            pic = len(curves) > i + 1 and curves[i + 1] != curves[0]
            check(f"{what}: the picture changes" + ("" if pic else " (the same curve)"), pic)
            check(f"{what}: the sound changes ({a:.2f} dB from WOBBLE)", a > max(0.2, floor * 2.0 + 0.1))
    print("lfo_tweak_test: %d failed" % len(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
