#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""Are a knob's moves heard as steps? On the host simulator (never through the speakers): a held saw, its sound swept
by a knob, a detent every 40 ms. A value's step was a jump of the filter's cutoff (or the pan) from one 32-sample block
to the next; the glides (synth.c glide_to) take each one over a few milliseconds. The render's own largest move a block
(dmax:cut, ecut, pan, Q8) is read with the glides off (nosmooth:1, the steps as they were) and on: glided, a detent's
move is a quarter or less a block:

  CUT, the channel filter's (FX > FILTER: LP), from the top down 40 detents;
  CUT, ANALOG's own (EDIT 2), down 40 detents;
  PAN, from the left to the right.

And what is heard: the sweep moves the sound (its highs' level, frames of 23 ms, falls by more than 10 dB); FINE (OCT-
held, a tenth a detent) moves it too, by about a tenth as much; the LFO's RATE swept on a vibrato keeps the LFO's
output smooth (its largest move a block no bigger than the fastest rate's own).

    python3 tests/zipper_test.py
"""
import math
import re
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "app" / "build" / "host" / "nullwave_host"
fails = []


def check(what, ok):
    print(("  ok " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def frames_db(path, start_ms, n=64):
    """the highs' level (dB), frame by frame, from start_ms"""
    with wave.open(str(path)) as w:
        fs, raw = w.getframerate(), w.readframes(w.getnframes())
    d = struct.unpack("<%dh" % (len(raw) // 2), raw)
    x = [(d[i] + d[i + 1]) * 0.5 for i in range(0, len(d), 2)]
    x = x[int(start_ms * fs / 1000):]
    hp = [x[i] - x[i - 1] for i in range(1, len(x))]
    out = []
    for k in range(0, len(hp) - n, n):
        e = sum(v * v for v in hp[k:k + n]) / n
        out.append(10.0 * math.log10(e + 1e-3))
    return out


def run(lines, d, name):
    """a script's run; the dmax and hr values its expects read, in order (the sound dry: its DLY and REV sends 0, so the
    highs measured are the filter's, not a reverb's tail)"""
    (Path(d) / f"{name}.txt").write_text("\n".join(["wait 1800", "expect spkbass:0 0", "expect sethr:18=0 0", "expect sethr:19=0 0"] + lines) + "\n")
    r = subprocess.run([str(HOST), str(Path(d) / f"{name}.txt"), d], capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-2000:])
        check(f"{name}: the host ran", False)
    return [int(m) for m in re.findall(r"ok (?:dmax|hr):\S+ == (-?\d+)", r.stdout)]


def sweep(knob, n, step, pre, what, fine=False, wav=None):
    lines = list(pre) + ["key 7 down 110", "wait 400", f"expect dmax:{what} >-1"]
    if wav:
        lines += [f"wav {wav}", "wait 100"]
    if fine:                             # (OCT- held through the sweep, as a hand does)
        lines += ["press OCT-", "wait 30"]
    for _ in range(n):
        lines += [f"turn {knob} {step}", "wait 40"]
    lines += ["wait 100", f"expect dmax:{what} >-1"]
    if fine:
        lines += ["release OCT-", "wait 30"]
    if wav:
        lines += ["wavstop"]
    return lines + ["key 7 up", "wait 500"]


def compare(label, knob, n, step, pre, what):
    with tempfile.TemporaryDirectory() as d:
        off = run(["expect nosmooth:1 0"] + sweep(knob, n, step, pre, what), d, "off")[-1]
        on = run(sweep(knob, n, step, pre, what), d, "on")[-1]
    print(f"  {label}: the largest move a block {on} glided, {off} as steps (Q8)")
    check(f"{label}: glided, a quarter of a step or less a block ({on} <= {off} / 4)", 0 < on <= off // 4 + 1)


def level(path):
    """the highs' level (dB) in frames of 1024 samples"""
    with wave.open(str(path)) as w:
        raw = w.readframes(w.getnframes())
    d = struct.unpack("<%dh" % (len(raw) // 2), raw)
    x = [(d[i] + d[i + 1]) * 0.5 for i in range(0, len(d), 2)]
    hp = [x[i] - x[i - 1] for i in range(1, len(x))]
    return [10.0 * math.log10(sum(v * v for v in hp[k:k + 1024]) / 1024 + 1e-3) for k in range(0, len(hp) - 1024, 1024)]


FILTER = ["tap FX", "wait 30", "turn SELECT 1", "wait 30", "turn K2 1", "wait 30"]
EDIT2 = ["tap EDIT", "wait 30", "turn SELECT 1", "wait 30"]


def main():
    if not HOST.exists():
        sys.exit("zipper_test: build the host first (./build.sh --host)")
    print("== a knob's moves, glided: no steps")
    compare("CUT (the channel filter)", "K3", 40, -1, FILTER, "cut")
    compare("CUT (ANALOG's own, EDIT 2)", "K1", 40, -1, EDIT2, "ecut")
    with tempfile.TemporaryDirectory() as d:   # PAN: set as a CC or the editor would, a step every 40 ms, left to right
        pan = lambda pre: run(pre + ["expect sethr:20=-640 0", "key 7 down 110", "wait 400", "expect dmax:pan >-1"]
                              + sum([[f"expect sethr:20={v * 10} 0", "wait 40"] for v in range(-64, 64, 4)], [])
                              + ["wait 100", "expect dmax:pan >-1", "key 7 up"], d, "pan")[-1]
        off, on = pan(["expect nosmooth:1 0"]), pan([])
    print(f"  PAN: the largest move a block {on} glided, {off} as steps (Q8)")
    check(f"PAN: glided, a quarter of a step or less a block ({on} <= {off} / 4)", 0 < on <= off // 4 + 1)
    print("== what is heard: the sweep, a whole step and a tenth a detent")
    with tempfile.TemporaryDirectory() as d:
        run(sweep("K3", 40, -1, FILTER, "cut", wav="whole.wav"), d, "whole")
        run(sweep("K3", 40, -1, FILTER + ["turn K3 -28", "wait 100"], "cut", fine=True, wav="fine.wav"), d, "fine")
        w, f = level(Path(d) / "whole.wav"), level(Path(d) / "fine.wav")
    dw, df = w[2] - min(w[-4:]), f[2] - min(f[-4:])
    print(f"  the highs fall {dw:.1f} dB over 40 whole detents (80 steps), {df:.2f} dB over 40 tenths (4 steps, from CUT 71)")
    check("CUT swept: heard (the highs fall more than 10 dB)", dw > 10.0)
    check("FINE: heard, and finer (40 tenths move it, less than a sixth of 40 whole detents)", 0.1 < df < dw / 6.0)
    print("== the LFO's RATE swept on a vibrato: its output smooth")
    with tempfile.TemporaryDirectory() as d:
        vib = ["tap LFO", "wait 30", "turn K1 1", "wait 30", "turn K3 20", "wait 30", "key 7 down 110", "wait 400"]
        fast = run(vib + ["turn K2 20", "wait 100", "expect dmax:lfo >-1", "wait 1000", "expect dmax:lfo >-1",
                          "key 7 up"], d, "fast")[-1]
        swept = run(vib + ["expect dmax:lfo >-1"] + ["turn K2 1", "wait 40"] * 20 + ["turn K2 -1", "wait 40"] * 20
                    + ["expect dmax:lfo >-1", "key 7 up"], d, "swept")[-1]
    print(f"  the LFO's largest move a block: {swept / 1000:.3f} swept, {fast / 1000:.3f} at the sweep's fastest")
    check("RATE swept: no jump in the LFO (no bigger than its fastest rate's own move)", swept <= fast + 2)
    print("zipper_test: %d failed" % len(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
