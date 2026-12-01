#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""SETTINGS > AUDIO 2 SPEAKER BASS, on the host (never through the speakers): the speaker cannot play a low note's
fundamental, so the lows' harmonics are added while it plays. A sine bass (ANALOG SUB BASS) at C2, C3, G3 and C5,
with SPEAKER BASS off and on, the jack out and in. Measured: each note's loudest 100 ms in the speaker's band (two
high-pass poles at 300 Hz) and in full.

  jack out, on against off: C2 at least LIFT_MIN dB louder in the speaker's band, C3 LIFT_C3; G3 within MID_TOL, C5
  within HIGH_TOL dB (the harmonics only for the lows); every note's full level at most FULL_TOL dB up (the headroom kept; with
  BASS LIFT on the speaker's own lows, which it cannot play, are taken out: SPEAKER LOWCUT, so the cone does not rattle)
  jack in: on and off the same (headphones play the lows as they are; HEADPHONE SAFE off, its limiter not measured)

    python3 tests/bass_lift_test.py
"""
import array
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "base" / "tools"))
import fm1_install as I  # noqa: E402

HOST = ROOT / "app" / "build" / "host" / "nullwave_host"
NOTES = (36, 48, 55, 72)
LIFT_MIN, LIFT_C3, MID_TOL, HIGH_TOL, FULL_TOL = 6.0, 0.5, 2.0, 1.0, 2.0   # (C3: the speaker's edge, the lift faded out:
                                         # the speaker's cone kept from rattling)
HP_C2, HP_TOL = 5.0, 1.5        # (headphones: the shelf, up to +6 dB at the bottom)
fails = []


def check(what, ok):
    print(("  ok " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def frame(cmd, body):
    return "sysex " + " ".join("%02X" % x for x in I.frame(cmd, bytes(body)))


def hp(x, fc, fs):
    a, y, px, o = math.exp(-2 * math.pi * fc / fs), 0.0, 0.0, []
    for v in x:
        y = a * (y + v - px)
        px = v
        o.append(y)
    return o


def loudest(x):
    n = 4410
    b = max((sum(v * v for v in x[i:i + n]) / n for i in range(0, len(x) - n, 1102)), default=1e-9)
    return 10 * math.log10(b / 32768 ** 2 + 1e-12)


def main():
    if not HOST.exists():
        sys.exit("bass_lift_test: build the host first (./build.sh --host)")
    runs = [(jack, on) for jack in ("out", "in") for on in (0, 1)]
    lines = ["wait 1800", "expect swguard:0 0", "expect hpsafe:2 0", frame(0x73, [1, 2, 0, 0, 0, 7]), "wait 400"]
    for k, (jack, on) in enumerate(runs):
        lines += [f"jack {jack}", "wait 200", f"expect spkbass:{on} 0", "wait 200", f"wav r{k}.wav", "wait 100"]
        for n in NOTES:
            lines += [f"midi 90 {n:02X} 64", "wait 600", f"midi 80 {n:02X} 00", "wait 400"]
        lines += ["wavstop", "wait 1500"]
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "r.txt").write_text("\n".join(lines) + "\n")
        r = subprocess.run([str(HOST), str(Path(d) / "r.txt"), d], capture_output=True, text=True)
        if "EXPECTATIONS FAILED" in r.stdout:
            sys.exit("bass_lift_test: the host run failed\n" + r.stdout[-2000:])
        lv = []
        for k in range(len(runs)):
            w = wave.open(str(Path(d) / f"r{k}.wav"))
            fs = w.getframerate()
            a = array.array("h", w.readframes(w.getnframes()))
            mono = [(a[i] + a[i + 1]) / 2 for i in range(0, len(a), 2)]
            row = []
            for j in range(len(NOTES)):
                seg = mono[int((0.1 + j) * fs):int((0.8 + j) * fs)]
                row.append((loudest(seg), loudest(hp(hp(seg, 300, fs), 300, fs))))
            lv.append(row)
    off, on, hoff, hon = lv
    for j, n in enumerate(NOTES):
        lift = on[j][1] - off[j][1]
        if n < 50:
            lo = LIFT_MIN if n < 40 else LIFT_C3
            check(f"note {n}: speaker band {off[j][1]:.1f} -> {on[j][1]:.1f} dB (+{lift:.1f}, at least +{lo})", lift >= lo)
        elif n < 60:
            check(f"note {n}: speaker band {off[j][1]:.1f} -> {on[j][1]:.1f} dB (within {MID_TOL}: a note near 200 Hz kept "
                  "as it is)", abs(lift) <= MID_TOL)
        else:
            check(f"note {n}: speaker band {off[j][1]:.1f} -> {on[j][1]:.1f} dB (within {HIGH_TOL})", abs(lift) <= HIGH_TOL)
        check(f"note {n}: full level {off[j][0]:.1f} -> {on[j][0]:.1f} dB (at most {FULL_TOL} up: the headroom kept; "
              "the speaker's own lows, which it cannot play, taken out)", on[j][0] - off[j][0] <= FULL_TOL)
        hl = hon[j][0] - hoff[j][0]
        if n == 36:
            check(f"note {n}, headphones: full level {hoff[j][0]:.1f} -> {hon[j][0]:.1f} dB (+{hl:.1f}, {HP_C2} within "
                  f"{HP_TOL})", abs(hl - HP_C2) <= HP_TOL)
        elif n < 50:
            check(f"note {n}, headphones: full level +{hl:.1f} dB (less than C2's)", 0.5 <= hl <= HP_C2)
        elif n < 60:
            check(f"note {n}, headphones: full level +{hl:.1f} dB (less than C3's)", 0.0 <= hl <= 2.5)
        else:
            check(f"note {n}, headphones: full level +{hl:.1f} dB (within {HIGH_TOL})", abs(hl) <= HIGH_TOL)
    print(f"bass_lift_test: {len(fails)} failed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
