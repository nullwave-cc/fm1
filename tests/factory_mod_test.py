#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""A factory sound comes with its own modulation, never the sound's before (host simulator): a preset file with mod
slots (as the editor sends one), then a factory sound with none (ANALOG SAW LEAD) picked as the editor picks one, and
through PRESETS on the FM-1 (the list's next sound): its slots are empty; then a factory sound with its own (SUPER
WOBBLE) and back: the first slot its, then empty again.

    python3 tests/factory_mod_test.py
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import loudness_test as L  # noqa: E402

M1_AMT, M2_AMT = 83, 86        # (synth.h SP_M1_AMT, SP_M2_AMT: the editor's ids; an empty slot: amount 0)
fails = []


def check(what, ok):
    print(("  ok " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def main():
    s = {"name": "MODDED", "engine": "PHYS", "params": {},
         "mods": [{"src": "LFO", "dst": "PAN", "amt": 50}, {"src": "RND", "dst": "CUT", "amt": 20}]}
    wob = [(e, i) for e, i, n in L.SL.presets() if L.NAMES[e] == "SUPER" and n == "WOBBLE"][0]
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "m.nwpr").write_bytes(L.preset_file(s, L.NAMES.index("PHYS")))
        load = [f"expect presetfile:{Path(d) / 'm.nwpr'} 0", "wait 200"]
        empty = [f"expect sp:{M1_AMT} 0", f"expect sp:{M2_AMT} 0"]
        lines = ["wait 1800"] + load + [f"expect sp:{M1_AMT} 50", f"expect sp:{M2_AMT} 20",
                 L.frame(0x73, [1, 2, 0, 0, 0, 0]), "wait 200"] + empty
        lines += load + ["tap SAVE", "wait 30", "turn SELECT -2", "wait 30", "expect page 49",   # (SAVE opens on SONG; PRESETS)
                         "turn K1 1", "wait 200"] + empty
        lines += [L.frame(0x73, [1, 2, 0, 0, wob[0], wob[1]]), "wait 200", f"expect sp:{M1_AMT} >0",
                  L.frame(0x73, [1, 2, 0, 0, 0, 0]), "wait 200"] + empty
        (Path(d) / "r.txt").write_text("\n".join(lines) + "\n")
        r = subprocess.run([str(L.HOST), str(Path(d) / "r.txt"), d], capture_output=True, text=True)
        for line in r.stdout.splitlines():
            if line.startswith(("  ok", "FAIL")):
                check(line.strip()[3:].strip() if line.startswith("  ok") else line[5:], line.startswith("  ok"))
    print(f"factory_mod_test: {len(fails)} failed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
