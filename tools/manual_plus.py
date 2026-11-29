#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""The manual made for looking things up (tools/site_look.py runs it on the built manual page):

- "Find anything": a search box (titles, text, and the words people use for them: wobble, wider, record a knob ...),
  and the FM-1 drawn in 3D (the site's device.js, data-pick): tap a control for its card, its standard name first,
  then what it does in plain words, then something to try; a card's controls light on the drawing.
- each "press: A | B" line of the manual (its "I want to…" recipes) as the drawing lighting those controls in turn,
  with the screen ("screen: NAME", docs/img/quick) beside it.
The search and the cards' behaviour are assets/fm1-docs.js's; their look assets/fm1-docs.css's."""
import html as H
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "docs" / "img" / "quick"

# each control the drawing has (device.js's names): its standard name, what it does, a thing to try, where it is read
CARDS = {
    "MASTER": ("MASTER (volume)", "The overall output level.", "Turn it while a loop plays.", "the-screen"),
    "SELECT": ("SELECT (page / value)", "Turns through a button's pages; on HOME, the tempo. Held LFO + SELECT: the "
               "LFO's ADVANCED pages.", "Tap LFO, then turn SELECT.", "lfo-reference"),
    "PRESETS": ("PRESETS (patch select)", "The channel's sound: every engine's factory presets, your user sounds.",
                "Turn it while you hold a chord.", "instruments"),
    "ALGORITHM": ("ALGORITHM (channel)", "Which of the six channels the keys and knobs play.",
                  "Turn it, then play: each channel is its own instrument.", "instruments"),
    "KNOB1": ("KNOB 1 (parameter)", "The page's first value: on LFO its PRESET, on ENV the ATTACK, on EDIT the "
              "engine's first.", "Tap LFO, turn KNOB 1: VIBRATO, TREMOLO, WOBBLE …", "lfo-reference"),
    "KNOB2": ("KNOB 2 (parameter)", "The page's second value: on LFO its RATE.", "On LFO, turn it: faster, slower.",
              "lfo-reference"),
    "KNOB3": ("KNOB 3 (parameter)", "The page's third value: on LFO its DEPTH (how far it moves the sound).",
              "On LFO, turn it to 0 and back.", "lfo-reference"),
    "KNOB4": ("KNOB 4 (parameter)", "The page's fourth value: on LFO its DEST (what it moves: pitch, cutoff, amp, "
              "pan).", "On LFO, turn it: the same movement on another part of the sound.", "lfo-reference"),
    "FX": ("FX (effects)", "Drive, chorus, delay and reverb sends, the channel filter, the slicer, the insert; held: "
           "27 punch-in effects on the keys.", "Hold FX and press a key while a loop plays.", "punch-in-effects-fx-held"),
    "SEL": ("SEL (key, scale, chords)", "The song's root, its scale, chords from one key.",
            "Tap SEL, turn CHORD to TRIAD and play one key.", "keys-scales-and-chords"),
    "ENV": ("ENV (envelope, ADSR)", "How each note starts and ends: ATTACK, DECAY, SUSTAIN, RELEASE; ENV 2, a "
            "second envelope for the mod slots.", "A long ATK: a pad that swells in. A short REL: a pluck.", "pages"),
    "LFO": ("LFO (low-frequency oscillator)", "Moves the sound by itself: PRESET, RATE, DEPTH, DEST; tap again: its "
            "SHAPE (WAVE, SYNC, RETRIG, PHASE); then LFO 2. Held + SELECT: ADVANCED, the mod slots.",
            "Tap LFO, PRESET WOBBLE, hold a note, then tap LFO and turn PHASE.", "lfo-reference"),
    "EDIT": ("EDIT (oscillator, voice, pitch)", "The engine's own sound (EDIT 1, EDIT 2), the voices (VOICE: POLY, "
             "MONO, UNISON), the pitch (OCT, SEMI, FINE); held: erase notes.",
             "EDIT, VOICE: VCE UNI, then VOICE 2: DETUNE.", "make-it-wider-stereo-unison"),
    "GLO": ("GLO (global, mixer)", "The song's tempo, master effects, the drums' sends; held: the mixer (levels, "
            "mutes, solos).", "Hold GLO, turn KNOB 1-4: the channels' levels.", "pages"),
    "HOME": ("HOME", "Back to the main view (PLAY or LOOP). Held: SETTINGS.", "Hold it: the FM-1's settings.",
             "settings"),
    "SAVE": ("SAVE (songs, scenes, sounds)", "The song, its scenes and chain, your user sounds; held: scenes on the "
             "keys.", "Tap SAVE twice: the song saved.", "save-a-sound-i-made"),
    "ARP": ("ARP (arpeggiator)", "Plays held notes as a pattern; held: note repeat.", "Tap ARP, MODE UP, hold a chord.",
            "pages"),
    "SEQ": ("SEQ (sequencer)", "The pattern: bars, steps, notes; its last page MOTION, the recorded knob moves. "
            "Held: step entry; held + REC: MOTION RECORD.", "Hold SEQ, tap keys: steps.", "sequencer"),
    "PLAY STOP": ("PLAY (transport)", "Starts and stops the loop or song. SHIFT + PLAY: HOLD (latch).",
                  "Tap it with a loop recorded.", "the-buttons"),
    "REC": ("REC (record)", "Records what you play into the loop; with SEQ held: only knob moves (motion).",
            "Tap REC, play a few notes, REC again.", "record-a-filter-sweep-a-knob-s-movement"),
    "OCT-": ("OCT− (octave down, SHIFT, FINE)", "Moves the keys an octave down. Held: SHIFT, a second meaning for "
             "other buttons; held while a knob turns: FINE, a tenth of a step a detent.",
             "Hold it and turn CUT: the cutoff in Hz, finely.", "fine-tune-a-value"),
    "OCT+": ("OCT+ (octave up, SHIFT, FINE)", "Moves the keys an octave up. Held: SHIFT; held with a knob: FINE.",
             "Hold it and tap HOME.", "shift-combinations"),
    "KEYS": ("Keys (keyboard)", "Play notes, velocity and pressure sensed; in a layer, they do the layer's job.",
             "Press harder: louder, and on some sounds brighter.", "keys-scales-and-chords"),
    "SCREEN": ("Screen (display)", "Shows the page, its four knobs, and a graph of what they do.",
               "SHIFT + a page's button: its graph on or off.", "the-screen"),
}

# words people search with, and the words of the manual they mean
SYNONYMS = {
    "wobble": ["wobble", "lfo", "cutoff"], "vibrato": ["vibrato", "lfo", "pitch"], "tremolo": ["tremolo", "lfo", "amp"],
    "filter sweep": ["sweep", "motion", "cutoff"], "sweep": ["sweep", "motion", "cutoff"],
    "record knob": ["motion", "record"], "automation": ["motion"], "record a knob": ["motion"],
    "detune": ["detune", "dtn", "unison"], "stereo": ["sprd", "spread", "pan", "unison"], "wide": ["sprd", "unison"],
    "wider": ["sprd", "unison"], "unison": ["unison", "uni", "detune"], "transpose": ["semi", "oct", "trans"],
    "tune": ["fine", "semi", "oct", "tune"], "filter": ["cutoff", "cut", "res", "filter"], "cutoff": ["cutoff", "cut"],
    "resonance": ["res", "resonance"], "envelope": ["env", "adsr", "attack"], "adsr": ["adsr", "atk", "env"],
    "modulation": ["mod", "lfo", "slot"], "mod matrix": ["mod", "slot", "source"], "save": ["save", "user"],
    "preset": ["preset", "presets"], "lfo": ["lfo"], "pan": ["pan", "autopan"], "glide": ["glide", "portamento"],
    "portamento": ["glide"], "arpeggio": ["arp"], "chord": ["chord"], "scale": ["scale"], "tempo": ["bpm", "tempo"],
    "loop": ["loop", "rec"], "drums": ["drum", "kit"], "volume": ["amp", "level", "master"],
    "fine": ["fine", "tenth"], "fine tune": ["fine", "tenth"], "precise": ["fine", "tenth"], "exact": ["fine"],
    "zipper": ["zipper", "glide"], "steps": ["fine", "zipper"], "dotted": ["sync", "dotted"],
    "triplet": ["sync", "triplet"], "mono": ["mono", "leg", "prio"], "loud": ["loudness", "lufs", "level"], "quiet": ["loudness", "level"],
    "volume jump": ["loudness", "headphone"], "headphones": ["headphone", "safe"], "ears": ["headphone", "limiter"],
    "limiter": ["limiter", "ceiling"], "lufs": ["lufs", "loudness"], "too loud": ["headphone", "loudness"], "legato": ["leg", "legato"],
    "note priority": ["prio", "priority"], "priority": ["prio", "priority"], "retrigger": ["retrigger", "mono"],
    "note memory": ["prio", "memory"], "monophonic": ["mono", "leg"], "tweak": ["shape", "preset", "fine"], "shape": ["shape", "wave", "phase"],
}


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def steps_widget(press, screen, img_dir):
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import quick_start as Q
    s = {"press": [g.strip() for g in press.split("|")], "screen": screen or "PLAY_ANALOG"}
    dsteps = H.escape(json.dumps(Q.device_steps(s)), quote=True)
    items = "".join(f"<li><b>{H.escape(Q.label(g))}</b></li>" for g in s["press"])
    shot = s["screen"]
    for f in IMG.glob(shot + "-*"):
        shutil.copyfile(f, img_dir / f.name)
    pic = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="img/{shot}-dark.png">'
           f'<img src="img/{shot}-light.png" width="240" height="240" loading="lazy" '
           f'alt="The FM-1\'s screen after these steps"></picture>')
    return (f'<div class="nw-how"><div class="fm1-3d" data-mode="still" data-view="three" data-steps="{dsteps}" '
            f'data-interval="1900"></div><div class="nw-how-side"><ol class="qs-press" aria-label="What to press, in '
            f'order">{items}</ol><figure class="qs-shot">{pic}</figure></div></div>')


