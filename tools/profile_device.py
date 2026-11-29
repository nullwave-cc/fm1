#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""Where the FM-1's sound engine spends its time, read from a connected FM-1 while you play: once a second, the
render's profile (from 0.1.4-dev18: each engine's voices, the channels' filters, their post, the channels' control,
the master's effects and output, the whole render and its slowest block, per mille of real time) and the
diagnostics (CPU, RENDER PEAK, STALLS, late blocks, the stacks). It only reads: no parameter is changed, no note, no
file, no update.

    python3 tools/profile_device.py [--port NAME] [--seconds N] [--csv FILE]

Needs mido with python-rtmidi (as base/tools/fm1_install.py). Ctrl-C stops it, with a summary (average and most of
each part over the run).
"""
import argparse
import csv
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "base" / "tools"))
import fm1_companion as C  # noqa: E402

DIAG = 0xF030
NAMES = ["STALLS", "STALL MAX us", "FLASH STALLS", "RENDER PEAK", "LATE BLOCKS", "FLASH WRITES", "FLASH MAX ms",
         "IRQ STACK", "MAIN STACK", "UI DRAW us", "LFO FPS",
         "ANALOG", "FM6", "PHASE", "LOFI", "SAMPLE", "VOICE", "TRIO", "WHEEL", "GRAIN", "PHYS", "NOISE", "SLICE",
         "DRUM", "SUPER", "FILTER", "POST", "CHANNELS", "MASTER", "SYNTH", "PEAK", "CPU"]
ENGINES = NAMES[11:25]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port")
    ap.add_argument("--seconds", type=float, default=0.0)
    ap.add_argument("--csv")
    ap.add_argument("--serve-cmd", help="a host simulator (NAME_host --serve) instead of an FM-1 (the tests)")
    a = ap.parse_args()
    if a.serve_cmd:
        import shlex
        link = C.ServeLink(shlex.split(a.serve_cmd))
    else:
        link = C.find(C.INST.MidoBackend(), a.port)
    c = C.Client(link)
    ids = [DIAG + i for i in range(len(NAMES))]
    rows, t0 = [], time.monotonic()
    out = open(a.csv, "w", newline="") if a.csv else None
    w = csv.writer(out) if out else None
    if w:
        w.writerow(["t"] + NAMES)
    print("reading (only reading) once a second; Ctrl-C to stop")
    try:
        while not a.seconds or time.monotonic() - t0 < a.seconds:
            v = c.get(ids)
            row = [v.get(i) for i in ids]
            rows.append(row)
            if w:
                w.writerow([round(time.monotonic() - t0, 1)] + row)
            have = row[11] is not None
            line = f"CPU {fmt(row[31])}  PEAK {fmt(row[3])}  late {row[4]}  stalls {row[0]}"
            if have:
                eng = "  ".join(f"{n} {fmt(x)}" for n, x in zip(ENGINES, row[11:25]) if x)
                line += (f" | synth {fmt(row[29])} (voices {fmt(sum(x or 0 for x in row[11:25]))}, filter {fmt(row[25])},"
                         f" post {fmt(row[26])}, control {fmt((row[27] or 0) - sum(x or 0 for x in row[11:27]))},"
                         f" master {fmt(row[28])}), worst block {fmt(row[30])}  {eng}")
            else:
                line += " | (this firmware has no profile: install 0.1.4-dev18 or later)"
            print(line, flush=True)
            link.run(1000) if hasattr(link, "run") else time.sleep(1.0)   # (the simulator: a second of its time)
    except KeyboardInterrupt:
        pass
    finally:
        if out:
            out.close()
        link.close()
    if rows:
        print("\nover the run (average / most), % of real time:")
        for k, n in enumerate(NAMES):
            xs = [r[k] for r in rows if r[k] is not None]
            if xs and (k >= 11 or k == 3):
                print(f"  {n:12} {sum(xs) / len(xs) / 10:6.1f} / {max(xs) / 10:6.1f}")


def fmt(x):
    return "-" if x is None else f"{x / 10:.1f}%"


if __name__ == "__main__":
    main()
