#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""The fm1 pages for nullwave.cc, as the site keeps them: four folders under fm1/ (installer, emulator, quick-start,
manual), each standing on its own, on the site's shared /style.css, /device.js and /assets/ (its logos, fonts and
screens; DESIGN.md), so nothing else of the site is touched. From the local build of the pages
(app/build/site: ./build.sh --release VERSION, then the site build, tools/site_look.py's look):

    python3 tools/publish_site.py VERSION OUT [--fw-url URL]
    python3 tools/publish_site.py --check DIR      (the release workflow: no private paths in a folder of built files)

writes OUT/fm1/installer/, OUT/fm1/emulator/, OUT/fm1/quick-start/ and OUT/fm1/manual/ (OUT the site's checkout, or
any folder to look at first). What each folder needs and the site has not got goes into it: the installer the
companion's scripts and the firmware it installs, the emulator its fonts and words, the manual and the quick start the
docs' own script and style. --fw-url: the installer loads nullwave's package from there (a release's asset) instead of
its own copy. The screens the pages show are the site's /assets/screens/ (docs/img/promo's, by name): the list of
the ones it needs is printed, to check against the site. Nothing is written outside OUT/fm1/<the four>."""
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILT = ROOT / "app" / "build" / "site"
PAGES = ("installer", "emulator", "quick-start", "manual")
SHARED = {"/fm1/assets/style.css": "/style.css", "/fm1/assets/device.js": "/device.js"}
LOGOS = ("mark", "wordmark", "lockup", "logotype")


TITLES = {"installer": "nullwave fm1 installer", "emulator": "nullwave fm1 emulator",
          "quick-start": "nullwave fm1 quick start", "manual": "nullwave fm1 manual"}
# what must never be in a published file: a build's private paths (a toolchain's __FILE__, a debug section)
LEAKS = re.compile(rb"/private/(?:tmp|var)/|/Users/|/Volumes/|/home/(?!web_user)[a-z]|/tmp/[A-Za-z0-9_.-]+-[0-9]+/")
BUILD_PATH = re.compile(rb"/(?:private/tmp|private/var|Users|Volumes|home/(?!web_user)[a-z][^/\x00]*)/[^\x00\s\"']*")


def scrub(path):
    """a built file another project made (fm1-reader's espeak.wasm keeps its build's path in __FILE__ strings): each such
    path rewritten in place, the same length (/build/./././...), so the file stays valid"""
    d = path.read_bytes()
    def same(m):
        n = len(m.group(0))
        s = b"/build" + b"/." * ((n - 6) // 2)
        return s + b"/" * (n - len(s))
    d2 = BUILD_PATH.sub(same, d)
    if d2 != d:
        path.write_bytes(d2)
        return True
    return False


def leaks(root):
    """the published files that still hold a private path (the check: none)"""
    bad = []
    for f in sorted(Path(root).rglob("*")):
        if f.is_file():
            m = LEAKS.search(f.read_bytes())
            if m:
                bad.append(f"{f.relative_to(root)}: {m.group(0).decode(errors='replace')}")
    return bad


# the installer as published: the credit line and the comments that name the projects it is built on out (the
# licence texts, the copyright lines and the code's own names, PORT_NAMES and LOADER_MARK, stay); its "recovering an
# FM-1 that won't start" points at the manual. fm1-base's installer.html itself is not changed: done here, each time
INSTALLER_SUBS = [
    (r"<b class=\"nb\">nullwave</b> is built on fm1-base and felucca-bsp, from Felucca by .*?<br>\s*", ""),
    (r"A firmware's installer page: Felucca's \(by way of X0X and FoMni-1\), English first\.",
     "A firmware's installer page, English first."),
    (r'href="https://github\.com/hugelton/felucca-bsp/tree/main/tools"', 'href="../manual/#installing-and-going-back-to-stock"'),
    (r'// "optimist", "sloop", "melodee", "loom-8" / "loom8", as tools/fm1ports\.py asks them too\.',
     "// the other firmwares' own names, as tools/fm1ports.py asks them too."),
    (r'e\.g\. "X0X 1\.1"', 'e.g. "NAME 1.1"'),
    (r"\(felucca-bsp chip/ota\.c ota_jl_enc\)", "(the chip's update protocol)"),
    (r"as felucca-bsp's tools/fm1_rescue\.py pins them", "as the rescue tool pins them"),
    (r"\(felucca-bsp tools/fm1_rescue\.py's STOCK\)", "(the rescue tool's STOCK)"),
    (r"\(felucca-bsp loader/ldr_core\.c, LDR_FAST_CHUNK\)", "(the update loader, LDR_FAST_CHUNK)"),
    (r"a package without a Felucca loader", "a package without such a loader"),
    (r"a firmware on felucca-bsp's chip/ota\.c", "a firmware on the chip's update protocol"),
    (r"\(felucca-bsp chip/ota\.c: a well-made writer", "(the chip's update protocol: a well-made writer"),
    (r", as felucca-bsp chip/ota\.c ota_crc16", ", as the chip's update protocol has it"),
    (r"brings a Felucca update loader", "brings its own update loader"),
    (r"any well-made writer, felucca-bsp chip/ota\.c\)", "any well-made writer)"),
]
NAMES_OK = ('const PORT_NAMES', 'const LOADER_MARK', 'Copyright (C)')   # (export const PORT_NAMES: the same)   # (lines whose names stay)


def installer_subs(html):
    for pat, rep in INSTALLER_SUBS:
        html = re.sub(pat, rep, html, flags=re.S)
    left = [l.strip()[:90] for l in html.split("\n")
            if re.search(r"(?i)felucca|sloop", l) and not any(k in l for k in NAMES_OK)]
    if left:
        sys.exit("publish_site: the installer still names them:\n" + "\n".join(left))
    return html


# The installer's wait for an FM-1 after an update (fm1-base web/fm1ota.js, inlined into the page): an FM-1 that comes
# back under a new USB identity (a serial number it did not have) is a new device to the computer, and some browsers
# list it only in a new MIDIAccess. Patched here, as published, until fm1-base has it: the wait asks the browser for its
# ports again every 5 s, waits 60 s, and says what to do. Each piece must match the count given, or the publish stops:
# the patch never silently stops applying when the code it targets changes upstream.
RECONNECT_MARK = "/* nw:reconnect */"
RECONNECT = [
    ("""  async waitFor(filter, ms) {
    const end = Date.now() + ms;
    while (Date.now() < end) {
      const dev = await this.find(filter);
      if (dev) return dev;
      await sleep(1000);
    }
    return null;
  }""", """  async waitFor(filter, ms) { """ + RECONNECT_MARK + """
    const end = Date.now() + ms;
    let fresh = Date.now() + 5000;
    while (Date.now() < end) {
      const dev = await this.find(filter);
      if (dev) return dev;
      await sleep(1000);
      if (Date.now() >= fresh) {             // (a device back under a new USB identity is a new device to the computer:
        fresh = Date.now() + 5000;            // some browsers list it only in a new MIDIAccess)
        await this.refresh();
      }
    }
    return null;
  }

  // the browser's MIDI ports asked again (the permission is already given: no prompt)
  async refresh() {
    try {
      if (typeof navigator !== "undefined" && navigator.requestMIDIAccess)
        this.access = await navigator.requestMIDIAccess({ sysex: true });
    } catch (_) { /* (the ports as they were) */ }
  }""", 1),
    (r"this\.waitFor\(\(id\) => !IS_OTA\(id\)([^)]*), 40000\)", r"this.waitFor((id) => !IS_OTA(id)\1, 60000)", 5),
    ('"the device did not come back: power-cycle it"',
     '"the FM-1 did not answer after the update. If its screen shows nullwave, it is installed: reload this page to '
     'check. Otherwise power-cycle it"', 5),
    ('noreturn: "The FM-1 did not come back. Power-cycle it."',
     'noreturn: "The FM-1 did not answer after the update. If its screen shows nullwave, it is installed: reload this '
     'page to check. Otherwise power-cycle it."', 1),
    ('noreturn: "El FM-1 no volvió. Apágalo y vuelve a encenderlo."',
     'noreturn: "El FM-1 no respondió tras la actualización. Si su pantalla muestra nullwave, está instalado: recarga '
     'esta página para comprobarlo. Si no, apágalo y vuelve a encenderlo."', 1),
]


def _patch(text, pieces, first=0):
    for i, (old, new, n) in enumerate(pieces, first):
        if i == 1:
            got = len(re.findall(old, text))
            text = re.sub(old, new, text)
        else:
            got = text.count(old)
            text = text.replace(old, new)
        if got != n:
            sys.exit(f"publish_site: the installer's reconnect patch, piece {i + 1}: found {got} time(s), not {n}. "
                     "fm1-base's web/fm1ota.js or installer.html changed: look at RECONNECT (tools/publish_site.py)")
    return text


def reconnect_js(js):
    """the reconnect patch's code (the first three pieces) on fm1ota.js's text, alone (tests/installer_reconnect_test.py)"""
    return _patch(js, RECONNECT[:3])


def installer_reconnect(html):
    """the reconnect patch on a page that has the installer's Updater (else the page as it is)"""
    if "class Updater" not in html:
        return html
    return _patch(html, RECONNECT)


def rewrite(html, page):
    html = re.sub(r"<title>[^<]*</title>", f"<title>{TITLES[page]}</title>", html, count=1)
    for a, b in SHARED.items():
        html = html.replace(a, b)
    for n in LOGOS:                      # (the site's own logos: /assets/NAME-THEME.svg)
        for t in ("dark", "light"):
            html = html.replace(f"/fm1/assets/{n}-{t}.svg", f"/assets/{n}-{t}.svg")
            html = html.replace(f"../assets/{n}-{t}.svg", f"/assets/{n}-{t}.svg")
    html = html.replace("/fm1/assets/fm1-docs.css", "fm1-docs.css").replace("/fm1/assets/fm1-docs.js", "fm1-docs.js")
    if page == "installer":              # (the companion's scripts beside it)
        html = html.replace('"../companion/', '"./companion/')
        html = installer_subs(installer_reconnect(html))
    if page == "emulator":
        html = html.replace("../fonts/", "./fonts/").replace("../words/", "./words/")
    return html


EMU = ROOT / "app" / "build" / "emu"
EMU_RUN = ("app.js", "app.wasm", "app_worklet.js", "worklet.js", "parts", "reader")   # (what the page loads)


def emulator_fresh(version):
    """the emulator built now from this tree (./build.sh --web --release VERSION), and its version checked: a page
    never ships an older build than the package beside it"""
    env = dict(os.environ, DYLD_FALLBACK_LIBRARY_PATH="/opt/homebrew/lib")
    r = subprocess.run(["./build.sh", "--web", "--release", version], cwd=ROOT, env=env, capture_output=True, text=True)
    if r.returncode:
        sys.exit("publish_site: the emulator's build failed:\n" + r.stdout[-2000:] + r.stderr[-2000:])
    wasm = (EMU / "app.wasm").read_bytes()
    if not re.search(rb"nullwave " + re.escape(version.encode()) + rb"(?![-.\w])", wasm):
        found = re.findall(rb"nullwave [0-9][-.\w]*", wasm)
        sys.exit(f"publish_site: the emulator says {found[:1]}, not nullwave {version}")


def busted(text, version, names):
    """each of names loaded with ?v=VERSION: a host's cache never serves an older copy after an update"""
    for n in names:
        text = re.sub(r'(["\'`])(' + re.escape(n) + r')\1', lambda m: f"{m.group(1)}{m.group(2)}?v={version}{m.group(1)}",
                      text)
    return text


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--check":   # (the release workflow: a folder of built files, no leaks)
        bad = leaks(Path(sys.argv[2]))
        print("\n".join(f"publish_site: private path in {b}" for b in bad) or "publish_site: no private paths")
        sys.exit(1 if bad else 0)
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    version, out = sys.argv[1], Path(sys.argv[2])
    fw_url = sys.argv[sys.argv.index("--fw-url") + 1] if "--fw-url" in sys.argv else ""
    pkg = f"nullwave-{version}.fwsc"
    if not (BUILT / "firmware" / pkg).exists():
        sys.exit(f"publish_site: {BUILT / 'firmware' / pkg} is not there: build the release and the site first")
    emulator_fresh(version)
    dest = out / "fm1"
    screens = set()
    for page in PAGES:
        src, dst = BUILT / page, dest / page
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".DS_Store"))
        for f in dst.rglob("*.html"):
            html = rewrite(f.read_text(encoding="utf-8"), page)
            up = "../" * (len(f.relative_to(dst).parts) - 1)   # (a page in a folder of its own: the manual's es/)
            if up:
                html = html.replace('"fm1-docs.css"', f'"{up}fm1-docs.css"').replace('"fm1-docs.js"', f'"{up}fm1-docs.js"')
            screens.update(re.findall(r'data-screens?="([^"]*)"', html))
            screens.update(m for s in re.findall(r'&quot;screen&quot;: &quot;([^&]*)&quot;', html) for m in [s])
            f.write_text(html, encoding="utf-8")
        if page in ("manual", "quick-start"):
            for f in dst.rglob("*.html"):        # (their pictures and the docs' files: ?v=VERSION)
                h = f.read_text(encoding="utf-8")
                h = re.sub(r'(?<=["\s,])((?:img/|\./img/)[^\s",?]+)', lambda m: m.group(1) + "?v=" + version, h)
                h = busted(h, version, ("fm1-docs.css", "fm1-docs.js", "../fm1-docs.css", "../fm1-docs.js"))
                f.write_text(h, encoding="utf-8")
            for n in ("fm1-docs.css", "fm1-docs.js"):
                shutil.copyfile(BUILT / "assets" / n, dst / n)
        if page == "emulator":
            for n in EMU_RUN:                # (this tree's build, not the site build's copy)
                (shutil.rmtree if (dst / n).is_dir() else lambda x: x.unlink(missing_ok=True))(dst / n)
                (shutil.copytree if (EMU / n).is_dir() else shutil.copyfile)(EMU / n, dst / n)
            idx = dst / "index.html"
            tok = version + "-" + hashlib.sha256((EMU / "app.wasm").read_bytes()).hexdigest()[:8]   # (by content too)
            h = idx.read_text(encoding="utf-8")   # (a visitor's saved FM-1 from an older version: forgotten, as a fresh
            reset = ('<script>try{if(localStorage.getItem("nullwave-emu-version")!=="' + version + '"){'   # install)
                     'localStorage.removeItem("nullwave-emu-store");localStorage.setItem("nullwave-emu-version","'
                     + version + '")}}catch(e){}</script>')
            if "nullwave-emu-version" not in h:
                h = re.sub(r"(<head[^>]*>)", r"\1" + reset.replace("\\", "\\\\"), h, count=1)
            idx.write_text(h, encoding="utf-8")
            idx.write_text(busted(idx.read_text(encoding="utf-8"), tok,
                                  ("app.wasm", "app_worklet.js", "worklet.js", "./app.js", "./reader/words.js",
                                   "./reader/tts.js")), encoding="utf-8")
            for f, names in ((dst / "app.js", ("./parts/parts.js", "./parts/midi.js", "./parts/port.js")),
                             (dst / "parts" / "port.js", ("./midi.js",)),
                             (dst / "reader" / "tts.js", ("tts_worker.js",)),
                             (dst / "reader" / "tts_worker.js", ("espeak.js",))):
                if f.exists():
                    f.write_text(busted(f.read_text(encoding="utf-8"), tok, names), encoding="utf-8")
            for d in ("guide", "assets", "o2", "web"):   # (the retired guide, vendored copies, a build's object,
                if (dst / d).exists():                    # an empty folder: none of them loaded by the emulator)
                    shutil.rmtree(dst / d)
            for d in ("fonts", "words"):
                if (BUILT / d).exists():
                    shutil.copytree(BUILT / d, dst / d, dirs_exist_ok=True)
        if page == "installer":
            shutil.copytree(BUILT / "companion", dst / "companion", dirs_exist_ok=True)
            shutil.copyfile(BUILT / "fm1ports.js", dst / "fm1ports.js")
            for f in [dst / "fm1ports.js", *(dst / "companion").glob("*.*")]:   # (their comments, as the page's)
                if f.suffix in (".js", ".html"):
                    f.write_text(installer_subs(f.read_text(encoding="utf-8")), encoding="utf-8")
            (dst / "firmware").mkdir(exist_ok=True)
            html = (dst / "index.html").read_text(encoding="utf-8")
            for fw in sorted(set(re.findall(r"(?:\.\./)?firmware/([A-Za-z0-9_.-]+\.fwsc)", html))):
                if fw == pkg and fw_url:
                    html = re.sub(r"(?:\.\./)?firmware/" + re.escape(fw), fw_url, html)
                elif (BUILT / "firmware" / fw).exists():
                    shutil.copyfile(BUILT / "firmware" / fw, dst / "firmware" / fw)
                    html = html.replace("../firmware/" + fw, "firmware/" + fw)
            if RECONNECT_MARK not in html:
                sys.exit("publish_site: the installer's reconnect patch is not in installer/index.html")
            sha = hashlib.sha256((dst / "firmware" / pkg).read_bytes()).hexdigest()[:12] if not fw_url else ""
            if sha:                              # (the package by its content: an update of the same version reloads)
                html = html.replace("firmware/" + pkg, f"firmware/{pkg}?v={sha}")
            (dst / "index.html").write_text(html, encoding="utf-8")
            for lic in (BUILT / "firmware").glob("*.txt"):   # (the packages' licences beside them: m-bootloader's MIT,
                shutil.copyfile(lic, dst / "firmware" / lic.name)   # the SDK's and the own stack's parts)
    for f in dest.rglob("*"):            # (another project's build paths out, then the check: none left)
        if f.is_file() and f.suffix in (".wasm", ".js") and scrub(f):
            print(f"publish_site: a build path rewritten in {f.relative_to(dest)}")
    bad = [b for page in PAGES for b in leaks(dest / page)]
    if bad:
        sys.exit("publish_site: private paths left:\n" + "\n".join(bad))
    names = sorted({n.strip() for s in screens for n in s.split(",") if n.strip() and not n.startswith("@")})
    print(f"publish_site: {', '.join(PAGES)} at {dest} ({version}{', the package from ' + fw_url if fw_url else ''})")
    print("publish_site: the site's /assets/screens/ needs: " + " ".join(names))


if __name__ == "__main__":
    main()
