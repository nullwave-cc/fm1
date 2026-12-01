#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""Every factory sound's peaks and DC, as the host renders it (never through the speakers): C2, C3, C4 (0.8 s each), the
chord C4 E4 G4 B4 (1.5 s), a held C3 and its release, on channel 1 at level 100, to WAV. Its peaks under the output
limiter's ceiling (-1 dBFS), clearly heard, no DC offset. How loud each is, matched by its trim, is tests/loudness_test.py's
(by loudness, LUFS, since 0.1.4; --write here is the older RMS matching, kept for reference). Run by
tests/run_tests.sh.

    python3 tests/sound_levels_test.py            check
    python3 tests/sound_levels_test.py --write    measure, then write app/factory_levels.h (the trims) from it
    python3 tests/sound_levels_test.py --json F   the measurements as JSON too
"""
import array
import json
import math
import re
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
FS = 44100
TARGET, PEAK_MAX, PEAK_STRUCK = -30.0, -12.0, -13.0   # (the output 6 dB lower from 0.1.4)
CEILING = -0.9                              # (the output limiter's -1 dBFS, a tenth over for rounding)
WIN_RMS, DC_MAX = 4.0, 0.002
STRUCK = {"DRUM", "SLICE", "PHYS"}          # (judged by their peak: a hit, not a held tone)
TRIM_LO, TRIM_HI = -36, 48                  # (half dB: -18 .. +24 dB, synth.c sound_trim_q8)
NAMES = ["ANALOG", "FM6", "PHASE", "LOFI", "SAMPLE", "VOICE", "TRIO", "WHEEL", "GRAIN", "PHYS", "NOISE", "SLICE",
         "DRUM", "SUPER"]
fails = []


def check(what, ok):
    print(("  ok " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def presets():
    link = C.ServeLink(f"{HOST} --serve {HOST.parent}")
    try:
        link.run(1800)
        c = C.Client(link)
        req = lambda cmd, body: c.request(cmd, body, match=lambda b: len(b) > 2 and b[2] < 0x80)
        out = []
        for e in range(len(NAMES)):
            r = req(0x73, bytes([1, 0, e]))
            for i in range(r[4]):
                o = 5 + i * 17
                out.append((e, i, r[o + 1:o + 17].rstrip(b"\0").decode()))
        return out
    finally:
        link.close()


def render(sounds, d):
    def note(n, on):
        return f"midi {'90' if on else '80'} {n:02X} {'64' if on else '00'}"
    lines = ["wait 1800", "expect swguard:0 0", "expect spkbass:0 0"]   # (each sound as it is: the switch guard and BASS LIFT off)
    for e, i, _ in sounds:
        fr = " ".join("%02X" % x for x in I.frame(0x73, bytes([1, 2, 0, 0, e, i])))
        lines += [f"sysex {fr}", "wait 400", f"wav {e:02d}-{i:02d}.wav", "wait 100"]
        for n in (36, 48, 60):
            lines += [note(n, 1), "wait 800", note(n, 0), "wait 700"]
        ch = (60, 64, 67, 71)
        lines += [note(n, 1) for n in ch] + ["wait 1500"] + [note(n, 0) for n in ch] + ["wait 1000"]
        lines += [note(48, 1), "wait 2000", note(48, 0), "wait 3000", "wavstop", "wait 600"]
    (Path(d) / "render.txt").write_text("\n".join(lines) + "\n")
    subprocess.run([str(HOST), str(Path(d) / "render.txt"), d], check=True, capture_output=True)


def db(x):
    return 20 * math.log10(x) if x > 0 else -120.0


def measure(path):
    w = wave.open(str(path))
    n = w.getnframes()
    a = array.array("h")
    a.frombytes(w.readframes(n))
    w.close()
    peak = max(max(a), -min(a)) / 32768
    h = a[2 * int(7.6 * FS):2 * int(8.9 * FS)]          # (DC: the mean while the held note sustains)
    dc = sum(h) / max(1, len(h)) / 32768
    s0, s1 = int(4.6 * FS), int(7.1 * FS)
    acc = 0.0
    for j in range(2 * s0, 2 * min(n, s1), 4):
        acc += a[j] * a[j]
    rms = math.sqrt(acc / max(1, (min(n, s1) - s0) // 2)) / 32768
    return db(peak), db(rms), dc


def trims_now():
    t = (ROOT / "app" / "factory_levels.h").read_text()
    m = re.search(r"FACTORY_TRIM\[14\]\[FACTORY_TRIM_MAX\] = \{(.*?)\};", t, re.S)
    rows = re.findall(r"\{([^{}]*)\}", m.group(1))
    out = {}
    for e, r in enumerate(rows):
        for i, v in enumerate(x.strip() for x in r.split(",") if x.strip()):
            out[(e, i)] = int(v)
    return out


def main():
    write = "--write" in sys.argv
    sounds = presets()
    trims = trims_now()
    rows = []
    with tempfile.TemporaryDirectory() as d:
        render(sounds, d)
        for e, i, nm in sounds:
            pk, rms, dc = measure(Path(d) / f"{e:02d}-{i:02d}.wav")
            rows.append(dict(engine=NAMES[e], name=nm, e=e, i=i, peak=round(pk, 1), rms=round(rms, 1), dc=round(dc, 5),
                             trim=trims.get((e, i), 0)))
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(rows, indent=1))
    if write:
        new = {}
        for r in rows:
            peak_room = (PEAK_STRUCK if r["engine"] in STRUCK else PEAK_MAX) - r["peak"]
            want = peak_room if r["engine"] in STRUCK else min(TARGET - r["rms"], peak_room)
            h = r["trim"] + int(round(want * 2))
            new[(r["e"], r["i"])] = max(TRIM_LO, min(TRIM_HI, h))
        body = ",\n".join("    {" + ", ".join(str(new.get((e, i), 0)) for i in range(16)) + "}" + f"   /* {NAMES[e]} */"
                          for e in range(len(NAMES)))
        h = (ROOT / "app" / "factory_levels.h").read_text()
        h = re.sub(r"static const int8_t FACTORY_TRIM\[14\]\[FACTORY_TRIM_MAX\] = \{.*?\};",
                   "static const int8_t FACTORY_TRIM[14][FACTORY_TRIM_MAX] = {\n" + body + "\n};", h, flags=re.S)
        (ROOT / "app" / "factory_levels.h").write_text(h)
        print("sound_levels_test: app/factory_levels.h written (build the host again, then check)")
        return
    capped = []
    for r in rows:
        nm = f"{r['engine']} {r['name']}"
        at_cap = r["trim"] >= TRIM_HI
        ok = r["peak"] <= CEILING and r["rms"] > -40.0   # (the level itself: tests/loudness_test.py, by loudness)
        check(f"{nm}: chord {r['rms']} dBFS RMS, peak {r['peak']} dBFS (under the limiter's {CEILING}), "
              f"trim {r['trim'] / 2:+.1f} dB", ok)
        check(f"{nm}: no DC offset ({r['dc'] * 100:.2f} %)", abs(r["dc"]) <= DC_MAX)
    if capped:
        print("  (at the trim's +24 dB limit, the engine itself quiet: " + ", ".join(capped) + ")")
    print(f"sound_levels_test: {len(rows)} sounds, {len(fails)} failed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
