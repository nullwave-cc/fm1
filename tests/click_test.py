#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""Does a held note click? On the host simulator (never through the speakers): every factory sound's C4 held for 4 s
(the key's pressure steady), recorded. A click is a step in the wave: its second difference far above what the sound
itself has (its own sharpest, a thousandth of the held part: a pulse's edges, a sync's resets come every cycle; a
click a few times a second). Any held stretch with a step over RATIO times that is a click
(a sample's loop point that does not meet, a voice's state jumping). Kits and slices (they are hits) and the sounds
that are noise (their steps are their sound) are left out.

    python3 tests/click_test.py
"""
import array
import statistics
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import loudness_test as L  # noqa: E402

RATIO = 3.0
SKIP = {"DRUM", "SLICE", "NOISE"}
GLITCHY = {"GRAIN GLITCH"}               # (its stutter and its held steps are the sound: left out of the note-end check)
fails = []


def check(what, ok):
    print(("  ok " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def steps(path):
    with wave.open(str(path)) as w:
        a = array.array("h")
        a.frombytes(w.readframes(w.getnframes()))
    x = [(a[2 * k] + a[2 * k + 1]) * 0.5 for k in range(len(a) // 2)]
    d2 = [abs(x[k] - 2 * x[k - 1] + x[k - 2]) for k in range(2, len(x))]
    held = d2[int(1.0 * 44100):int(4.0 * 44100)]   # (after the attack and its fall, before the release)
    if not held:
        return 0.0, 0.0
    first = held[:44100]
    ref = sorted(first)[int(len(first) * 0.999)]   # (the sound's own sharpest, a thousandth of the time: a pulse's edges,
                                                 # a sync's resets, every cycle; a click is rarer and bigger; over the
                                                 # held part's first second, where a falling pluck is still as loud as
                                                 # where the window starts)
    if ref < 2.0:
        return 0.0, 0.0
    worst = max(held)
    return worst / ref, held.index(worst) / 44100.0 + 1.0


def main():
    sounds = [(e, i, nm) for e, i, nm in L.SL.presets() if L.NAMES[e] not in SKIP]
    with tempfile.TemporaryDirectory() as d:
        lines = ["wait 1800", "expect swguard:0 0"]
        for e, i, _ in sounds:
            lines += [L.frame(0x73, [1, 2, 0, 0, e, i]), "wait 300", f"wav {e:02d}-{i:02d}.wav", "midi 90 3C 64",
                      "wait 4200", "midi 80 3C 00", "wavstop", "wait 2500"]
        (Path(d) / "r.txt").write_text("\n".join(lines) + "\n")
        subprocess.run([str(L.HOST), str(Path(d) / "r.txt"), d], check=True, capture_output=True)
        for e, i, nm in sounds:
            r, at = steps(Path(d) / f"{e:02d}-{i:02d}.wav")
            check(f"{L.NAMES[e]} {nm}: held, its biggest step {r:.1f} x its own sharpest ({at:.2f} s)", r <= RATIO)
    print("== a note's end: the sound falls to silence, never steps to it (a pluck's DC, the output's silent blocks),")
    print("   and a pluck's first peak is rounded, not cut flat; every factory sound, C2 and C5 as well as C4")
    every = [(e, i, nm) for e, i, nm in L.SL.presets() if f"{L.NAMES[e]} {nm}" not in GLITCHY]
    with tempfile.TemporaryDirectory() as d:
        lines = ["wait 1800", "expect swguard:0 0"]
        for e, i, _ in every:
            lines += [L.frame(0x73, [1, 2, 0, 0, e, i]), "wait 300", f"wav t{e:02d}-{i:02d}.wav"]
            for n in (0x24, 0x48, 0x3C):
                lines += [f"midi 90 {n:02X} 64", "wait 700", f"midi 80 {n:02X} 00", "wait 300"]
            lines += ["wait 4000", "wavstop"]
        (Path(d) / "r.txt").write_text("\n".join(lines) + "\n")
        subprocess.run([str(L.HOST), str(Path(d) / "r.txt"), d], check=True, capture_output=True)
        bad_end, bad_flat = [], []
        for e, i, nm in every:
            with wave.open(str(Path(d) / f"t{e:02d}-{i:02d}.wav")) as w:
                a = array.array("h")
                a.frombytes(w.readframes(w.getnframes()))
            x = [(a[2 * k] + a[2 * k + 1]) * 0.5 for k in range(len(a) // 2)]
            steps0, run = 0, 0                   # (silence: 32 samples or more of 0; its edge next to a sample over 64)
            for k in range(len(x)):
                if x[k] == 0:
                    run += 1
                    continue
                if run >= 32 and k > run and abs(x[k]) > 64 and not any(0 <= k / 44100.0 - t < 0.03 for t in (0, 1, 2)):
                    steps0 += 1              # (from silence straight to a level: no fade in, though no note started)
                if run == 0 and k + 32 < len(x) and abs(x[k]) > 64 and all(v == 0 for v in x[k + 1:k + 33]):
                    steps0 += 1              # (from a level straight to silence)
                run = 0
            flat = sum(1 for k in range(3, len(x)) if x[k] == x[k - 1] == x[k - 2] and abs(x[k]) > 12000
                       and abs(x[k - 2] - x[k - 3]) > 64)   # (cut flat: come at fast; a slow low note's own round top,
                                          # BASS LIFT's on a kick, can hold a sample or two)
            if steps0:
                bad_end.append(f"{L.NAMES[e]} {nm} ({steps0})")
            if flat:
                bad_flat.append(f"{L.NAMES[e]} {nm} ({flat})")
        check(f"{len(every)} sounds: none steps to silence or from it ({len(bad_end)}"
              + (": " + ", ".join(bad_end[:8]) if bad_end else "") + ")", not bad_end)
        check(f"none clipped flat ({len(bad_flat)}" + (": " + ", ".join(bad_flat[:8]) if bad_flat else "") + ")",
              not bad_flat)
    print(f"click_test: {len(sounds)} sounds, {len(fails)} failed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
