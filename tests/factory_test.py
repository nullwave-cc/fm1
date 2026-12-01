#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""The factory reset over the companion's files, as the installer page does it, against the host simulator: the
backup first (the songs, user presets and FM6 bank read as files), a wrong file refused, then the "factory-reset"
file written with its words: everything nullwave keeps erased and the FM-1 restarted, its files empty after. Run by
tests/run_tests.sh after ./build.sh --host.

    python3 tests/factory_test.py
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "base" / "tools"))
import fm1_companion as C  # noqa: E402

WORDS = b"nullwave factory reset"
fails = []


def check(what, ok):
    print(("  ok " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def main():
    host = ROOT / "app" / "build" / "host" / "nullwave_host"
    link = C.ServeLink(f"{host} --serve {host.parent}")   # (its files, midi_out.txt, beside it: not in the repository)
    try:
        link.run(1800)
        c = C.Client(link)
        files = c.files()
        names = [f["name"] for f in files]
        idx = {f["name"]: i for i, f in enumerate(files)}
        check("the files: songs, user presets, the FM6 bank, factory-reset",
              all(n in names for n in ("song-a", "song-h", "user-presets", "fm6-bank", "factory-reset")))
        # something kept: a sound in user slot 1 (the editor's preset, flags: play and keep)
        pre = struct.pack("<IBBBBB", 0x5250574E, 1, 0, 3, 0, 4) + b"KEEP".ljust(16, b"\0") + b"\0\0"
        c.write(idx["preset"], pre)
        # and one in slot 50 (of 64: 33..64 in the window above the app area, 15 a sector)
        pre50 = (struct.pack("<IBBBBB", 0x5250574E, 1, 0, 3 | 4, 49, 5) + b"FIFTY".ljust(16, b"\0") + b"\0\0"
                 + bytes([5]) + b"OCHRE")   # (flags bit 2: its pack follows, a length and the name)
        c.write(idx["preset"], pre50)
        at50 = 8192 + (49 - 32) // 15 * 4096 + (49 - 32) % 15 * 256
        files = c.files()
        check("user presets kept: user-presets is all 64 slots and their packs (six sectors, 24576 bytes)",
              files[idx["user-presets"]]["size"] == 24576)
        back = c.read(idx["user-presets"])
        check("the backup: user-presets read whole, slots 1 and 50 in it",
              len(back) == 24576 and back[:4] == b"PUWN" and back[at50:at50 + 4] == b"PUWN")
        check("slot 50 keeps its pack (OCHRE), slot 1 none",
              back[20480 + 49 * 16:20480 + 49 * 16 + 6] == b"OCHRE\0" and back[20480:20481] == b"\xff")
        check("the slots above the app area keep each sector's last 256 bytes erased",
              all(back[8192 + k * 4096 + 0xF00:8192 + (k + 1) * 4096] == b"\xff" * 256 for k in range(4)))
        try:
            c.write(idx["factory-reset"], b"PLEASE ERASE")
            check("other words are refused", False)
        except C.CompanionError:
            check("other words are refused", True)
        check("refused: nothing erased", c.files()[idx["user-presets"]]["size"] == 24576)
        c.write(idx["factory-reset"], WORDS)
        link.run(4000)                   # (the erase, a sector a frame, then the restart)
        c = C.Client(link)
        files = c.files()
        check("after: the user presets erased", files[idx["user-presets"]]["size"] == 0)
        check("after: no songs (A at most: a first start's new song, autosaved)",
              all(files[idx[f"song-{s}"]]["size"] == 0 for s in "bcdefgh"))
        # the backup put back: user-presets written whole, slots 1 and 50 as they were
        c.write(idx["user-presets"], back)
        files = c.files()
        check("restored from the backup: user-presets has its 24576 bytes again", files[idx["user-presets"]]["size"] == 24576)
        again = c.read(idx["user-presets"])
        check("restored: the same bytes as the backup", again == back)
        bad = bytearray(back)
        bad[at50 + 4] ^= 0xFF            # (slot 50's sound damaged: its engine past the last)
        bad[at50 + 4] = 0xEE
        c.write(idx["user-presets"], bytes(bad))
        again = c.read(idx["user-presets"])
        check("a damaged slot in a backup is left out (erased), the others restored",
              again[at50:at50 + 256] == b"\xff" * 256 and again[:4] == b"PUWN")
        try:
            c.write(idx["user-presets"], back[:8192])
            check("a user-presets file of another size is refused", False)
        except C.CompanionError:
            check("a user-presets file of another size is refused", True)
    finally:
        link.close()
    print(f"factory_test: {len(fails)} failed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
