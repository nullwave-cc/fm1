#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""The render's cost and its voices, on the host simulator (never through the speakers):

  COST   each engine's first sound: one key held, a four-note chord held, UNI (three voices a note) held; the render's
         time against the blocks' real time, scaled to the FM-1's (x LOADX, the host's measure, as synth.c's ENG_COST),
         under a ceiling well inside the block (the FM-1 says CPU OVERLOAD over 90 %, and the voices' budget tightens
         over 72 %: VOICE LIMIT);
  LEAK   every factory sound: a chord played and let go, then the voices' cost back to 0 (no voice left sounding),
         with the sustain pedal too, and a MONO sound's note stack (keys over keys, let go in any order);
  QUIET  the render with nothing playing costs (almost) nothing.

    python3 tests/cpu_test.py
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import loudness_test as L  # noqa: E402
import audible_test as A  # noqa: E402

HOST, SP = L.HOST, A.SP
LOADX = 40                               # (the host's render time to the FM-1's: synth.c ENG_COST's scale)
KEY_MAX, CHORD_MAX, UNI_MAX, IDLE_MAX = 40.0, 60.0, 60.0, 2.0   # (% of a block's time on the FM-1, by the model)
SLOW = int(__import__("os").environ.get("SLOWX", "60"))                               # (a FM-1 half as slow again as the model: the budget learns it)
fails = []


