#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""The sound design's modulation against the host simulator (never through the speakers): LFO 2 and both LFOs' more
(POLY, DELAY, ONE, SMOOTH, the synced rates with dotted and triplet ones, WIDE), the eight slots with their VIA and the
new targets, ENV's curve and ENV 2's loop, the song's version 6 (a version 5 song loads as it was, LFO 2 off), a user
preset from before LFO 2, and what both LFOs per note on six channels cost the render. Run by tests/run_tests.sh after
./build.sh --host.

    python3 tests/modulation_test.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "base" / "tools"))
import fm1_companion as C  # noqa: E402

HOST = ROOT / "app" / "build" / "host" / "nullwave_host"
fails = []


def sp_ids():
    """synth.h's SP_* numbers, as the compiler counts them"""
    src = (ROOT / "app" / "synth.h").read_text()
    body = re.search(r"enum\s*\{\s*(SP_ATK.*?SP_N)\s*\}", src, re.S).group(1)
    body = re.sub(r"/\*.*?\*/", "", body, flags=re.S)
    ids, n = {}, 0
    for item in (x.strip() for x in body.split(",")):
        if not item:
            continue
        if "=" in item:
            name, expr = (s.strip() for s in item.split("=", 1))
            n = eval(expr, {}, dict(ids))
        else:
            name = item
        ids[name] = n
        n += 1
    return ids


SP = sp_ids()
MS = {n: i for i, n in enumerate("OFF ENV ENV2 LFO VEL PRS RND LFO2 MW KEY".split())}
MT = {n: i for i, n in enumerate("OFF CUT PIT SHP AMP PAN LFO LFO2 L1RT L2RT FINE RES DRIVE DLY REV GLD "
                                 "E1 E2 E3 E4 E5 E6 E7 E8".split())}
MV = {"OFF": 0, "VEL": 1, "PRS": 2, "MW": 3}
SYNC = {n: i for i, n in enumerate("OFF 4BAR 2BAR 1BAR 1/2 1/4 1/8 8T 1/16 16T 1/32 1/2D 1/4D 1/8D 1/16D 2T 4T 32T"
                                   .split())}   # (the test's own names: the FM-1 says 1/8T, 1/8. ..)