def manual_plus(html, f):
    img_dir = f.parent / "img"
    img_dir.mkdir(exist_ok=True)
    pat = re.compile(r"<p>press: (.*?)</p>\s*(?:<p>screen: ([A-Za-z0-9_-]+)</p>)?", re.S)
    html = pat.sub(lambda m: steps_widget(H.unescape(m.group(1)), m.group(2), img_dir), html)
    cards = {k: {"term": v[0], "plain": v[1], "try": v[2], "at": v[3]} for k, v in CARDS.items()}
    chips = "".join(f'<button type="button" class="nw-chip" data-part="{H.escape(k)}">{H.escape(v[0].split(" (")[0])}'
                    f'</button>' for k, v in CARDS.items())
    explore = (
        '<h2 id="find-anything">Find anything</h2>'
        '<div class="nw-find"><label class="nw-search"><span>Search the manual</span>'
        '<input type="search" id="nw-q" placeholder="lfo, wobble, record a knob, detune, wider …" autocomplete="off">'
        '</label><ol class="nw-hits" id="nw-hits" aria-live="polite"></ol></div>'
        '<div class="nw-explore"><div class="fm1-3d" data-mode="still" data-view="three" data-pick id="nw-pick" '
        'aria-label="The FM-1: tap a control for what it does"></div>'
        '<div class="nw-card" id="nw-card"><div class="kicker">Tap a control on the FM-1</div>'
        '<p>Or pick one below. Each card gives its standard name, what it does, and one thing to try.</p></div></div>'
        f'<div class="nw-chips">{chips}</div>'
        f'<script type="application/json" id="nw-cards">{json.dumps(cards)}</script>'
        f'<script type="application/json" id="nw-syn">{json.dumps(SYNONYMS)}</script>')
    i = html.find("<h2")
    if i >= 0:
        html = html[:i] + explore + html[i:]
    return html
