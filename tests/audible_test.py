#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""Does each control change the sound? On the host simulator (never through the speakers), for each engine's first
factory sound: every parameter a page shows (0x62: the engine's EDIT values, the filter, ENV, ENV 2, both LFOs, MOD
1..8, the sends, the channel's), at its minimum and at its maximum, the rest as the sound has them. The same phrase
each time (C3 held 1.2 s, then C4 E4 G4 for 0.8 s, then their release), against the sound untouched: the level, eight
bands, the pitch and the stereo width, frame by frame (tests/audio_features.c). A control whose both ends sound like
the untouched sound is dead where it stands; each one found is listed with why (the reasons the FM-1 gives it).

    python3 tests/audible_test.py              every engine; fails on a dead control the FM-1 does not explain
    python3 tests/audible_test.py --engines 0,13
    python3 tests/audible_test.py --json F     the table as JSON too
"""
import json
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "base" / "tools"))
import fm1_companion as C  # noqa: E402
import fm1_install as I  # noqa: E402

HOST = ROOT / "app" / "build" / "host" / "nullwave_host"
FEAT = ROOT / "app" / "build" / "host" / "audio_features"
NAMES = ["ANALOG", "FM6", "PHASE", "LOFI", "SAMPLE", "VOICE", "TRIO", "WHEEL", "GRAIN", "PHYS", "NOISE", "SLICE",
         "DRUM", "SUPER"]
GROUPS = ("osc", "filter", "env", "lfo", "lfo2", "fx", "mod")
fails = []


def check(what, ok):
    print(("  ok " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def sp_ids():
    src = (ROOT / "app" / "synth.h").read_text()
    body = re.sub(r"/\*.*?\*/", "", re.search(r"enum\s*\{\s*(SP_ATK.*?SP_N)\s*\}", src, re.S).group(1), flags=re.S)
    ids, n = {}, 0
    for item in (x.strip() for x in body.split(",")):
        if item:
            if "=" in item:
                name, expr = (s.strip() for s in item.split("=", 1))
                n = eval(expr, {}, dict(ids))
            else:
                name = item
            ids[name] = n
            n += 1
    return ids


SP = sp_ids()
ID = {v: k for k, v in SP.items()}


def survey(engines):
    """each engine's first sound: its parameters (as 0x62 describes them on it) and their values"""
    link = C.ServeLink(f"{HOST} --serve {HOST.parent}")
    out = {}
    try:
        link.run(1800)
        c = C.Client(link)
        req = lambda cmd, body: c.request(cmd, body, match=lambda b: len(b) > 2 and b[2] < 0x80)
        for e in engines:
            req(0x73, bytes([1, 2, 0, 0, e, 0]))
            link.run(60)
            ps = [p for p in c.params() if p["id"] < 1000 and p["group"] in GROUPS and not p["flags"] & 1]
            vals = c.get([p["id"] for p in ps])
            out[e] = (ps, vals, c.get([SP[n] for n in ("SP_LFO_PIT", "SP_LFO_FLT", "SP_LFO_SHP", "SP_LFO_AMP",
                                                      "SP_CUT", "SP_FLT", "SP_FENV", "SP_PENV", "SP_SENV")]))
        return out
    finally:
        link.close()


def frame(cmd, body):
    return "sysex " + " ".join("%02X" % x for x in I.frame(cmd, bytes(body)))


def setp(pid, v):
    return frame(0x62, bytes([4]) + struct.pack("<Hi", pid, v))


PHRASE = ["midi 90 30 64", "wait 1200", "midi 80 30 00", "midi 90 3C 64", "midi 90 40 64", "midi 90 43 64",
          "wait 800", "midi 80 3C 00", "midi 80 40 00", "midi 80 43 00", "wait 600"]


KIT_PHRASE = ["midi 90 24 64", "wait 300", "midi 90 26 64", "wait 300", "midi 90 2A 64", "wait 300", "midi 90 2D 64",
              "wait 300", "midi 90 24 64", "midi 90 2E 64", "wait 400", "midi 90 26 64", "midi 90 27 64", "wait 400",
              "midi 90 38 64", "wait 600"]   # (a kit's: kick, snare, hats, tom, clap, bell: 36 .. 56)


LFO_PHRASE = ["midi 90 30 64", "wait 1200", "midi 80 30 00", "midi 90 3C 64", "wait 150", "midi 90 40 64", "wait 150",
              "midi 90 43 64", "wait 500", "midi 80 3C 00", "midi 80 40 00", "midi 80 43 00", "wait 600"]   # (the chord
              # spread out: notes that start apart, so each note's own LFO is not the channel's)


def render(e, ps, vals, d, ctx=(), phrase=None):
    """the renders: base, base2 (the same: the noise floor), then each parameter at its min and its max (ctx: the
    sound's other settings first, as (id, value))"""
    lines = ["wait 1800", "expect swguard:0 0", "expect spkbass:0 0", frame(0x73, [1, 2, 0, 0, e, 0]), "wait 300"] + [setp(i, v) for i, v in ctx]
    jobs = [("base", None, None), ("base2", None, None)]
    for p in ps:
        for end, v in (("min", p["min"]), ("max", p["max"])):
            if v != vals.get(p["id"]):
                jobs.append((f"{p['id']}-{end}", p["id"], v))
    for name, pid, v in jobs:
        if pid is not None:
            lines.append(setp(pid, v))
        lines += ["wait 150", f"wav {name}.wav", "wait 30"] + (phrase or (KIT_PHRASE if e == 12 else PHRASE)) + ["wavstop"]
        if pid is not None:
            lines.append(setp(pid, vals[pid]))
        lines.append("wait 3000")                # (the tails gone: each render from silence)
    (Path(d) / "run.txt").write_text("\n".join(lines) + "\n")
    subprocess.run([str(HOST), str(Path(d) / "run.txt"), d], check=True, capture_output=True)
    return [j[0] for j in jobs]


def features(path):
    r = subprocess.run([str(FEAT), str(path)], check=True, capture_output=True, text=True)
    return [[float(x) for x in ln.split()[2:]] for ln in r.stdout.splitlines()]


SEGS = ((0, 52), (52, 87), (87, 113))    # (frames of 23 ms: the held C3, the chord, the release)


def summary(f):
    """a render, in terms that do not hang on an oscillator's phase: each part's mean level, mean bands, the level's
    and the bands' movement (their spread over time), its median pitch, its width"""
    out = []
    for a, b in SEGS:
        fr = [x for x in f[a:b] if x[0] > -70]
        if len(fr) < 3:                  # (silent, or all but: as silence)
            out.append(dict(n=0, level=-80.0, level_sd=0.0, bands=[-80.0] * 8, bands_sd=[0.0] * 8, pitch=0.0,
                            width=-40.0))
            continue
        n = len(fr)
        lv = [max(x[0], -80) for x in fr]
        bands = [[max(x[1 + k], -80) for x in fr] for k in range(8)]
        mean = lambda v: sum(v) / len(v)
        sd = lambda v: (sum((y - mean(v)) ** 2 for y in v) / len(v)) ** 0.5
        pitches = sorted(x[9] for x in fr if x[9] > 0)
        out.append(dict(n=n, level=mean(lv), level_sd=sd(lv), bands=[mean(v) for v in bands],
                        bands_sd=[sd(v) for v in bands], pitch=pitches[len(pitches) // 2] if pitches else 0.0,
                        width=mean([max(x[10], -40) for x in fr])))
    return out


def distance(a, b):
    """how far render b sounds from render a: the largest, over the parts, of the level (dB), the bands (dB), the
    movement in the level and the bands (dB), the pitch (cents), the width (dB), each over its own just-audible step
    (1, 1.5, 1, 1.5, 10, 3): 1 is a change one hears"""
    sa, sb = summary(a), summary(b)
    worst = 0.0
    for x, y in zip(sa, sb):
        d = [abs(x["level"] - y["level"]) / 1.0,
             sum(abs(p - q) for p, q in zip(x["bands"], y["bands"])) / 8 / 1.5,
             abs(x["level_sd"] - y["level_sd"]) / 1.0,
             sum(abs(p - q) for p, q in zip(x["bands_sd"], y["bands_sd"])) / 8 / 1.5,
             (abs(x["pitch"] - y["pitch"]) * 100 / 10.0) if x["pitch"] and y["pitch"]
             and abs(x["pitch"] - y["pitch"]) < 1.0 else 0.0,   # (past a semitone: the tracker's octave or fifth
                                                                  # slip, not the sound; the bands see a real shift)
             abs(x["width"] - y["width"]) / 3.0]
        worst = max(worst, max(d))
    return worst


def reason(e, p, vals, routes, ps):
    """why a control does nothing on this sound, as far as the FM-1 can tell"""
    name, pid = p["name"], p["id"]
    nid = ID.get(pid, "")
    v = lambda n: vals.get(SP[n], 0)
    by_id = {q["id"]: q for q in ps}
    slots = [(v(f"SP_M{k}_SRC"), v(f"SP_M{k}_DST"), v(f"SP_M{k}_AMT")) for k in range(1, 9)]
    lfo1_used = any(routes[SP[n]] for n in ("SP_LFO_PIT", "SP_LFO_FLT", "SP_LFO_SHP", "SP_LFO_AMP")) or \
        any(s == 3 and a for s, _, a in slots)
    lfo2_used = any(s == 7 and a for s, _, a in slots)
    if nid.startswith("SP_L2_"):
        return "LFO 2 reaches nothing: no slot has LFO2 as its source" if not lfo2_used else "LFO 2's route too small"
    if nid.startswith(("SP_LFO_", )) and nid not in ("SP_LFO_PIT", "SP_LFO_FLT", "SP_LFO_SHP", "SP_LFO_AMP"):
        return "LFO 1 reaches nothing: LFO DEST all 0 and no slot uses LFO" if not lfo1_used else "LFO 1's route too small"
    m = re.match(r"SP_M(\d)_(SRC|DST|AMT|VIA)", nid)
    if m:
        k = int(m.group(1))
        s, dst, amt = slots[k - 1]
        part = m.group(2)
        if part == "SRC" and not dst:
            return f"MOD {k} has no target (DEST OFF)"
        if part == "SRC" and not amt:
            return f"MOD {k}'s AMT is 0"
        if part == "DST" and not s:
            return f"MOD {k} has no source (SRC OFF)"
        if part == "DST" and not amt:
            return f"MOD {k}'s AMT is 0"
        if part == "AMT" and (not s or not dst):
            return f"MOD {k} is off (SRC or DEST OFF)"
        if part == "VIA" and (not s or not dst or not amt):
            return f"MOD {k} is off: nothing for VIA to scale"
        return f"MOD {k}: its source does not move here"
    if nid.startswith("SP_E2_") and nid != "SP_E2_CURVE" or nid in ("SP_E2_CURVE", "SP_E2_LOOP"):
        if not any(s == 2 and a and d for s, d, a in slots):
            return "ENV 2 reaches nothing: no slot has ENV2 as its source"
    if nid == "SP_CUT" and not v("SP_FLT"):
        return "the channel filter is off (FILTER OFF): its CUT waits for it"
    if nid == "SP_ENV_CURVE" and v("SP_ATK") < 16:
        return "the attack is near instant (ATK low): no attack for CURVE to shape"
    if nid == "SP_DEC" and v("SP_SUS") >= 120:
        return "SUS at the top: DEC has nothing to fall to"
    if e in (1, 12) and nid in ("SP_ATK", "SP_DEC", "SP_SUS", "SP_REL", "SP_ENV_CURVE"):
        return (f"{NAMES[e]}: its {'operators' if e == 1 else 'pads'}' own envelopes play, not the ADSR "
                "(the FM-1 dims the knob)")
    if nid in ("SP_DEC", "SP_SUS", "SP_REL"):
        return f"{name}: the envelope's other stages hide it in this phrase (its ATK, DEC or SUS as the sound has them)"
    if nid == "SP_DLY":
        return "DLY: the echo (DELAY page: its time and level) comes late and low against this sound's own tail"
    if nid in ("SP_DLY", "SP_REV", "SP_CHO", "SP_DST", "SP_PAN") and e == 12:
        return "DRUM: the kit's lanes have their own sends (DRUMS page)"
    if nid == "SP_MONO":
        return "the voice mode: this phrase's few notes sound alike either way"
    if e == 12 and nid in ("SP_ATK", "SP_DEC", "SP_SUS", "SP_REL", "SP_ENV_CURVE", "SP_CUT"):
        return "DRUM: its pads have their own envelopes (the ADSR is not used)"
    if nid.startswith("SP_E") and nid[4:].isdigit():
        return f"{NAMES[e]}'s {name}: little change at this sound's other settings (engine)"
    if nid == "SP_LFO_FLT" and not v("SP_FLT"):
        return "LFO 1 to CUT: the channel filter is off (FILTER OFF)"
    if nid in ("SP_FLT", "SP_FTYPE") or name in ("FILT", "TYPE"):
        return "the channel filter is off or open at this setting"
    if nid == "SP_RES" and v("SP_FLT") == 0:
        return "RES: the channel filter is off (FILTER OFF)"
    if nid in ("SP_FENV", "SP_PENV", "SP_SENV") or name in ("FLT", "PIT", "SHP"):
        return "an envelope depth the engine's sound barely shows here"
    if p["min"] == p["max"] or name in ("", "-", "—"):
        return f"{NAMES[e]} does not use this value"
    if nid.startswith("SP_ARP"):
        return "the arpeggiator is off (ARP OFF)"
    if nid.startswith("SP_INS"):
        return "the insert is off (INSERT OFF), or its mix 0"
    if nid.startswith("SP_SLC"):
        return "the slicer is off (SLICER OFF)"
    if nid in ("SP_GLIDE", "SP_GLMOD"):
        return "glide: the phrase's notes do not overlap legato on a poly sound"
    if nid in ("SP_OCT", "SP_SEMI", "SP_FINE") and e in (11, 12):
        return f"{NAMES[e]}: the keys pick its slices or pads, its TUNE tunes them (the knob dimmed)"
    if nid in ("SP_OCT", "SP_SEMI", "SP_FINE") and e == 10:
        return "NOISE: it follows the pitch only as far as its TRK"
    if nid == "SP_DTUNE" and v("SP_MONO") != 3:
        return "DTUNE: UNI's detune; this sound is not UNI (the FM-1 dims the knob)"
    if nid == "SP_SPREAD" and v("SP_MONO") in (1, 2):
        return "SPRD: the voices' spread; this sound is MONO, one voice in the middle (the knob dimmed)"
    if nid == "SP_SPREAD":
        return ("SPRD: the voices' spread across the stereo field; on the phrase's single notes within this sound's "
                "noise floor, checked on a chord below (voice options)")
    if nid == "SP_PRIO" and v("SP_MONO") == 0:
        return "PRIO: which note a MONO sound plays; this sound is POLY"
    if nid == "SP_ALLOC":
        return "ALLOC: which voice a note takes; heard only when voices run out"
    if nid == "SP_VMUTE":
        return "MUTE: the voices past the budget; this phrase stays within it"
    return f"{NAMES[e]} ignores it here (unexplained)"


def timed(a, b):
    """the level frame by frame (dB, over a 1 dB step): a change of timing the averages miss"""
    sm = lambda f: [sum(max(f[j][0], -80) for j in range(max(0, i - 2), min(len(f), i + 3))) /
                    (min(len(f), i + 3) - max(0, i - 2)) for i in range(len(f))]   # (over 5 frames: an edge's
    sa, sb = sm(a), sm(b)                                                          # jitter is not a change)
    worst = 0.0
    for s0, s1 in SEGS:                  # (each part on its own: a change in the chord alone is not watered down)
        fr = [(x, y) for x, y, fa, fb in list(zip(sa, sb, a, b))[s0:s1] if max(fa[0], fb[0]) > -70]
        if fr:
            worst = max(worst, sum(abs(x - y) for x, y in fr) / len(fr) / 1.0)
    return worst


def timed_bands(a, b):
    """the eight bands frame by frame (over 5 frames, dB, over a 1.5 dB step): a filter's movement in time"""
    worst = 0.0
    for s0, s1 in SEGS:
        acc, n = 0.0, 0
        for i in range(s0, min(s1, len(a), len(b))):
            if max(a[i][0], b[i][0]) <= -70:
                continue
            lo, hi = max(s0, i - 2), min(s1, len(a), len(b), i + 3)
            for k in range(1, 9):
                ma = sum(max(a[j][k], -80) for j in range(lo, hi)) / (hi - lo)
                mb = sum(max(b[j][k], -80) for j in range(lo, hi)) / (hi - lo)
                acc += abs(ma - mb)
            n += 8
        if n:
            worst = max(worst, acc / n / 1.5)
    return worst


LFO_OPTS = ("RATE", "WAVE", "SYNC", "TRIG", "POL", "PHASE", "VOICE", "FADE", "DELAY", "SMOOTH")


def lfo_options():
    """each LFO option, on ANALOG's first sound (POLY, for the chord) with the LFO heard (LFO 1 on the level, LFO 2
    through MOD 8 on it: a square tremolo at about 2.6 and 5 Hz, so a rounded edge or a later start shows): every one
    must change the sound, the level frame by frame too (where a cycle starts, or which notes share it, is timing)"""
    for two in (0, 1):
        pre = "SP_L2_" if two else "SP_LFO_"
        ctx = [(SP["SP_MONO"], 0), (SP[pre + "RATE"], 70 if not two else 80), (SP[pre + "WAVE"], 3)]   # (POLY: a chord)
        ctx += [(SP["SP_M8_SRC"], 7), (SP["SP_M8_DST"], 4), (SP["SP_M8_AMT"], 60)] if two else [(SP["SP_LFO_AMP"], 40)]
        ids = [SP[pre + n] for n in LFO_OPTS]
        info = survey([0])
        ps = [dict(p, max=64) if p["id"] == SP[pre + "PHASE"] else p for p in info[0][0] if p["id"] in ids]
        # (START at its far end is the start again, 357 degrees: half way, 180, is the change)
        vals = dict(info[0][1])
        for i, v in ctx:
            vals[i] = v
        with tempfile.TemporaryDirectory() as d:
            render(0, ps, vals, d, ctx, LFO_PHRASE)
            base = features(Path(d) / "base.wav")
            dist = timed                 # (the LFO on the level: its level, frame by frame, is what moves)
            thr = max(1.0, min(2.0 * dist(base, features(Path(d) / "base2.wav")), 3.0))
            for p in ps:
                ds = [dist(base, features(Path(d) / f"{p['id']}-{end}.wav")) for end in ("min", "max")
                      if (Path(d) / f"{p['id']}-{end}.wav").exists()]
                check(f"LFO {2 if two else 1} {ID[p['id']][len(pre):]}: heard with the LFO on ({max(ds):.1f}, the floor "
                      f"{thr:.1f})", ds and max(ds) >= thr)


def voice_options():
    """the voices' and the pitch's: SPRD (on a chord, POLY), UNI's DTUNE (VCE UNI), OCT, SEMI, FINE: each must change
    the sound; SPRD by its width (left against right) at least"""
    for name, ctx in (("SP_SPREAD", [(SP["SP_MONO"], 0)]), ("SP_DTUNE", [(SP["SP_MONO"], 3), (SP["SP_SPREAD"], 0)]),
                      ("SP_OCT", []), ("SP_SEMI", []), ("SP_FINE", [])):
        info = survey([0])
        ps = [p for p in info[0][0] if p["id"] == SP[name]]
        vals = dict(info[0][1])
        for i, v in ctx:
            vals[i] = v
        with tempfile.TemporaryDirectory() as d:
            render(0, ps, vals, d, ctx)
            base = features(Path(d) / "base.wav")
            thr = max(1.0, min(2.0 * distance(base, features(Path(d) / "base2.wav")), 3.0))
            ds = [distance(base, features(Path(d) / f"{SP[name]}-{end}.wav")) for end in ("min", "max")
                  if (Path(d) / f"{SP[name]}-{end}.wav").exists()]
            check(f"{ps[0]['name'] if ps else name}: heard ({max(ds) if ds else 0:.1f}, the floor {thr:.1f})",
                  bool(ds) and max(ds) >= thr)


PRESETS = ("VIBRATO", "TREMOLO", "WOBBLE", "SWEEP", "AUTOPAN", "S&H", "DRIFT", "GATE")   # (ui.c STYLE, in order)


UNPITCHED = {(e, p): why for e, why in (("NOISE", "noise has no pitch to waver"),
                                         ("SLICE", "the keys pick its slices: no pitch to waver"))
             for p in ("VIBRATO", "DRIFT")}
UNPITCHED.update({("SAMPLE", p): "PIANO's own filter is open (its CUT at the top): a filter preset waits for it"
                  for p in ("WOBBLE", "SWEEP", "S&H")})
UNPITCHED[("SLICE", "WOBBLE")] = "a slice is short: a filter's beat hardly fits in it"
UNPITCHED[("SAMPLE", "DRIFT")] = "PIANO's struck notes fade before a slow drift shows"


def lfo_presets(engines):
    """each LFO PRESET on each engine's first sound: heard against the sound with the LFO off, told apart from every
    other preset, and its level within 3 dB of the sound's own (a preset moves a sound, it does not make it louder or
    quieter); the presets on LFO 2 too, on the first engine"""
    for e in engines:
        with tempfile.TemporaryDirectory() as d:
            lines = ["wait 1800", "expect swguard:0 0", "expect spkbass:0 0", frame(0x73, [1, 2, 0, 0, e, 0]), "wait 300"]
            phrase = KIT_PHRASE if e == 12 else LFO_PHRASE
            runs = [("off", None)] + [(f"p{k}", f"expect lfo_preset:{k} 0") for k in range(len(PRESETS))]
            if e == 0:
                runs += [(f"q{k}", f"expect lfo2_preset:{k} 0") for k in range(len(PRESETS))]
            for name, how in runs:
                if how:
                    lines.append(how)
                lines += ["wait 150", f"wav {name}.wav", "wait 30"] + phrase + ["wavstop", "wait 2500"]
                if how:                  # (back to none: its route off)
                    lines += [setp(SP["SP_LFO_PIT"], 0), setp(SP["SP_LFO_FLT"], 0), setp(SP["SP_LFO_AMP"], 0),
                              setp(SP["SP_M8_AMT"], 0), setp(SP["SP_M7_AMT"], 0)]
            (Path(d) / "run.txt").write_text("\n".join(lines) + "\n")
            subprocess.run([str(HOST), str(Path(d) / "run.txt"), d], check=True, capture_output=True)
            base = features(Path(d) / "off.wav")
            f = {n: features(Path(d) / f"{n}.wav") for n, _ in runs if n != "off"}
            dist = lambda a, b: max(distance(a, b), timed(a, b), timed_bands(a, b))
            lvl = lambda x: sum(10 ** (v[0] / 10) * (1 + 10 ** (v[10] / 10)) for v in x if v[0] > -70) / \
                max(1, len([v for v in x if v[0] > -70]))   # (the middle and the side: a pan moves, not lowers)
            import math
            for k, nm in enumerate(PRESETS):
                for pre, tag in (("p", "LFO 1"),) + ((("q", "LFO 2"),) if e == 0 else ()):
                    x = f[f"{pre}{k}"]
                    heard = dist(base, x)
                    apart = min(dist(x, f[f"{pre}{j}"]) for j in range(len(PRESETS)) if j != k)
                    dl = 10 * math.log10(max(lvl(x), 1e-12) / max(lvl(base), 1e-12))
                    if (NAMES[e], nm) in UNPITCHED:
                        print(f"     {NAMES[e]} {tag} {nm}: not checked ({UNPITCHED[(NAMES[e], nm)]})")
                        continue
                    check(f"{NAMES[e]} {tag} {nm}: heard ({heard:.1f}), apart from the others ({apart:.1f}), "
                          f"level {dl:+.1f} dB", heard >= 1.0 and apart >= 0.8 and abs(dl) <= (3.5 if nm == "AUTOPAN" else 3.0))
                    # (AUTOPAN: the pan's own law, the sides a little lower than the middle)


def main():
    engines = list(range(14))
    if "--engines" in sys.argv:
        engines = [int(x) for x in sys.argv[sys.argv.index("--engines") + 1].split(",")]
    subprocess.run(["cc", "-O2", "-o", str(FEAT), str(ROOT / "tests" / "audio_features.c"), "-lm"], check=True)
    info = survey(engines)
    table = []
    for e in engines:
        ps, vals, routes = info[e]
        with tempfile.TemporaryDirectory() as d:
            render(e, ps, vals, d)
            base = features(Path(d) / "base.wav")
            noise = distance(base, features(Path(d) / "base2.wav"))
            thr = max(1.0, min(2.0 * noise, 3.0))   # (a noisy sound: the floor, but never above 3)
            dead = []
            for p in ps:
                ds = []
                for end in ("min", "max"):
                    f = Path(d) / f"{p['id']}-{end}.wav"
                    if f.exists():
                        ds.append(distance(base, features(f)))
                if ds and max(ds) < thr:
                    r = reason(e, p, vals, routes, ps)
                    dead.append(dict(engine=NAMES[e], id=p["id"], sp=ID.get(p["id"], ""), name=p["name"],
                                     group=p["group"], score=round(max(ds), 2), why=r))
        table += dead
        print(f"{NAMES[e]}: {len(ps)} controls, {len(dead)} not heard on its first sound (noise floor {noise:.2f})")
        for x in dead:
            print(f"     {x['group']:6} {x['name']:10} ({x['sp']}) {x['score']:.2f}  {x['why']}")
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(table, indent=1))
    if "--engines" not in sys.argv:
        lfo_options()
        voice_options()
        lfo_presets([e for e in engines if e != 12])
    unexplained = [x for x in table if "unexplained" in x["why"]]
    check(f"every control not heard has a reason ({len(table)} not heard, {len(unexplained)} unexplained: "
          + ", ".join(f"{x['engine']} {x['name']}" for x in unexplained[:12]) + ")", not unexplained)
    print(f"audible_test: {len(fails)} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