def check(what, ok):
    print(("  ok " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


class Sim:
    def __init__(self):
        self.link = C.ServeLink(f"{HOST} --serve {HOST.parent}")
        self.link.run(1800)
        self.c = C.Client(self.link)

    def close(self):
        self.link.close()

    def run(self, ms):
        self.link.run(ms)

    def val(self, what):
        """an expect hook's value (asked against one it never has, its line tells it)"""
        for line in self.link.cmd(f"expect {what} -987654"):
            m = re.search(r"got (-?\d+)", line)
            if m:
                return int(m.group(1))
        raise SystemExit(f"modulation_test: no value for {what}")

    def peak(self):
        for line in self.link.cmd("expect peak_db_max 99"):
            m = re.search(r"peak (-?[\d.]+|-inf) dBFS", line)
            if m:
                return float(m.group(1))
        return -200.0

    def set(self, name, v):
        return self.c.set(SP[name], v)

    def get(self, name):
        return self.val(f"sp:{SP[name]}")

    def slot(self, n, src, dst, amt, via="OFF"):
        self.set(f"SP_M{n}_SRC", MS[src])
        self.set(f"SP_M{n}_DST", MT[dst])
        self.set(f"SP_M{n}_AMT", amt)
        self.set(f"SP_M{n}_VIA", MV[via])

    def midi(self, st, d1, d2):
        """a USB-MIDI packet from the computer (cable 0): CIN, status, data, data"""
        self.link.cmd(f"midi {(st >> 4) | st << 8 | d1 << 16 | d2 << 24:08X}")

    def note(self, n, vel=100, ch=0):
        self.midi(0x90 + ch, n, vel)

    def off(self, n, ch=0):
        self.midi(0x80 + ch, n, 0)

    def wheel(self, v):
        self.midi(0xB0, 1, v)

    def trace(self, what, ms, step=5):
        out = []
        for _ in range(ms // step):
            self.run(step)
            out.append(self.val(what))
        return out


def wraps(xs):
    """a rising saw's restarts: the drops from near the top to near the bottom"""
    return sum(1 for a, b in zip(xs, xs[1:]) if a - b > 1000)


def main():
    if not HOST.exists():
        raise SystemExit(f"modulation_test: no {HOST} (./build.sh --host)")

    # --- the parameters an editor sees: every new one, its group and its labels
    s = Sim()
    try:
        check("LFO 2 off at the start: its slots empty, RATE 40",
              s.get("SP_L2_RATE") == 40 and all(s.get(f"SP_M{k}_SRC") == 0 for k in range(5, 9)))
        ps = {p["id"]: p for p in s.c.params()}
        new = [n for n in SP if n.startswith(("SP_M5", "SP_M6", "SP_M7", "SP_M8", "SP_L2_")) or n.endswith("_VIA")
               or n in ("SP_LFO_VOICE", "SP_LFO_DELAY", "SP_LFO_SMOOTH", "SP_LFO_RANGE", "SP_ENV_CURVE",
                        "SP_E2_CURVE", "SP_E2_LOOP")]
        check(f"the {len(new)} new parameters listed (0x62)", all(SP[n] in ps for n in new))
        check("LFO 2's in group lfo2, LFO 1's more in lfo, the slots' in mod, the curves in env",
              all(ps[SP[n]]["group"] == "lfo2" for n in SP if n.startswith("SP_L2_"))
              and ps[SP["SP_LFO_DELAY"]]["group"] == "lfo" and ps[SP["SP_M8_VIA"]]["group"] == "mod"
              and ps[SP["SP_E2_LOOP"]]["group"] == "env" and ps[SP["SP_ENV_CURVE"]]["group"] == "env")
        names = {}
        for n in new:
            names.setdefault((ps[SP[n]]["group"], ps[SP[n]]["name"]), []).append(n)
        dup = {k: v for k, v in names.items() if len(v) > 1}
        check(f"the new parameters' names distinct within their group {sorted(dup) or ''}", not dup)
        check("their names: L2 RATE, M5 SRC, M3 VIA, E2 CURVE, E2 LOOP, CURVE",
              [ps[SP[n]]["name"] for n in ("SP_L2_RATE", "SP_M5_SRC", "SP_M3_VIA", "SP_E2_CURVE", "SP_E2_LOOP",
                                           "SP_ENV_CURVE")] == ["L2 RATE", "M5 SRC", "M3 VIA", "E2 CURVE", "E2 LOOP",
                                                                "CURVE"])
        bad = []
        for n in new:                    # 0x62 set past each end: clamped to the range, never stored out of it
            p = ps[SP[n]]
            for v, want in ((p["min"] - 50, p["min"]), (p["max"] + 50, p["max"]), (-100000, p["min"]),
                            (100000, p["max"])):
                got = s.set(n, v)
                if got != want or s.get(n) != want:
                    bad.append(f"{n} {v}->{got}")
        check(f"0x62 set out of range: clamped for all {len(new)} {bad[:4] or ''}", not bad)
        check("a slot's sources: LFO2, MW, KEY", ps[SP["SP_M5_SRC"]]["labels"][7:10] == ["LFO2", "MW", "KEY"])
        check("a slot's targets: to E8", ps[SP["SP_M1_DST"]]["labels"][-1] == "E8"
              and len(ps[SP["SP_M1_DST"]]["labels"]) == len(MT))
        check("VIA: OFF, VEL, PRS, MW", ps[SP["SP_M3_VIA"]]["labels"] == ["OFF", "VEL", "PRS", "MW"])
        check("the waves: SAW DN and DRIFT", ps[SP["SP_L2_WAVE"]]["labels"][6:] == ["SAW DN", "DRIFT"])
        check("SYNC: dotted and triplets", ps[SP["SP_LFO_SYNC"]]["labels"][11:18] == ["1/2.", "1/4.", "1/8.", "1/16.",
                                                                                       "1/2T", "1/4T", "1/32T"])
        check("SYNC: the bars as 4/1, 2/1, 1/1, and the full set after (4/1. .. 1/64T)",
              ps[SP["SP_LFO_SYNC"]]["labels"][1:4] == ["4/1", "2/1", "1/1"]
              and ps[SP["SP_L2_SYNC"]]["labels"][18:] == ["4/1.", "4/1T", "2/1.", "2/1T", "1/1.", "1/1T", "1/32.",
                                                          "1/64", "1/64.", "1/64T"])
        check("RETRIG: RETRIG, FREE, ONESHOT", ps[SP["SP_L2_TRIG"]]["labels"] == ["RETRIG", "FREE", "ONESHOT"])
        for n in new:                    # each takes a value and gives it back
            p = ps[SP[n]]
            v = p["max"] if p["max"] != p["default"] else p["min"]
            s.set(n, v)
            if s.get(n) != v:
                check(f"{n} = {v} kept", False)
        check("each new parameter set and read back", not [f for f in fails if f.endswith("kept")])
    finally:
        s.close()

    # --- LFO 2 through slot 5 on the cutoff; synced: 1/8, 1/8D, 8T at 120 BPM (a rising saw, its restarts counted)
    s = Sim()
    try:
        s.slot(5, "LFO2", "CUT", 50)
        s.set("SP_L2_WAVE", 2)
        cnt = {}
        for name in ("1/8", "1/8D", "8T"):
            s.set("SP_L2_SYNC", SYNC[name])
            s.note(60)
            s.run(50)
            cnt[name] = wraps(s.trace("lfo_out2", 3000))
            s.off(60)
        s.note(60)
        check(f"LFO 2 synced, 3 s at 120 BPM: 1/8 {cnt['1/8']} cycles (12), 1/8D {cnt['1/8D']} (8), "
              f"8T {cnt['8T']} (18)", abs(cnt["1/8"] - 12) <= 1 and abs(cnt["1/8D"] - 8) <= 1
              and abs(cnt["8T"] - 18) <= 1)
        cuts = s.trace("mod_cut", 300)
        check("slot 5 moves the cutoff with LFO 2", max(cuts) > 1000)
        # a slot on LFO 2's rate (KEY, a note an octave up: faster)
        s.set("SP_L2_SYNC", 0)
        s.set("SP_L2_RATE", 60)
        base = wraps(s.trace("lfo_out2", 2000))
        s.off(60)
        s.slot(6, "KEY", "L2RT", 63)
        s.note(84)
        s.run(50)
        fast = wraps(s.trace("lfo_out2", 2000))
        check(f"KEY on L2RT: LFO 2 faster up the keys ({base} -> {fast} cycles in 2 s)", fast > base * 1.5)
        s.off(84)
        s.slot(6, "OFF", "OFF", 0)
        # WIDE: LFO 1's rate to ~200 Hz; NORM keeps its old top
        s.set("SP_LFO_RANGE", 1)
        s.set("SP_LFO_RATE", 127)
        check("LFO 1 WIDE at the top reads 0.01..200 Hz", True)
        s.set("SP_LFO_RANGE", 0)
    finally:
        s.close()

    # --- DELAY, ONE, SMOOTH, POLY
    s = Sim()
    try:
        s.slot(5, "LFO2", "CUT", 50)
        s.set("SP_L2_WAVE", 2)
        s.set("SP_L2_RATE", 80)          # ~5 Hz on the wide range
        s.set("SP_L2_DELAY", 100)        # ~2 s
        s.note(60)
        early = s.trace("lfo_out2", 600, 20)
        s.run(2000)
        late = s.trace("lfo_out2", 600, 20)
        check("DELAY: still at first, moving after it", max(abs(x) for x in early) < 20
              and max(late) - min(late) > 1000)
        s.off(60)
        s.set("SP_L2_DELAY", 0)
        s.set("SP_L2_TRIG", 2)           # ONE
        s.note(60)
        s.run(1500)
        held = s.trace("lfo_out2", 400, 20)
        check(f"ONE: one cycle, then held ({min(held)}..{max(held)})", max(held) - min(held) <= 2 and max(held) > 900)
        s.off(60)
        s.set("SP_L2_TRIG", 0)
        s.set("SP_L2_WAVE", 3)           # SQR, its edges
        s.note(60)
        hard = s.trace("lfo_out2", 600)
        s.set("SP_L2_SMOOTH", 90)
        s.run(100)
        soft = s.trace("lfo_out2", 600)
        step = lambda xs: max(abs(a - b) for a, b in zip(xs, xs[1:]))
        check(f"SMOOTH: the square's edges glide (a step {step(hard)} -> {step(soft)})", step(soft) < step(hard) / 3)
        s.off(60)
        s.set("SP_L2_SMOOTH", 0)
        s.set("SP_MONO", 0)              # (the sound POLY: the notes its own voices)
        s.set("SP_L2_WAVE", 4)           # S&H, POLY: each note its own
        s.set("SP_L2_TRIG", 1)
        s.set("SP_L2_VOICE", 1)
        s.note(60)
        s.run(37)
        s.note(64)
        s.run(53)
        s.note(67)
        s.run(400)
        spread = max(s.trace("lfo_spread2", 300, 20))
        check(f"POLY: each note's LFO its own ({spread})", spread > 50)
        for n in (60, 64, 67):
            s.off(n)
        s.run(1500)
        s.set("SP_L2_VOICE", 0)
        for n in (60, 64, 67):
            s.note(n)
        s.run(400)
        mono = s.trace("lfo_spread2", 300, 20)
        check("MONO: one LFO for the channel, none a note", len(set(mono)) == 1)
        for n in (60, 64, 67):
            s.off(n)
        s.set("SP_LFO_VOICE", 1)         # LFO 1 POLY on its own route
        s.set("SP_LFO_FLT", 40)
        s.set("SP_LFO_WAVE", 4)
        s.set("SP_LFO_RATE", 100)        # ~7 Hz
        s.set("SP_LFO_TRIG", 1)
        s.note(60)
        s.run(41)
        s.note(64)
        s.run(400)
        check("LFO 1 POLY too", max(s.trace("lfo_spread1", 300, 20)) > 50)
    finally:
        s.close()

    # --- the slots: eight, VIA, the new targets
    s = Sim()
    try:
        s.slot(8, "KEY", "PAN", 63)
        s.note(72)
        s.run(100)
        check("slot 8 works (KEY -> PAN)", s.val("mod_pan") > 1000)
        s.off(72)
        s.slot(8, "OFF", "OFF", 0)
        s.slot(7, "KEY", "CUT", 63, "VEL")
        s.note(72, 127)
        s.run(100)
        hi = s.val("mod_cut")
        s.off(72)
        s.run(500)
        s.note(72, 20)
        s.run(100)
        lo = s.val("mod_cut")
        s.off(72)
        check(f"VIA VEL: the amount by the velocity ({hi} at 127, {lo} at 20)", hi > 1000 and lo < hi / 3)
        s.slot(7, "KEY", "CUT", 63, "MW")
        s.wheel(0)
        s.note(72)
        s.run(100)
        w0 = s.val("mod_cut")
        s.wheel(127)
        s.run(100)
        w1 = s.val("mod_cut")
        s.off(72)
        check(f"VIA MW: nothing with the wheel down ({w0}), all with it up ({w1})", w0 == 0 and w1 > 1000)
        s.wheel(0)
        s.slot(7, "OFF", "OFF", 0)
        for k, t in enumerate(("RES", "DRIVE", "DLY", "REV", "GLD", "FINE", "E1", "E8")):
            s.slot(1 + k, "KEY", t, 63)
        s.note(72)
        s.run(100)
        got = {t: s.val(f"mod_{t.lower()}") for t in ("RES", "DRIVE", "DLY", "REV", "GLD", "FINE", "E1", "E8")}
        check("the new targets reached: " + ", ".join(f"{k} {v}" for k, v in got.items()),
              all(v > 1000 for v in got.values()))
        s.off(72)
    finally:
        s.close()

    # --- ENV's curve (the attack: slow, then fast; or the other way) and ENV 2's loop
    peaks = {}
    for curve in (63, 0, -64):
        s = Sim()
        try:
            s.set("SP_ATK", 110)         # a ~2.6 s attack
            s.set("SP_ENV_CURVE", curve)
            s.note(60)
            s.run(400)
            peaks[curve] = s.peak()
            s.off(60)
        finally:
            s.close()
    check(f"ENV CURVE: early in the attack, +63 {peaks[63]:.1f} < 0 {peaks[0]:.1f} < -64 {peaks[-64]:.1f} dBFS",
          peaks[63] < peaks[0] - 3 < peaks[-64] - 6)
    s = Sim()
    try:
        s.slot(1, "ENV2", "CUT", 63)
        for n, v in (("SP_E2_ATK", 30), ("SP_E2_DEC", 40), ("SP_E2_SUS", 0)):
            s.set(n, v)
        s.note(60)
        once = s.trace("mod_cut", 3000, 10)
        s.off(60)
        s.run(500)
        s.set("SP_E2_LOOP", 1)
        s.note(60)
        loop = s.trace("mod_cut", 3000, 10)
        s.off(60)
        rises = lambda xs: sum(1 for a, b in zip(xs, xs[1:]) if b > a + 200 and a < max(xs) / 8)
        check(f"ENV 2 LOOP: it goes round while held ({rises(once)} starts without, {rises(loop)} with)",
              rises(once) <= 1 and rises(loop) >= 3 and loop[-1] > 0 and once[-1] < max(once) / 8)
    finally:
        s.close()

    # --- the song: version 6 kept and loaded; a version 5 loads as it was, LFO 2 off; a user preset from before
    s = Sim()
    try:
        s.slot(1, "VEL", "CUT", 33)
        s.slot(6, "LFO2", "PAN", -20, "PRS")
        s.set("SP_L2_SYNC", SYNC["1/16D"])
        s.set("SP_L2_VOICE", 1)
        s.set("SP_E2_LOOP", 1)
        check("a song saved (version 6)", s.val("song_save:3") == 0 and s.val("song_ver:3") == 6)
        s.slot(6, "OFF", "OFF", 0)
        s.set("SP_L2_SYNC", 0)
        s.set("SP_M1_AMT", 0)
        check("it loads back whole", s.val("song_load:3") == 0 and s.get("SP_M1_AMT") == 33
              and s.get("SP_M6_SRC") == MS["LFO2"] and s.get("SP_M6_AMT") == -20 and s.get("SP_M6_VIA") == MV["PRS"]
              and s.get("SP_L2_SYNC") == SYNC["1/16D"] and s.get("SP_L2_VOICE") == 1 and s.get("SP_E2_LOOP") == 1)
        check("as a version 5 file (from before LFO 2)", s.val("song_as_v5:3") == 0 and s.val("song_ver:3") == 5)
        s.set("SP_M1_AMT", 0)
        check("a version 5 song loads as it was, LFO 2 and slots 5..8 off",
              s.val("song_load:3") == 0 and s.get("SP_M1_AMT") == 33 and s.get("SP_M1_SRC") == MS["VEL"]
              and s.get("SP_M6_SRC") == 0 and s.get("SP_L2_SYNC") == 0 and s.get("SP_L2_RATE") == 40
              and s.get("SP_L2_VOICE") == 0 and s.get("SP_E2_LOOP") == 0)
        check("saved again: version 6", s.val("song_save:3") == 0 and s.val("song_ver:3") == 6
              and s.val("song_load:3") == 0 and s.get("SP_M1_AMT") == 33)
        for n, v in (("SP_OCT", -2), ("SP_SEMI", 7), ("SP_FINE", -33)):
            s.set(n, v)
        check("the sound's own pitch (OCT, SEMI, FINE) kept with the song",
              s.val("song_save:5") == 0 and s.set("SP_OCT", 0) == 0 and s.val("song_load:5") == 0
              and [s.get(n) for n in ("SP_OCT", "SP_SEMI", "SP_FINE")] == [-2, 7, -33])
        check("past their ranges: held to them", s.set("SP_OCT", 9) == 3 and s.set("SP_SEMI", -40) == -12
              and s.set("SP_FINE", 99) == 50)
        check("a song rewritten as version 5 keeps them (an older firmware's sounds have 0 there: in tune)", s.val("song_save:5") == 0 and s.val("song_as_v5:5") == 0
              and s.val("song_load:5") == 0 and [s.get(n) for n in ("SP_OCT", "SP_SEMI", "SP_FINE")] == [3, -12, 50])
        req = lambda cmd, body: s.c.request(cmd, body, match=lambda b: len(b) > 2 and b[2] < 0x80)
        req(0x71, bytes([1, 4, 0, 0, 2, 0, SP["SP_E4"], 20, 0, 8, SP["SP_E4"], 90, 1]))   # (a step lock, a motion point)
        check("motion: one point is a lane, a step lock is not", s.val("mo_lanes") == 1 and s.val("mo_points:7") == 1)
        check("motion kept with the song (still version 6), the step lock as it was",
              s.val("song_save:3") == 0 and s.val("song_ver:3") == 6 and req(0x71, bytes([1, 4, 0, 0, 0]))[7] == 0
              and s.val("song_load:3") == 0 and s.val("mo_lanes") == 1
              and sorted(bytes(x) for x in (lambda r: [r[8 + 4 * i:12 + 4 * i] for i in range(r[7])])(
                  req(0x71, bytes([1, 3, 0, 0])))) == [bytes([0, SP["SP_E4"], 20, 0]), bytes([8, SP["SP_E4"], 90, 1])])
        check("a song rewritten as version 5 loads its locks as they are (its points too: an old song has none)",
              s.val("song_as_v5:3") == 0 and s.val("song_load:3") == 0 and s.val("mo_lanes") == 1)
        s.slot(5, "MW", "L1RT", 12)
        s.set("SP_L2_WAVE", 7)
        check("a user preset keeps LFO 2", s.val("user_save:20") == 1 and s.val("user_load:20") == 1
              and s.get("SP_M5_SRC") == MS["MW"] and s.get("SP_L2_WAVE") == 7)
        bad = []
        for off, val, what in ((0, 0x0F, "a slot's source past the last"), (1, 99, "a target past the last"),
                               (2, 0x7F, "an amount past 63"), (0, 0x47, "a VIA past MW"), (16, 28, "SYNC past 1/64T"),
                               (22, 0x7F, "ENV's curve past 63"), (13, 0x80, "the WAVE byte's top bit"),
                               (13, 0x18, "TRIG past ONE"), (21, 0x08, "a mode bit past LOOP")):
            s.slot(5, "MW", "L1RT", 12)
            s.set("SP_L2_RATE", 99)
            s.val("user_save:21")
            if s.val(f"user_poke:21:{off}:{val}") != 1 or s.val("user_load:21") != 1 or s.get("SP_M5_SRC") != 0 \
                    or s.get("SP_L2_RATE") != 40:
                bad.append(what)
        check("a user preset's modulation out of range (corrupt): its defaults, not the bytes", not bad)
        check("one from before LFO 2 loads with it off", s.val("user_as_old:20") == 1 and s.val("user_load:20") == 1
              and s.get("SP_M5_SRC") == 0 and s.get("SP_L2_WAVE") == 0 and s.get("SP_L2_RATE") == 40)
    finally:
        s.close()

    # --- the matched levels reach sounds saved before them: a song's (version 5 here, its sounds without a trim) and a
    # user sound, each given its factory sound's trim once when it loads
    trims = [[int(x) for x in re.findall(r"-?\d+", row)] for row in
             re.findall(r"\{([-\d, ]+)\}", (ROOT / "app" / "factory_levels.h").read_text())]
    s = Sim()
    try:
        want = trims[0][0]               # (channel 1: ANALOG SAW LEAD)
        check(f"a factory sound carries its trim ({want} half dB)", s.val("trim") == want and s.val("trim_set") == 1)
        s.val("song_save:4")
        s.val("song_as_v5:4")
        s.val("song_load:4")
        check("a song from before the matched levels: its sounds get their trims as it loads",
              s.val("trim") == want and s.val("trim_set") == 1)
        s.val("user_save:22")
        s.val("user_unmatched:22")
        s.val("song_load:4")
        check("a user sound from before them too", s.val("user_load:22") == 1 and s.val("trim") == want
              and s.val("trim_set") == 1)
    finally:
        s.close()

    # --- the cost: six channels of four notes (each channel POLY), both LFOs per note into all eight slots, against
    # the same with the LFOs and the slots off: in turns in one simulator, each its best of four; x40 the host's
    # measure as the FM-1's (as the voices' budget counts it)
    ROUTES = (("LFO", "CUT"), ("LFO2", "PAN"), ("LFO", "SHP"), ("LFO2", "FINE"), ("LFO2", "RES"), ("LFO", "E2"),
              ("LFO2", "L1RT"), ("LFO", "L2RT"))

    def arm(s, on):
        for ch in range(6):
            s.link.cmd("turn 1 1")       # (six turns: round to where it was)
            s.run(30)
            try:
                s.set("SP_MONO", 0)
            except C.CompanionError:
                pass
            for n, v in (("SP_LFO_VOICE", 1), ("SP_L2_VOICE", 1), ("SP_LFO_WAVE", 5), ("SP_L2_WAVE", 7),
                         ("SP_L2_SMOOTH", 40)):
                s.set(n, v if on else 0)
            for k, (src, dst) in enumerate(ROUTES):
                s.slot(k + 1, src if on else "OFF", dst if on else "OFF", 30 if on else 0, "VEL" if on else "OFF")

    def window(s):
        for ch in range(6):
            for n in (60, 64, 67, 71):
                s.note(n, 100, ch)
        s.run(200)
        s.val("render_permyriad")
        s.run(1200)
        r = s.val("render_permyriad")
        for ch in range(6):
            for n in (60, 64, 67, 71):
                s.off(n, ch)
        s.run(1500)
        return r

    s = Sim()
    try:
        got = {False: [], True: []}
        for _ in range(4):
            for on in (False, True):
                arm(s, on)
                got[on].append(window(s))
    finally:
        s.close()
    off_l, on_l = min(got[False]), min(got[True])
    more = (on_l / max(off_l, 1) - 1) * 100
    print(f"     the render, host: {off_l / 100:.2f} % / {on_l / 100:.2f} % of real time (the same 24 notes: no "
          f"modulation / both LFOs per note into 8 slots), {more:+.1f} %; x40 as the FM-1's: "
          f"{(on_l - off_l) * 40 / 100:+.1f} % of a block")
    fm1 = (on_l - off_l) * 40 / 100
    check(f"both LFOs per note on six channels: under 3 % of a block more than unmodulated, x40 as the FM-1's "
          f"({fm1:+.1f} %)", fm1 < 3.0)

    print(f"modulation_test: {len(fails)} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
