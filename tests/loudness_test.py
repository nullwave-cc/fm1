#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""How loud each sound is to the ear: ITU-R BS.1770 loudness (K-weighted, gated: LUFS), on the host simulator (never
through the speakers). Every factory sound, on channel 1 at level 100, plays a phrase: single notes C2, C3, C4, C5 at
velocity 100 (0.6 s each), then the chord C4 E4 G4 (1.5 s), then C3 at velocity 64 and at 127. Measured:

  (a peaky sound, a loop's slices or a pluck, whose peaks the limiter would have to hold down more than GR_MAX dB to
  reach TARGET, is as loud as it can be clean, at most PEAKY_TOL under it, listed)
  NOTES  the single notes' loudness as heard: each note's momentary maximum (its loudest 400 ms block, 100 ms apart:
         a pluck's attack, a pad's sustain), averaged over the four as power: the sound's level, held to TARGET
         within TOL by its trim (app/factory_levels.h);
  CHORD  the chord's momentary maximum (louder, bounded: at most CHORD_MAX over its notes);
  V64, V127  the softer and the harder note against the notes at 100 (the velocity's range, reported).

    python3 tests/loudness_test.py               check (the factory sounds within TOL of TARGET)
    python3 tests/loudness_test.py --write       measure, then write the trims (app/factory_levels.h) from it
    python3 tests/loudness_test.py --packs DIR   also measure the sound packs under DIR (pack.json and its sounds, or
                                                 sounds.json; each sound sent as the editor sends it; read only);
                                                 --packs-only: only them
    python3 tests/loudness_test.py --json F      the measurements as JSON too
"""
import json
import math
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "base" / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import fm1_install as I  # noqa: E402
import sound_levels_test as SL  # noqa: E402

HOST = ROOT / "app" / "build" / "host" / "nullwave_host"
FEAT = ROOT / "app" / "build" / "host" / "audio_features"
TARGET, TOL, CHORD_MAX = -19.0, 1.0, 6.0
CHORD_LOOSE = {"NOISE WIND": 7.0}         # (filtered noise, most of it its reverb: its low notes' lows kept out of the
                                         # reverb, the chord above them keeps its whole tail)
GR_MAX, PEAKY_TOL = 3.0, 7.0               # (the limiter's most on a phrase; a peaky sound's room under TARGET)
TRIM_LO, TRIM_HI = -36, 120               # (half dB: -18 .. +60 dB, synth.c sound_trim_q8)
NAMES = SL.NAMES
fails = []

# the phrase, in seconds from the WAV's start: (start, end) of each part
NOTES_AT, NOTE_LEN, NOTE_GAP = 0.1, 1.0, 0.3
CHORD_AT = NOTES_AT + 4 * (NOTE_LEN + NOTE_GAP)
V64_AT = CHORD_AT + 1.5 + 0.8
V127_AT = V64_AT + NOTE_LEN + NOTE_GAP
END = V127_AT + NOTE_LEN + 0.8


def check(what, ok):
    print(("  ok " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def frame(cmd, body):
    return "sysex " + " ".join("%02X" % x for x in I.frame(cmd, bytes(body)))


def setp(pid, v):
    return frame(0x62, bytes([4]) + struct.pack("<Hi", pid, v))


def phrase():
    def note(n, v, on):
        return f"midi {'90' if on else '80'} {n:02X} {v:02X}" if on else f"midi 80 {n:02X} 00"
    out = ["wait 100"]
    for n in (36, 48, 60, 72):
        out += [note(n, 100, 1), f"wait {int(NOTE_LEN * 1000)}", note(n, 0, 0), f"wait {int(NOTE_GAP * 1000)}"]
    out += [note(n, 100, 1) for n in (60, 64, 67)] + ["wait 1500"] + [note(n, 0, 0) for n in (60, 64, 67)] + ["wait 800"]
    for v in (64, 127):
        out += [note(48, v, 1), f"wait {int(NOTE_LEN * 1000)}", note(48, 0, 0), f"wait {int(NOTE_GAP * 1000)}"]
    return out + ["wait 800"]


def render(jobs, d):
    """jobs: (name, the lines that set the sound); each to name.wav"""
    lines = ["wait 1800", "expect swguard:0 0", "expect spkbass:0 0"]   # (each sound as it is: the switch guard and BASS LIFT off)
    for name, setup in jobs:
        lines += setup + ["wait 400", "expect lim_gr >-1", f"wav {name}.wav"] + phrase()
        lines += ["wavstop", "expect lim_pm >-1", "expect lim_gr >-1", "wait 3000"]   # (the limiter over the phrase)
    (Path(d) / "render.txt").write_text("\n".join(lines) + "\n")
    r = subprocess.run([str(HOST), str(Path(d) / "render.txt"), d], check=True, capture_output=True, text=True)
    pm = [int(x) for x in re.findall(r"ok lim_pm == (\d+)", r.stdout)]
    gr = [int(x) for x in re.findall(r"ok lim_gr == (\d+)", r.stdout)][1::2]
    return list(zip(pm, gr))


def blocks(path, t0, t1):
    """momentary loudness (400 ms blocks, 100 ms apart) over t0 .. t1"""
    n = max(1, int((t1 - t0 - 0.4) / 0.1) + 1)
    r = subprocess.run([str(FEAT), "--loud", f"{t0:.3f}", "0.1", "0.4", str(n), str(path)], check=True,
                       capture_output=True, text=True)
    return [float(x) for x in r.stdout.split()]


def integrated(bl):
    """BS.1770's gating: blocks over -70 LUFS, then over 10 LU under their mean"""
    g = [x for x in bl if x > -70.0]
    if not g:
        return -70.0
    m = 10 * math.log10(sum(10 ** (x / 10) for x in g) / len(g))
    g = [x for x in g if x > m - 10.0]
    return round(10 * math.log10(sum(10 ** (x / 10) for x in g) / len(g)), 1)


def note_max(path, t0, t1):
    """a note's loudness as heard: its loudest 400 ms (momentary max: a pluck's attack, a pad's sustain)"""
    return max(blocks(path, t0, t1 + 0.3))


def pmean(xs):
    xs = [x for x in xs if x > -70.0]
    return round(10 * math.log10(sum(10 ** (x / 10) for x in xs) / len(xs)), 1) if xs else -70.0


def measure(path):
    notes = pmean([note_max(path, NOTES_AT + k * (NOTE_LEN + NOTE_GAP), NOTES_AT + k * (NOTE_LEN + NOTE_GAP) + NOTE_LEN)
                   for k in range(4)])
    chord = round(note_max(path, CHORD_AT, CHORD_AT + 1.5), 1)
    v64 = round(note_max(path, V64_AT, V64_AT + NOTE_LEN), 1)
    v127 = round(note_max(path, V127_AT, V127_AT + NOTE_LEN), 1)
    short = max(blocks(path, NOTES_AT, END)) if notes > -70 else -70.0
    return dict(notes=notes, chord=chord, v64=v64, v127=v127, max_momentary=round(short, 1))


def factory_jobs():
    return [(f"{e:02d}-{i:02d}", [frame(0x73, [1, 2, 0, 0, e, i])], e, i, f"{NAMES[e]} {nm}")
            for e, i, nm in SL.presets()]


MSRC = ["OFF", "ENV", "ENV2", "LFO", "VEL", "PRS", "RND", "LFO2", "MW", "KEY"]
MDST = ["OFF", "CUT", "PIT", "SHP", "AMP", "PAN", "LFO", "LFO2", "L1RT", "L2RT", "FINE", "RES", "DRIVE", "DLY", "REV",
        "GLIDE", "E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"]


def preset_file(s, engine):
    """a pack sound (a nullwave preset) as the editor sends it: the preset file (docs/EDITOR-PROTOCOL.md 0x61), its values by
    id, its first four mod slots, its FM6 patch"""
    import base64
    vals = [(int(k), int(v)) for k, v in s.get("params", {}).items() if str(k).isdigit()]
    for j, m in enumerate(s.get("mods", [])[:4]):
        if m.get("src") in MSRC and m.get("dst") in MDST:
            vals += [(81 + 3 * j, MSRC.index(m["src"])), (82 + 3 * j, MDST.index(m["dst"])), (83 + 3 * j, int(m["amt"]))]
    name = s.get("name", "PACK").encode()[:16]
    b = struct.pack("<IBBBBB", 0x5250574E, 1, engine, 1, 0, len(name)) + name.ljust(16, b"\0")
    b += bytes([len(vals)]) + b"".join(struct.pack("<Hh", i, v) for i, v in vals)
    fm6 = base64.b64decode(s["fm6"]) if s.get("fm6") else b""
    return b + (bytes([1]) + fm6[:96] if len(fm6) >= 96 else b"\0")


def native_sound(f):
    """a sound of a pack in the FM-1 sounds standard (.fm1sound.json) -> its nullwave preset, as in sounds.json: its
    native.nullwave block, its values back by id"""
    nw = json.loads(f.read_text()).get("native", {}).get("nullwave", {})
    ids = nw.get("ids", {})
    byid = {ids[f"{g}/{n}"]: v for g, vals in nw.get("params", {}).items()
            for n, v in vals.items() if f"{g}/{n}" in ids}
    params = {str(i): byid[i] for i in sorted(byid)}
    return {**{k: nw[k] for k in ("name", "engine", "category", "mods", "fm6") if k in nw}, "params": params}


def packs_in(root):
    """the packs under root: a pack in the FM-1 sounds standard (pack.json with fm1pack) or one from before it
    (sounds.json) -> [(folder, name, title, sounds)]"""
    out = []
    for d in sorted(p for p in Path(root).iterdir() if p.is_dir()):
        pj = json.loads((d / "pack.json").read_text()) if (d / "pack.json").is_file() else {}
        if "fm1pack" in pj:
            nm = pj.get("native", {}).get("nullwave", {}).get("name", d.name)
            out.append((d, nm, pj.get("title", nm), [native_sound(d / rel) for rel in pj.get("sounds", [])]))
        elif (d / "sounds.json").is_file():
            pk = json.loads((d / "sounds.json").read_text())
            out.append((d, pk.get("name", d.name), pk.get("title", pk.get("name")), pk.get("sounds", [])))
    return out


def pack_jobs(root, d):
    """the packs' sounds, each as the editor would send it (a preset file, played on the channel)"""
    out = []
    for f, pname, ptitle, sounds in packs_in(root):
        pk = {"name": pname, "title": ptitle}
        for k, s in enumerate(sounds):
            if s.get("engine") not in NAMES:
                continue
            e = NAMES.index(s["engine"])
            name = f"p-{pk['name']}-{k:02d}"
            (Path(d) / f"{name}.nwpr").write_bytes(preset_file(s, e))
            out.append((name, [f"expect presetfile:{Path(d) / (name + '.nwpr')} 0", "wait 200"], e, -1,
                        f"{pk.get('title', pk.get('name'))}: {s.get('name')} ({s['engine']}, {s.get('category', '')})"))
    return out


def main():
    if not HOST.exists():
        sys.exit("loudness_test: build the host first (./build.sh --host)")
    subprocess.run(["cc", "-O2", "-o", str(FEAT), str(ROOT / "tests" / "audio_features.c"), "-lm"], check=True)
    packs = sys.argv[sys.argv.index("--packs") + 1] if "--packs" in sys.argv else None
    rows = []
    with tempfile.TemporaryDirectory() as d:
        jobs = ([] if "--packs-only" in sys.argv else factory_jobs()) + (pack_jobs(packs, d) if packs else [])
        for k in range(0, len(jobs), 20):        # (twenty a run)
            part = jobs[k:k + 20]
            lim = render([(n, s) for n, s, _, _, _ in part], d)
            for k2, (n, _, e, i, label) in enumerate(part):
                pm, gr = lim[k2] if k2 < len(lim) else (0, 0)
                rows.append(dict(name=label, e=e, i=i, lim_pm=pm, lim_gr_db=gr / 10.0, **measure(Path(d) / f"{n}.wav")))
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(rows, indent=1))
    fac = [r for r in rows if r["i"] >= 0]
    if "--write" in sys.argv:
        trims = SL.trims_now()
        new = dict(trims)
        for r in fac:
            if r["notes"] <= -69:
                continue
            want = TARGET - r["notes"]
            if r["lim_gr_db"] > GR_MAX - 0.7:   # (a peaky sound the limiter holds down: as loud as it can be clean, no more)
                want = min(want, GR_MAX - 0.7 - r["lim_gr_db"])
            new[(r["e"], r["i"])] = max(TRIM_LO, min(TRIM_HI, trims.get((r["e"], r["i"]), 0) + int(round(want * 2))))
        body = ",\n".join("    {" + ", ".join(str(new.get((e, i), 0)) for i in range(16)) + "}" + f"   /* {NAMES[e]} */"
                          for e in range(len(NAMES)))
        h = (ROOT / "app" / "factory_levels.h").read_text()
        h = re.sub(r"static const int8_t FACTORY_TRIM\[14\]\[FACTORY_TRIM_MAX\] = \{.*?\};",
                   "static const int8_t FACTORY_TRIM[14][FACTORY_TRIM_MAX] = {\n" + body + "\n};", h, flags=re.S)
        (ROOT / "app" / "factory_levels.h").write_text(h)
        print("loudness_test: app/factory_levels.h written (build the host again, then check)")
        return
    for r in sorted([r for r in rows if r["i"] < 0], key=lambda r: r["notes"]):
        print(f"  pack {r['name']}: notes {r['notes']} LUFS ({r['notes'] - TARGET:+.1f} LU), chord {r['chord']}, "
              f"the limiter {r['lim_gr_db']:.1f} dB")
    if not fac:
        sys.exit(0)
    sp = sorted(fac, key=lambda r: r["notes"])
    print(f"  the factory sounds' notes: {sp[0]['notes']} .. {sp[-1]['notes']} LUFS "
          f"(spread {sp[-1]['notes'] - sp[0]['notes']:.1f} LU, target {TARGET} ± {TOL})")
    print("  the quietest: " + ", ".join(f"{r['name']} {r['notes']}" for r in sp[:10]))
    print("  the loudest: " + ", ".join(f"{r['name']} {r['notes']}" for r in sp[::-1][:10]))
    on = [r for r in fac if r["lim_pm"] > 0]
    print(f"  the limiter over the phrases (notes at 100, a chord, a note at 127): it turned {len(on)} of {len(fac)} "
          f"sounds down at some point; the deepest {max([r['lim_gr_db'] for r in fac] + [0]):.1f} dB "
          f"({max(fac, key=lambda r: r['lim_gr_db'])['name']}); on average {sum(r['lim_pm'] for r in fac) / 10 / len(fac):.2f} % "
          "of the time")
    for r in fac:
        peaky = r["lim_gr_db"] >= GR_MAX - 1.0 and r["notes"] < TARGET - TOL
        check(f"{r['name']}: notes {r['notes']} LUFS (chord {r['chord']}, v64 {r['v64']}, v127 {r['v127']}; the limiter "
              f"{r['lim_gr_db']:.1f} dB at most)" + (" (peaky: as loud as it is clean)" if peaky else ""),
              (abs(r["notes"] - TARGET) <= TOL or (peaky and TARGET - r["notes"] <= PEAKY_TOL))
              and r["chord"] - r["notes"] <= CHORD_LOOSE.get(r["name"], CHORD_MAX) and r["lim_gr_db"] <= GR_MAX + 1.0)
    print(f"loudness_test: {len(fac)} sounds, {len(fails)} failed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
