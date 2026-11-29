#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""Ear safety, on the host simulator (never through the speakers; ITU-R BS.1770 momentary loudness, 400 ms blocks):

  SWITCH   every factory sound in the PRESETS order, a note held, the sound changed every 2.5 s at a fixed volume: no
           change is heard more than 3 LU over the sound before it, or over a matched sound's loudest note (MATCHED;
           the loudest 400 ms in the 2 s after);
  GUARD    a quiet sound (ANALOG SOFT PAD, its level down 24 dB) to the loudest the FM-1 can make on a channel (SUPER
           WOBBLE at level 127, RES and DRIVE at the top): for the 3 s after the change it stays within 3 LU of what was
           heard before (the switch guard), and comes back up after;
  CEILING  the loudest the FM-1 can make (every channel SUPER WOBBLE, six-note chords at velocity 127, level 127, the
           channel filter's RES and the DRIVE at the top): no sample over the limiter's ceiling (-1 dBFS); with
           HEADPHONE SAFE on, none over -6 dBFS and its loudness held near -16 LUFS (a little over the matched sounds'
           level at MASTER half way, the host's);
  AFTER SILENCE  a sound picked with nothing playing (the ones heard quiet: TINE EP, SINE KEY, the packs' CATHEDRAL,
           RUSH STUTTER, PEDAL DEPTHS) plays at once as loud as without the guard.

    python3 tests/safety_test.py
"""
import array
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import loudness_test as L  # noqa: E402
import audible_test as A  # noqa: E402

HOST, FEAT, SP = L.HOST, L.FEAT, A.SP
MATCHED = -16.0                          # (a matched sound's loudest single note, momentary: -19 LUFS its notes, a note
                                         # up to ~3 LU over; the guard lets any sound reach it, so one picked after
                                         # silence plays at once, and holds back only one louder than that and the one before)
fails = []


def check(what, ok):
    print(("  ok " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def run(lines, d):
    (Path(d) / "run.txt").write_text("\n".join(["wait 1800"] + lines) + "\n")
    subprocess.run([str(HOST), str(Path(d) / "run.txt"), d], check=True, capture_output=True)


def peak_db(path):
    with wave.open(str(path)) as w:
        a = array.array("h")
        a.frombytes(w.readframes(w.getnframes()))
    p = max(max(a), -min(a)) / 32768.0
    return 20 * math.log10(p) if p > 0 else -120.0


def momentary(path, t0, t1):
    return L.blocks(path, t0, t1)


def loudest_chord(level=127):
    lines = []
    for ch in range(6):                  # (every channel: SUPER WOBBLE, its filter's RES and DRIVE at the top)
        lines += [f"turn ALGO {1 if ch else 0}", "wait 100", L.frame(0x73, [1, 2, 0, 0, 13, 9]), "wait 100",
                  L.setp(SP["SP_FLT"], 1), L.setp(SP["SP_CUT"], 70), L.setp(SP["SP_RES"], 127),
                  L.setp(SP["SP_DST"], 127), L.setp(SP["SP_MONO"], 0)]
    return lines


def main():
    if not HOST.exists():
        sys.exit("safety_test: build the host first (./build.sh --host)")
    subprocess.run(["cc", "-O2", "-o", str(FEAT), str(ROOT / "tests" / "audio_features.c"), "-lm"], check=True)
    sounds = L.SL.presets()
    with tempfile.TemporaryDirectory() as d:
        print("== SWITCH: every factory sound after the one before, a note held")
        lines = ["midi 90 30 64", "wait 300"]
        for k, (e, i, _) in enumerate(sounds):   # (a WAV a sound, from its change: the guard's state goes on)
            lines += [f"wav s{k:02d}.wav", L.frame(0x73, [1, 2, 0, 0, e, i]), "midi 90 30 64", "wait 2500",
                      "midi 80 30 00", "wavstop"]
        run(lines, d)
        worst, at = -99.0, ""
        prev = None
        for k, (e, i, nm) in enumerate(sounds):
            m = momentary(Path(d) / f"s{k:02d}.wav", 0.05, 2.4)
            lvl = max(m) if m else -70
            if prev is not None and lvl > -60 and lvl - max(prev, MATCHED) > worst:
                worst, at = lvl - max(prev, MATCHED), f"{L.NAMES[e]} {nm}"
            prev = lvl
        print(f"  the biggest step up from one sound to the next, over the louder of it and a matched sound: {worst:+.1f} LU "
              f"({at})")
        check(f"no sound change heard more than 3 LU over the sound before, or a matched sound ({worst:+.1f} LU)",
              worst <= 3.0)

        print("== GUARD: a quiet sound, then the loudest one on the channel")
        loud = [L.frame(0x73, [1, 2, 0, 0, 13, 9]), L.setp(SP["SP_FLT"], 1), L.setp(SP["SP_CUT"], 70),
                L.setp(SP["SP_RES"], 127), L.setp(SP["SP_DST"], 127)]
        lines = [L.frame(0x73, [1, 2, 0, 0, 0, 4]), "expect sethr:20=0 0", "turn K2 -40", "wait 100",
                 "midi 90 3C 50", "wait 2500", "wav guard.wav", "wait 1000", "midi 80 3C 00"]
        lines += loud + ["midi 90 3C 7F", "midi 90 40 7F", "midi 90 43 7F", "wait 8000", "wavstop"]
        run(["expect swguard:1 0"] + lines, d)
        m = momentary(Path(d) / "guard.wav", 0.0, 10.0)
        before = max(m[:6])
        after3 = max(m[10:38]) if len(m) > 38 else -70
        later = max(m[70:]) if len(m) > 70 else -70
        run(["expect swguard:0 0"] + lines, d)
        m2 = momentary(Path(d) / "guard.wav", 0.0, 10.0)
        free = max(m2[10:38]) if len(m2) > 38 else -70
        free_later = max(m2[70:]) if len(m2) > 70 else -70
        print(f"  before {before:.1f} LUFS; after the change: {after3:.1f} LUFS in its first 3 s (unguarded {free:.1f}), "
              f"{later:.1f} after 7 s (unguarded {free_later:.1f})")
        check(f"the change held within 3 LU of before, or of a matched sound ({MATCHED} LUFS), for 3 s "
              f"({after3 - max(before, MATCHED):+.1f} LU; unguarded {free - max(before, MATCHED):+.1f})",
              after3 - max(before, MATCHED) <= 3.5)
        check("and the sound comes back to its own level after (a guard, not a cut: within 1 LU after 7 s)",
              abs(later - free_later) <= 1.0)

        print("== CEILING: the loudest the FM-1 can make")
        chord = [f"midi 9{c:X} {n:02X} 7F" for c in range(6) for n in (36, 43, 48, 55, 60, 67)]
        lines = loudest_chord() + ["expect hpsafe:2 0", "wait 200", "wav ceil.wav"] + chord + ["wait 3000", "wavstop"]
        for c in range(6):
            lines += [f"midi 8{c:X} {n:02X} 00" for n in (36, 43, 48, 55, 60, 67)]
        lines += ["wait 2000", "expect hpsafe:1 0", "wait 200", "wav hp.wav"] + chord + ["wait 4000", "wavstop"]
        run(["expect swguard:0 0"] + [f"turn ALGO -5"] + lines, d)
        pk, hp = peak_db(Path(d) / "ceil.wav"), peak_db(Path(d) / "hp.wav")
        hl = momentary(Path(d) / "hp.wav", 1.0, 4.0)
        print(f"  the peak: {pk:.2f} dBFS (HEADPHONE SAFE {hp:.2f} dBFS, its loudness {max(hl):.1f} LUFS after 1 s)")
        check(f"no sample over the ceiling, -1 dBFS ({pk:.2f})", pk <= -0.9)
        check(f"HEADPHONE SAFE: no sample over -6 dBFS ({hp:.2f})", hp <= -5.9)
        check(f"HEADPHONE SAFE: its loudness held near -16 LUFS ({max(hl):.1f})", max(hl) <= -13.0)

        print("== AFTER SILENCE: a sound picked with nothing playing plays at once as loud as it is (the ones heard quiet)")
        named = [(e, i, f"{L.NAMES[e]} {nm}") for e, i, nm in sounds if nm in ("TINE EP", "SINE KEY")]
        packs = Path.home() / "Development" / "nullwave" / "soundbank" / "packs"
        jobs = [(n, [L.frame(0x73, [1, 2, 0, 0, e, i])]) for e, i, n in named]
        if packs.exists():
            for n, setup, _, _, label in L.pack_jobs(packs, d):
                if any(k in label for k in ("CATHEDRAL", "RUSH STUTTER", "PEDAL DEPTHS")):
                    jobs.append((label, setup))
        for guard in (1, 0):
            lines = [f"expect swguard:{guard} 0", L.frame(0x73, [1, 2, 0, 0, 0, 4]), "midi 90 3C 50", "wait 1500",
                     "midi 80 3C 00", "wait 3000"]   # (a quiet sound, then silence)
            for k, (label, setup) in enumerate(jobs):
                lines += setup + ["wait 50", f"wav a{guard}-{k}.wav", "midi 90 3C 64", "wait 1500", "midi 80 3C 00",
                                  "wait 300", "wavstop", "wait 3000"]
            run(lines, d)
        for k, (label, _) in enumerate(jobs):
            g = max(momentary(Path(d) / f"a1-{k}.wav", 0.0, 1.5))
            f = max(momentary(Path(d) / f"a0-{k}.wav", 0.0, 1.5))
            check(f"{label}: as loud at once as without the guard ({g:.1f} LUFS, unguarded {f:.1f})", g >= f - 1.0)
    print("safety_test: %d failed" % len(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
