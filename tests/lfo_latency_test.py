#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""Is the LFO picture's dot where the sound is? On the host simulator (never through the speakers): LFO 1 on a held
note at rates from 0.1 Hz to 20 Hz and at synced note lengths, the screen read every 37 ms. At each read, the phase the
dot's place stands for (its x on the picture's time scale) against the phase the LFO has now (synth_lfo_phase_at: the
render's last value moved on by the time since): lfo_dot_lag_us, how far behind it is. The dot is drawn half a frame
ahead (it stays up a frame: right on average over it), so it must be within half a frame (the screen draws at most 60
a second: 8.3 ms) and a pixel of the picture's time, and on average within 2 ms. And the dot is on the drawn curve,
always (lfo_dot_off 0).

The FM-1's own way to the ear and to the eye (the audio's two half blocks, the LCD's transfer and refresh) is added on
the device (ui.c lfo_ahead_us, synth.c synth_audio_latency_us); the host has neither, so here they are 0.

    python3 tests/lfo_latency_test.py
"""
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "app" / "build" / "host" / "nullwave_host"
fails = []
FRAME_US = 16700


def check(what, ok):
    print(("  ok " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def span_s(hz):
    w = 0.0625
    while w < 2.0 / hz and w < 16.0:
        w *= 4.0
    return min(w, 24.0)


CASES = []   # (label, the settings, its rate in Hz)
for hz in (0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0):
    v = 14.0 * math.log2(hz / 0.05)            # RATE (NORM): 0.05 x 2^(v / 14) Hz, in tenths
    CASES.append((f"{hz:g} Hz", [f"expect sethr:36=0 0", f"expect sethr:32={round(v * 10)} 0"], 0.05 * 2 ** (round(v * 10) / 140)))
for sy, name, q in ((3, "1/1", 4.0), (5, "1/4", 1.0), (8, "1/16", 0.25), (7, "1/8T", 1.0 / 3.0)):
    CASES.append((f"SYNC {name}", [f"expect sethr:36={sy * 10} 0"], 120.0 / 60.0 / q))


def main():
    if not HOST.exists():
        sys.exit("lfo_latency_test: build the host first (./build.sh --host)")
    lines = ["wait 1800", "tap LFO", "wait 30", "expect lfo_preset:0 0", "turn K3 20", "wait 30", "key 7 down 100",
             "wait 300"]
    for label, sets, hz in CASES:
        lines += [f"# {label}"] + sets + ["wait 200"]
        lines += ["wait 37", "expect lfo_dot_lag_us >-99999999", "expect lfo_dot_off >-999"] * 30
    lines += ["key 7 up"]
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "run.txt").write_text("\n".join(lines) + "\n")
        r = subprocess.run([str(HOST), str(Path(d) / "run.txt"), d], capture_output=True, text=True)
    lags = [int(x) for x in re.findall(r"ok lfo_dot_lag_us == (-?\d+)", r.stdout)]
    offs = [int(x) for x in re.findall(r"ok lfo_dot_off == (-?\d+)", r.stdout)]
    check("the host ran", r.returncode == 0 and len(lags) == 30 * len(CASES))
    for i, (label, _, hz) in enumerate(CASES):
        got = lags[30 * i:30 * i + 30]
        if not got:
            continue
        px = span_s(hz) / 216.0 * 1e6
        worst = max(abs(x) for x in got)
        mean = sum(got) / len(got)
        print(f"  {label}: the dot's lag {mean / 1000:+.1f} ms on average, {worst / 1000:.1f} ms at worst "
              f"(a frame {FRAME_US / 1000:.1f} ms, a pixel {px / 1000:.1f} ms)")
        check(f"{label}: within half a frame and a pixel of the phase heard ({worst / 1000:.1f} ms)",
              worst <= FRAME_US / 2 + px + 1000)
        check(f"{label}: no lag on average ({mean / 1000:+.1f} ms, within 2 ms and half a pixel)",
              abs(mean) <= 2000 + px / 2)
    check("the dot on the drawn curve at every read", offs and all(o == 0 for o in offs))
    print("lfo_latency_test: %d failed" % len(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
