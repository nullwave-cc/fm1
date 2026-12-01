#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""Every factory sound's level across the keyboard, as the host renders it (never through the speakers): C1, C2, C3, C4,
C5 and C6 at velocity 100, each held 0.7 s, its level the loudness of its first half second; and C3 four times, each
from silence, as loud each time (within REPEAT_MAX: a free oscillator's phase must not decide a note's level) (ITU-R BS.1770's
K-weighting, as LUFS: the lows and highs weighed as heard). A sound's notes may spread at
most SPREAD_MAX dB (the loudest against the quietest that sounds); a kit's pads, played one by one, at most PAD_MAX dB
off the kit's median. Run by tests/run_tests.sh after ./build.sh --host.

    python3 tests/keyboard_levels_test.py            check
    python3 tests/keyboard_levels_test.py --json F   the measurements as JSON too
"""
import array
import json
import re
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "base" / "tools"))
import fm1_companion as C  # noqa: E402
import fm1_install as I  # noqa: E402

HOST = ROOT / "app" / "build" / "host" / "nullwave_host"
FEAT = ROOT / "app" / "build" / "host" / "audio_features"
FS = 44100
NOTES = (24, 36, 48, 60, 72, 84)
SPREAD_MAX, PAD_MAX, QUIET = 8.0, 6.0, -60.0
REPEATS, REPEAT_MAX = 4, 2.0              # (C3 four times: within 2 dB of each other)
# (a sound whose own randomness is the point: its notes may differ more: PHYS's excitation, GRAIN's and NOISE's
# randomness, and the presets whose random LFOs move the cutoff or the detune)
RANDOM = {"PHYS", "GRAIN", "NOISE", "SLICE", "SUPER REESE", "SUPER DRIFT PAD", "PHASE WIRE"}   # (SLICE: each note the next
# slice; PHASE WIRE: its second oscillator runs free in the engine, 2 .. 3 dB)
SPREAD_RANDOM = 12.0                     # (and across the keys, one render each, they spread more)
PURE, SPREAD_PURE = {"SINE KEY"}, 10.0   # (a pure tone: its C1, 33 Hz, weighed down the most by the K-weighting's
                                         # high-pass, with no harmonics of its own above it; measured dry)
NAMES = ["ANALOG", "FM6", "PHASE", "LOFI", "SAMPLE", "VOICE", "TRIO", "WHEEL", "GRAIN", "PHYS", "NOISE", "SLICE",
         "DRUM", "SUPER"]
DRUM = 12
fails = []


def check(what, ok):
    print(("  ok " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def sounds_and_pads():
    """[(engine, preset, name)], and each kit's pads' notes {preset: [(lane name, note)]}"""
    link = C.ServeLink(f"{HOST} --serve {HOST.parent}")
    try:
        link.run(1800)
        c = C.Client(link)
        req = lambda cmd, body: c.request(cmd, body, match=lambda b: len(b) > 2 and b[2] < 0x80)
        out, pads = [], {}
        for e in range(len(NAMES)):
            r = req(0x73, bytes([1, 0, e]))
            for i in range(r[4]):
                o = 5 + i * 17
                out.append((e, i, r[o + 1:o + 17].rstrip(b"\0").decode()))
        for e, i, _ in out:
            if e != DRUM:
                continue
            req(0x73, bytes([1, 2, 5, 0, e, i]))      # (channel 6, the kit's)
            link.run(50)
            r = req(0x73, bytes([1, 3, 5]))
            n, lanes = r[4], []
            for k in range(n):
                o = 5 + k * 18
                lanes.append((r[o + 2:o + 18].rstrip(b"\0").decode(), r[o + 1]))
            pads[i] = lanes
        return out, pads
    finally:
        link.close()


DRY = (18, 19)                           # (SP_DLY, SP_REV: the sends, 0 here: a sound's level across the keys, its
                                         # effects aside; a long reverb's tail weighed on a note's first half second)


def dry_lines():
    import struct
    return ["sysex " + " ".join("%02X" % x for x in I.frame(0x62, bytes([4]) + struct.pack("<Hi", i, 0))) for i in DRY]


def render(sounds, pads, d):
    note = lambda n, on: f"midi {'90' if on else '80'} {n:02X} {'64' if on else '00'}"
    lines = ["wait 1800", "expect swguard:0 0", "expect spkbass:0 0"]   # (each sound as it is: the switch guard and BASS LIFT off)
    for e, i, _ in sounds:
        fr = " ".join("%02X" % x for x in I.frame(0x73, bytes([1, 2, 0, 0, e, i])))
        lines += [f"sysex {fr}", "wait 200"] + dry_lines() + ["wait 200", f"wav k{e:02d}-{i:02d}.wav", "wait 100"]
        for n in ([p[1] for p in pads[i]] if e == DRUM else NOTES):
            lines += [note(n, 1), "wait 700", note(n, 0), "wait 500"]
        lines += ["wavstop", "wait 300"]
        if e != DRUM:                    # (the same note four times, from silence: as loud each time)
            lines += ["wait 2500", f"wav r{e:02d}-{i:02d}.wav", "wait 100"]   # (the last note's tail gone)
            for _ in range(REPEATS):
                lines += [note(48, 1), "wait 700", note(48, 0), "wait 2500"]
            lines += ["wavstop", "wait 300"]
    (Path(d) / "keys.txt").write_text("\n".join(lines) + "\n")
    subprocess.run([str(HOST), str(Path(d) / "keys.txt"), d], check=True, capture_output=True)


def levels(path, count):
    """each note's loudness (BS.1770 K-weighted, LUFS-like): how loud it is to the ear, a kick's lows and a hat's highs
    weighed as they are heard (tests/audio_features.c --loud)"""
    r = subprocess.run([str(FEAT), "--loud", "0.11", "1.2", "0.5", str(count), str(path)], check=True,
                       capture_output=True, text=True)
    return [round(float(x), 1) for x in r.stdout.split()]


CUT_MAX = 40                             # (half dB: a note cut at most 20 dB)
KEYS_H = ROOT / "app" / "factory_keys.h"


def tables():
    t = KEYS_H.read_text()
    cut = [[[0] * 6 for _ in range(16)] for _ in range(14)]
    m = re.search(r"FACTORY_KEYCUT\[14\]\[16\]\[6\] = \{(.*?)\};\n", t, re.S)
    for e, i, v in re.findall(r"\[(\d+)\]\[(\d+)\] = \{([-\d, ]+)\}", m.group(1)):
        cut[int(e)][int(i)] = [int(x) for x in v.split(",")]
    m = re.search(r"FACTORY_LANES\[4\]\[8\] = \{(.*?)\};", t, re.S)
    lanes = [[int(x) for x in r.split(",")] for r in re.findall(r"\{([\d, ]+)\}", m.group(1))]
    return cut, lanes


def write(rows):
    """the cuts and the lanes' levels from these measurements (on top of the ones they were made with)"""
    cut, lanes = tables()
    for r in rows:
        heard = [x for x in r["levels"] if x > QUIET]
        if not heard:
            continue
        if r["e"] == DRUM:
            med = sorted(heard)[len(heard) // 2]
            room = [x + 20 * math.log10(127 / lanes[r["i"]][k]) for k, x in enumerate(r["levels"]) if x > QUIET]
            med = min(med, min(room) + 2.0)   # (a pad already at 127 cannot come up: the others come down to it)
            for k, x in enumerate(r["levels"]):
                if x > QUIET and abs(x - med) > 2.5:
                    g = lanes[r["i"]][k] * 10 ** ((med - x) / 20)
                    lanes[r["i"]][k] = max(12, min(127, int(round(g))))
            continue
        if max(heard) - min(heard) <= SPREAD_MAX - 1:
            continue                     # (within: its notes as they are)
        ref = min(heard) + 4.0
        c = cut[r["e"]][r["i"]]
        for k, x in enumerate(r["levels"]):
            if x > ref:
                c[k] = max(-CUT_MAX, c[k] + int(round((ref - x) * 2)))
    ents = [f"    [{e}][{i}] = {{" + ", ".join(str(v) for v in cut[e][i]) + f"}}   /* {NAMES[e]} {i} */"
            for e in range(14) for i in range(16) if any(cut[e][i])]
    body = ("static const int8_t FACTORY_KEYCUT[14][16][6] = {\n" + ",\n".join(ents) + "};\n") if ents else \
        "static const int8_t FACTORY_KEYCUT[14][16][6] = {{{0}}};\n"
    t = KEYS_H.read_text()
    t = re.sub(r"static const int8_t FACTORY_KEYCUT\[14\]\[16\]\[6\] = .*?\};\n", lambda m: body, t, flags=re.S)
    t = re.sub(r"static const uint8_t FACTORY_LANES\[4\]\[8\] = \{.*?\};",
               "static const uint8_t FACTORY_LANES[4][8] = {\n" + ",\n".join(
                   "    {" + ", ".join(str(v) for v in l) + "}" for l in lanes) + "};", t, flags=re.S)
    KEYS_H.write_text(t)
    print("keyboard_levels_test: app/factory_keys.h written (build the host again, then check)")


def unison(d):
    """UNI (three voices, detuned by DTUNE, spread by SPRD) as loud as the same note POLY: each engine's first sound
    (not DRUM: a kit has no UNI), C3 held, POLY then UNI at DTUNE 20 and 127, SPRD 0 and 127; -> each engine's
    UNI against POLY, dB (the --write's UNI_TRIM from it)"""
    import struct
    setp = lambda i, v: "sysex " + " ".join("%02X" % x for x in I.frame(0x62, bytes([4]) + struct.pack("<Hi", i, v)))
    ids = {n: i for i, n in enumerate(["SP_ATK", "SP_REL", "SP_FTYPE"])}   # (the few ids this needs, below)
    src = (ROOT / "app" / "synth.h").read_text()
    body = re.sub(r"/\*.*?\*/", "", re.search(r"enum\s*\{\s*(SP_ATK.*?SP_N)\s*\}", src, re.S).group(1), flags=re.S)
    n = 0
    for item in (x.strip() for x in body.split(",")):
        if item:
            if "=" in item:
                nm, expr = (q.strip() for q in item.split("=", 1))
                n = eval(expr, {}, dict(ids))
            else:
                nm = item
            ids[nm] = n
            n += 1
    lines, cases = ["wait 1800", "expect swguard:0 0", "expect spkbass:0 0"], []   # (each as it is: the switch guard and BASS LIFT off)
    for e in [x for x in range(14) if x != DRUM]:
        for mode, dt, sp in ((0, 20, 0), (3, 20, 0), (3, 127, 0), (3, 127, 127)):
            name = f"u{e}-{mode}-{dt}-{sp}"
            cases.append((e, mode, dt, sp, name))
            lines += [" ".join(["sysex"] + ["%02X" % x for x in I.frame(0x73, bytes([1, 2, 0, 0, e, 0]))]), "wait 200"] + dry_lines() + [
                      setp(ids["SP_MONO"], mode), setp(ids["SP_DTUNE"], dt), setp(ids["SP_SPREAD"], sp), "wait 50",
                      f"wav {name}.wav", "wait 50", "midi 90 30 64", "wait 900", "midi 80 30 00", "wavstop", "wait 2500"]
    (Path(d) / "uni.txt").write_text("\n".join(lines) + "\n")
    subprocess.run([str(HOST), str(Path(d) / "uni.txt"), d], check=True, capture_output=True)
    lv = {}
    for e, mode, dt, sp, name in cases:
        r = subprocess.run([str(FEAT), "--loud", "0.15", "1.0", "0.7", "1", str(Path(d) / f"{name}.wav")], check=True,
                           capture_output=True, text=True)
        lv[(e, mode, dt, sp)] = float(r.stdout.split()[0])
    out = {}
    for e in [x for x in range(14) if x != DRUM]:
        base = lv[(e, 0, 20, 0)]
        diffs = []
        for k in ((3, 20, 0), (3, 127, 0), (3, 127, 127)):
            x = lv[(e,) + k]
            diffs.append(x - base)
            if "--write" not in sys.argv:
                lim = 3.0 if NAMES[e] in RANDOM else 2.0
                check(f"{NAMES[e]} UNI (DTUNE {k[1]}, SPRD {k[2]}) {x:.1f} LU against POLY {base:.1f}: within "
                      f"{lim:.0f} dB", abs(x - base) <= lim)
        out[e] = sum(diffs[:2]) / 2
    return out


def main():
    subprocess.run(["cc", "-O2", "-o", str(FEAT), str(ROOT / "tests" / "audio_features.c"), "-lm"], check=True)
    with tempfile.TemporaryDirectory() as d:
        uni = unison(d)
    if "--write" in sys.argv:            # (UNI_TRIM: each engine's stack brought to its POLY level, on what it has)
        t = KEYS_H.read_text()
        old = [int(x) for x in re.search(r"UNI_TRIM\[14\] = \{([-\d, ]+)\}", t).group(1).split(",")]
        new = [max(-24, min(24, old[e] - int(round(uni.get(e, 0.0) * 2)))) for e in range(14)]
        t = re.sub(r"UNI_TRIM\[14\] = \{[-\d, ]+\}", "UNI_TRIM[14] = {" + ", ".join(map(str, new)) + "}", t)
        KEYS_H.write_text(t)
    sounds, pads = sounds_and_pads()
    rows = []
    with tempfile.TemporaryDirectory() as d:
        render(sounds, pads, d)
        for e, i, nm in sounds:
            if e == DRUM:
                lv = levels(Path(d) / f"k{e:02d}-{i:02d}.wav", len(pads[i]))
                rows.append(dict(engine=NAMES[e], name=nm, e=e, i=i, pads=[p[0] for p in pads[i]], levels=lv))
            else:
                r = subprocess.run([str(FEAT), "--loud", "0.21", "3.2", "0.5", str(REPEATS),
                                str(Path(d) / f"r{e:02d}-{i:02d}.wav")], check=True, capture_output=True, text=True)
                rows.append(dict(engine=NAMES[e], name=nm, e=e, i=i, notes=list(NOTES),
                                 levels=levels(Path(d) / f"k{e:02d}-{i:02d}.wav", len(NOTES)),
                                 repeats=[round(float(x), 1) for x in r.stdout.split()]))
    for r in rows:
        nm = f"{r['engine']} {r['name']}"
        heard = [x for x in r["levels"] if x > QUIET]
        if r["e"] == DRUM:
            med = sorted(heard)[len(heard) // 2] if heard else -120.0
            off = [(p, round(x - med, 1)) for p, x in zip(r["pads"], r["levels"]) if abs(x - med) > PAD_MAX]
            r["spread"] = round(max(heard) - min(heard), 1) if heard else 0.0
            check(f"{nm}: pads within {PAD_MAX:.0f} dB of the kit's median {med} LUFS"
                  + (f" (off: {', '.join(f'{p} {o:+}' for p, o in off)})" if off else ""), not off)
        else:
            r["spread"] = round(max(heard) - min(heard), 1) if heard else 0.0
            lim = SPREAD_RANDOM if r["engine"] in RANDOM or nm in RANDOM else SPREAD_PURE if nm in PURE else SPREAD_MAX
            check(f"{nm}: C1..C6 {' '.join(f'{x:.0f}' for x in r['levels'])} LU, spread {r['spread']} dB "
                  f"(at most {lim:.0f})", r["spread"] <= lim)
            rp = r["repeats"]
            if r["engine"] not in RANDOM and nm not in RANDOM:
                check(f"{nm}: C3 four times {' '.join(f'{x:.1f}' for x in rp)} LU, within {REPEAT_MAX:.0f} dB",
                      max(rp) - min(rp) <= REPEAT_MAX)
    if "--write" in sys.argv:
        write(rows)
        return 0
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(rows, indent=1))
    print(f"keyboard_levels_test: {len(rows)} sounds, {len(fails)} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