def check(what, ok):
    print(("  ok " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def run(lines, key):
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "r.txt").write_text("\n".join(["wait 1500"] + lines) + "\n")
        r = subprocess.run([str(HOST), str(Path(d) / "r.txt"), d], capture_output=True, text=True)
    return [int(x) for x in re.findall(key + r" == (\d+)", r.stdout)]


def main():
    if not HOST.exists():
        sys.exit("cpu_test: build the host first (./build.sh --host)")
    print("== COST: one key, a chord, UNI, held (the FM-1's share of a block, by the host's measure x%d)" % LOADX)
    lines = ["expect render_permyriad >-1", "wait 3000", "expect render_permyriad >-1"]
    chord = (0x3C, 0x40, 0x43, 0x47)
    for e in range(len(L.NAMES)):
        lines += [L.frame(0x73, [1, 2, 0, 0, e, 0]), "wait 300", "expect render_permyriad >-1", "midi 90 3C 64",
                  "wait 2000", "expect render_permyriad >-1"]
        lines += [f"midi 90 {n:02X} 64" for n in chord[1:]] + ["wait 2000", "expect render_permyriad >-1"]
        lines += [f"midi 80 {n:02X} 00" for n in chord] + ["wait 2500", L.setp(SP["SP_MONO"], 3), "midi 90 3C 64",
                                                             "midi 90 43 64", "wait 300", "expect render_permyriad >-1",
                                                             "wait 2000", "expect render_permyriad >-1",
                                                             "midi 80 3C 00", "midi 80 43 00", "wait 2500"]
    v = run(lines, "render_permyriad")
    idle = v[1] * LOADX / 100.0
    check(f"nothing playing: {idle:.1f} % (at most {IDLE_MAX})", idle <= IDLE_MAX)
    worst = {}
    for e, nm in enumerate(L.NAMES):
        key, ch, uni = (x * LOADX / 100.0 for x in (v[3 + 5 * e], v[4 + 5 * e], v[6 + 5 * e]))
        print(f"  {nm:7} one key {key:5.1f} %   four keys {ch:5.1f} %   UNI two keys {uni:5.1f} %")
        worst[nm] = (key, ch, uni)
    k = max(worst, key=lambda n: worst[n][0])
    check(f"one key held under {KEY_MAX:.0f} % on every engine (the most {worst[k][0]:.1f}, {k})", worst[k][0] <= KEY_MAX)
    k = max(worst, key=lambda n: worst[n][1])
    check(f"four keys held under {CHORD_MAX:.0f} % (the most {worst[k][1]:.1f}, {k})", worst[k][1] <= CHORD_MAX)
    k = max(worst, key=lambda n: worst[n][2])
    check(f"UNI, two keys held, under {UNI_MAX:.0f} % (the most {worst[k][2]:.1f}, {k})", worst[k][2] <= UNI_MAX)

    print("== LEAK: every factory sound let go, its voices gone")
    sounds = L.SL.presets()
    lines = []
    for e, i, _ in sounds:
        lines += [L.frame(0x73, [1, 2, 0, 0, e, i]), "wait 200"] + [f"midi 90 {n:02X} 64" for n in chord[:3]]
        lines += ["wait 1200"] + [f"midi 80 {n:02X} 00" for n in chord[:3]] + ["wait 12000", "expect budget_used >-1"]
    left = run(lines, "budget_used")
    stuck = [f"{L.NAMES[e]} {nm}" for (e, i, nm), x in zip(sounds, left) if x]
    check(f"{len(left)} sounds: every voice ends after its release ({len(stuck)} left sounding"
          + (": " + ", ".join(stuck[:8]) if stuck else "") + ")", len(left) == len(sounds) and not stuck)
    lines = [L.frame(0x73, [1, 2, 0, 0, 0, 0]), "wait 200", "midi B0 40 7F"]
    lines += [f"midi 90 {n:02X} 64" for n in range(48, 72, 2)] + ["wait 500"]
    lines += [f"midi 80 {n:02X} 00" for n in range(48, 72, 2)] + ["wait 1000", "midi B0 40 00", "wait 12000",
                                                                  "expect budget_used >-1"]
    lines += [L.setp(SP["SP_MONO"], 1), "wait 100"] + [f"midi 90 {n:02X} 64" for n in (60, 64, 67, 72)]
    lines += ["wait 400"] + [f"midi 80 {n:02X} 00" for n in (64, 72, 60, 67)] + ["wait 12000", "expect budget_used >-1"]
    left = run(lines, "budget_used")
    check(f"the sustain pedal let go: no voice left ({left[0] if left else '?'})", bool(left) and left[0] == 0)
    check(f"MONO, keys over keys let go out of order: no voice left ({left[1] if len(left) > 1 else '?'})",
          len(left) > 1 and left[1] == 0)
    print("== UNDER LOAD: a FM-1 slower than the model (the host's measure x%d), a chord held on two channels" % SLOW)
    print("   the budget learns it and makes room before the render runs late; held notes keep their level")
    lines = ["expect sheds >-1", L.frame(0x73, [1, 2, 0, 0, 13, 0]), "wait 100", "turn ALGO 1", "wait 100",
             L.frame(0x73, [1, 2, 0, 0, 7, 0]), "wait 300", "wav load.wav"]
    lines += [f"midi 90 {n:02X} 64" for n in chord] + [f"midi 91 {n:02X} 64" for n in chord]
    lines += ["wait 12000", "expect render_permyriad >-1", "wait 4000", "expect render_permyriad >-1", "wavstop",
              "expect sheds >-1", "expect budget >-1", "expect overloads >-1"]
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "r.txt").write_text("\n".join(["wait 1500"] + lines) + "\n")
        r = subprocess.run([str(HOST), str(Path(d) / "r.txt"), d], capture_output=True, text=True,
                           env={**__import__("os").environ, "NW_LOADX": str(SLOW)})
        out = r.stdout
        m = L.blocks(Path(d) / "load.wav", 0.0, 16.0)
    get = lambda k: [int(x) for x in re.findall(k + r" == (\d+)", out)]
    load = get("render_permyriad")[-1] * SLOW / 100.0 if get("render_permyriad") else 999
    sheds = get("sheds")
    early, late = max(m[10:30]), max(m[-30:])
    print(f"  the load after 12 s {load:.0f} % (x{SLOW}); voices shed {sheds[-1] - sheds[0] if len(sheds) > 1 else '?'}"
          f"; budget {get('budget')[-1] if get('budget') else '?'}; level {early:.1f} then {late:.1f} LUFS")
    check(f"under load the render stays inside the block ({load:.0f} %, at most 85)", load <= 85.0)
    check(f"held notes keep their level ({late - early:+.1f} LU, at most 1.5 down)", late >= early - 1.5)
    print("cpu_test: %d failed" % len(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
