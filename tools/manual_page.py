#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (C) 2026 nullwave contributors
"""The manual's pages (nullwave.cc/fm1/manual/, and /es/ in Spanish) from app/docs/MANUAL.md and MANUAL.es.md, made
to be looked at more than read: the FM-1 drawn in 3D (the site's device.js) lights what to press. tools/site_look.py
runs it first, then gives the pages the site's nav, footer and stylesheet.

    python3 tools/manual_page.py SITE_DIR VERSION

The Markdown (it reads well on GitHub and to a program as it is):
  ## Section                       a section; "<!-- model -->" under it: its tables' rows light the drawing beside them
                                   (the controls a row names), "<!-- faq -->": its ### are questions
  ## How do I… / ### Group /      the quick answers: each #### a card, its "press: A,B | C" line what to press in order
     #### Answer                   (device.js's names: A and B together, then C), "screen: NAME" what the screen shows
                                   after (the site's /assets/screens/), then a line or two
  > text                           detail: folded away on the page
The Spanish manual has the same sections and answers in the same order: they take the English one's anchors, so a
link works in both. Written beside the pages, for programs and AI agents: manual.md (the Markdown as it is),
howto.json (every answer: what to press, the screen, the words, both languages), llms.txt (what is where)."""
import html as H
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "app" / "docs"
SOURCES = {"en": DOCS / "MANUAL.md", "es": DOCS / "MANUAL.es.md"}
LIVE = "https://nullwave.cc/fm1/manual/"

# device.js's names (the site's DESIGN.md), and the ones a press dips
GROUPS = {"KEYS", "KNOBS", "MASTER", "SELECT", "PRESETS", "ALGORITHM", "KNOB1", "KNOB2", "KNOB3", "KNOB4", "OCT-",
          "OCT+", "SHIFT", "FX", "SEL", "ENV", "LFO", "EDIT", "GLO", "HOME", "SAVE", "ARP", "SEQ", "PLAY STOP", "PLAY",
          "STOP", "REC", "BUTTONS", "SCREEN"}
BUTTONS = {"FX", "SEL", "ENV", "LFO", "EDIT", "GLO", "HOME", "SAVE", "ARP", "SEQ", "PLAY STOP", "REC", "OCT-", "OCT+"}

T = {   # the page's own words
    "en": {
        "title": "Manual · nullwave fm1", "h1": "nullwave manual", "kicker": "Version",
        "desc": "The nullwave fm1 manual: quick answers shown on the FM-1, every button, page and setting.",
        "search": "Search the manual", "ph": "Search: lfo, wobble, mute, chord …", "short": "Search…", "close": "Close",
        "none": "Nothing yet: try another word (lfo, filter, record).",
        "lang": "Español", "langcode": "es", "other": "es/",
        "how_k": "Quick answers", "how_lead": "Pick a question: the FM-1 lights what to press, in order, and shows the "
        "screen you get.",
        "pick_k": "Explore", "pick_h": "Tap any control", "pick_lead": "Tap a button or knob on the drawing, or pick "
        "one below: what it is, what it does, one thing to try.",
        "pick_card": "Tap a control on the FM-1", "control": "Control", "try": "Try this:", "more": "Read more →",
        "ref_k": "Reference", "model_tip": "Point at a row: the FM-1 lights it.",
        "detail": "More detail", "top": "Top ↑", "press": "What to press, in order", "keys": "keys", "key": "a key",
        "contents": "Contents", "agents": "For programs and AI agents: this manual as {md}, every answer as {json}, "
        "and {llms}.", "skip": "Skip to content",
        "now": "Now showing", "screen_alt": "the screen",
    },
    "es": {
        "title": "Manual · nullwave fm1", "h1": "manual de nullwave", "kicker": "Versión",
        "desc": "El manual de nullwave fm1: respuestas rápidas mostradas en el FM-1, cada botón, página y ajuste.",
        "search": "Busca en el manual", "ph": "Busca: lfo, wobble, silenciar, acorde …", "short": "Buscar…", "close": "Cerrar",
        "none": "Nada todavía: prueba otra palabra (lfo, filtro, grabar).",
        "lang": "English", "langcode": "en", "other": "../#top",
        "how_k": "Respuestas rápidas", "how_lead": "Elige una pregunta: el FM-1 ilumina qué presionar, en orden, y "
        "muestra la pantalla que obtienes.",
        "pick_k": "Explora", "pick_h": "Toca cualquier control", "pick_lead": "Toca un botón o una perilla en el "
        "dibujo, o elige uno abajo: qué es, qué hace y algo para probar.",
        "pick_card": "Toca un control del FM-1", "control": "Control", "try": "Prueba:", "more": "Leer más →",
        "ref_k": "Referencia", "model_tip": "Señala una fila: el FM-1 la ilumina.",
        "detail": "Más detalle", "top": "Arriba ↑", "press": "Qué presionar, en orden", "keys": "teclas",
        "key": "una tecla", "contents": "Contenido", "agents": "Para programas y agentes de IA: este manual en {md}, "
        "cada respuesta en {json}, y {llms}.", "skip": "Saltar al contenido",
        "now": "Ahora", "screen_alt": "la pantalla",
    },
}

# each control the drawing has: its standard name, what it does, a thing to try, the section that has more
CARDS = {
    "MASTER": (("MASTER (volume)", "The overall output level.", "Turn it while a loop plays."),
               ("MASTER (volumen)", "El nivel de salida general.", "Gíralo mientras suena un loop."), "the-knobs"),
    "SELECT": (("SELECT (page / tempo)", "On the main screen, the tempo; on a page, its button's pages. LFO held + "
                "SELECT: the ADVANCED pages.", "Tap LFO, then turn SELECT."),
               ("SELECT (página / tempo)", "En la pantalla principal, el tempo; en una página, las páginas de su "
                "botón. LFO sostenido + SELECT: las páginas ADVANCED.", "Toca LFO y gira SELECT."), "the-knobs"),
    "PRESETS": (("PRESETS (sound)", "The channel's sound: every engine's presets, then yours.",
                 "Turn it while you hold a chord."),
                ("PRESETS (sonido)", "El sonido del canal: los presets de cada motor y luego los tuyos.",
                 "Gíralo mientras sostienes un acorde."), "pick-a-channel-and-its-sound"),
    "ALGORITHM": (("ALGORITHM (channel)", "Which of the six channels the keys and knobs play.",
                   "Turn it, then play: each channel is its own instrument."),
                  ("ALGORITHM (canal)", "Cuál de los seis canales tocan las teclas y perillas.",
                   "Gíralo y toca: cada canal es su propio instrumento."), "pick-a-channel-and-its-sound"),
    "KNOB1": (("KNOB 1", "The page's first value: on LFO its PRESET, on ENV the ATK.",
               "Tap LFO, turn KNOB 1: VIBRATO, TREMOLO, WOBBLE …"),
              ("KNOB 1", "El primer valor de la página: en LFO su PRESET, en ENV el ATK.",
               "Toca LFO, gira KNOB 1: VIBRATO, TREMOLO, WOBBLE …"), "pages"),
    "KNOB2": (("KNOB 2", "The page's second value: on LFO its RATE.", "On LFO, turn it: faster, slower."),
              ("KNOB 2", "El segundo valor de la página: en LFO su RATE.", "En LFO, gíralo: más rápido, más lento."),
              "pages"),
    "KNOB3": (("KNOB 3", "The page's third value: on LFO its DEPTH.", "On LFO, turn it to 0 and back."),
              ("KNOB 3", "El tercer valor de la página: en LFO su DEPTH.", "En LFO, llévalo a 0 y de vuelta."),
              "pages"),
    "KNOB4": (("KNOB 4", "The page's fourth value: on LFO its DEST, what it moves.",
               "On LFO, turn it: the same movement on another part of the sound."),
              ("KNOB 4", "El cuarto valor de la página: en LFO su DEST, lo que mueve.",
               "En LFO, gíralo: el mismo movimiento en otra parte del sonido."), "pages"),
    "FX": (("FX (effects)", "Drive, chorus, delay, reverb, the channel filter, the slicer, the insert. Held: 27 "
            "punch-in effects on the keys.", "Hold FX and press a key while a loop plays."),
           ("FX (efectos)", "Saturación, chorus, delay, reverb, el filtro del canal, el slicer, el insert. Sostenido: "
            "27 efectos en vivo en las teclas.", "Sostén FX y presiona una tecla mientras suena un loop."),
           "punch-in-effects"),
    "SEL": (("SEL (key, scale, chords)", "The song's root, its scale, chords from one key.",
             "Tap SEL, turn CHORD to TRIAD and play one key."),
            ("SEL (tonalidad, escala, acordes)", "La tónica de la canción, su escala, acordes con una tecla.",
             "Toca SEL, gira CHORD a TRIAD y toca una tecla."), "keys-scales-and-chords"),
    "ENV": (("ENV (envelope)", "How each note starts and ends: ATK, DEC, SUS, REL.",
             "A long ATK: a pad that swells in. A short REL: a pluck."),
            ("ENV (envolvente)", "Cómo empieza y termina cada nota: ATK, DEC, SUS, REL.",
             "Un ATK largo: un pad que crece. Un REL corto: un pluck."), "shape-how-notes-start-and-end"),
    "LFO": (("LFO (movement)", "Moves the sound by itself: PRESET, RATE, DEPTH, DEST. Tap again: its SHAPE.",
             "Tap LFO, PRESET WOBBLE, hold a note."),
            ("LFO (movimiento)", "Mueve el sonido por sí solo: PRESET, RATE, DEPTH, DEST. Toca otra vez: su SHAPE.",
             "Toca LFO, PRESET WOBBLE, sostén una nota."), "make-a-sound-move-an-lfo"),
    "EDIT": (("EDIT (the sound itself)", "The engine's own values, the voices (POLY, MONO, UNI), the pitch. Held: "
              "erase notes.", "EDIT, VOICE: VCE UNI, then VOICE 2: DETUNE."),
             ("EDIT (el sonido mismo)", "Los valores del motor, las voces (POLY, MONO, UNI), la afinación. "
              "Sostenido: borra notas.", "EDIT, VOICE: VCE UNI, luego VOICE 2: DETUNE."), "make-it-wider-stereo-unison"),
    "GLO": (("GLO (global, mix)", "The song's tempo and master effects. Held: the mixer (levels, mutes, solos).",
             "Hold GLO, turn KNOB 1–4: the channels' levels."),
            ("GLO (global, mezcla)", "El tempo y los efectos master de la canción. Sostenido: el mezclador "
             "(niveles, mutes, solos).", "Sostén GLO, gira KNOB 1–4: los niveles de los canales."),
            "mute-solo-and-mix"),
    "HOME": (("HOME", "Back to the main view. Held: SETTINGS.", "Hold it: the FM-1's settings."),
             ("HOME", "Vuelve a la vista principal. Sostenido: SETTINGS.", "Sostenlo: los ajustes del FM-1."),
             "settings"),
    "SAVE": (("SAVE (songs, scenes, sounds)", "The song, its scenes and order, your sounds. Held: scenes on the keys.",
              "Tap SAVE twice: the song saved."),
             ("SAVE (canciones, escenas, sonidos)", "La canción, sus escenas y su orden, tus sonidos. Sostenido: "
              "escenas en las teclas.", "Toca SAVE dos veces: canción guardada."), "launch-a-scene"),
    "ARP": (("ARP (arpeggiator)", "Plays held notes as a pattern. Held: note repeat.", "Tap ARP, MODE UP, hold a chord."),
            ("ARP (arpegiador)", "Toca las notas sostenidas como un patrón. Sostenido: repetición de notas.",
             "Toca ARP, MODE UP, sostén un acorde."), "arpeggiate-a-chord"),
    "SEQ": (("SEQ (sequencer)", "The pattern: bars, steps, notes, knob moves. Held: step entry.",
             "Hold SEQ, tap keys: steps."),
            ("SEQ (secuenciador)", "El patrón: compases, pasos, notas, movimientos de perillas. Sostenido: pasos.",
             "Sostén SEQ, toca teclas: pasos."), "enter-steps"),
    "PLAY STOP": (("PLAY (transport)", "Starts and stops the loop or song. SHIFT + PLAY: HOLD.",
                   "Tap it with a loop recorded."),
                  ("PLAY (transporte)", "Arranca y detiene el loop o la canción. SHIFT + PLAY: HOLD.",
                   "Tócalo con un loop grabado."), "record-a-loop"),
    "REC": (("REC (record)", "Records what you play into the loop. SEQ + REC: knob moves only.",
             "Tap REC, play a few notes, REC again."),
            ("REC (grabar)", "Graba en el loop lo que tocas. SEQ + REC: solo movimientos de perillas.",
             "Toca REC, toca unas notas, REC otra vez."), "record-a-loop"),
    "OCT-": (("OCT− (octave down, SHIFT)", "An octave down. Held: SHIFT. Held while a knob turns: FINE.",
              "Hold it and turn a knob: a tenth of a step."),
             ("OCT− (octava abajo, SHIFT)", "Una octava abajo. Sostenido: SHIFT. Sostenido al girar una perilla: "
              "FINE.", "Sostenlo y gira una perilla: un décimo de paso."), "fine-tune-a-value"),
    "OCT+": (("OCT+ (octave up, SHIFT)", "An octave up. Held: SHIFT, as OCT−.", "Hold it and tap HOME."),
             ("OCT+ (octava arriba, SHIFT)", "Una octava arriba. Sostenido: SHIFT, como OCT−.",
              "Sostenlo y toca HOME."), "shift-combinations"),
    "KEYS": (("Keys", "Play notes, velocity and pressure sensed. In a layer, they do the layer's job.",
              "Press harder: louder, and on some sounds brighter."),
             ("Teclas", "Tocan notas, con velocidad y presión. En una capa, hacen el trabajo de la capa.",
              "Presiona más fuerte: más volumen y, en algunos sonidos, más brillo."), "keys-scales-and-chords"),
    "SCREEN": (("Screen", "The page, its four knobs and a graph of what they do.",
                "SHIFT + a page's button: its graph on or off."),
               ("Pantalla", "La página, sus cuatro perillas y un gráfico de lo que hacen.",
                "SHIFT + el botón de una página: su gráfico sí o no."), "the-screen"),
}

# words people search with, and the words of the manual they mean (English and Spanish)
SYNONYMS = {
    "wobble": ["wobble", "lfo"], "vibrato": ["vibrato", "lfo"], "tremolo": ["tremolo", "lfo"],
    "sweep": ["sweep", "motion", "cut"], "record knob": ["motion"], "automation": ["motion"],
    "detune": ["detune", "unison"], "stereo": ["sprd", "unison"], "wide": ["sprd", "unison"], "wider": ["unison"],
    "transpose": ["semi", "oct", "transp"], "tune": ["fine", "semi", "oct"], "filter": ["cut", "res", "filter"],
    "cutoff": ["cut"], "resonance": ["res"], "envelope": ["env", "atk"], "adsr": ["atk", "env"],
    "modulation": ["mod", "lfo"], "save": ["save"], "volume": ["level", "master"], "mute": ["mute", "glo"],
    "solo": ["solo", "glo"], "tempo": ["tempo", "bpm"], "bpm": ["tempo"], "chord": ["chord"], "scale": ["scale"],
    "drums": ["drum", "kit"], "headphones": ["headphone", "hp safe"], "loud": ["loudness", "level"],
    "reset": ["reset", "factory"], "install": ["install"], "midi": ["midi"], "undo": ["undo"],
    # español
    "grabar": ["rec", "record"], "perilla": ["knob", "motion"], "silenciar": ["mute"], "acorde": ["chord"],
    "escala": ["scale"], "tonalidad": ["root", "sel"], "filtro": ["cut", "filter"], "envolvente": ["env"],
    "volumen": ["level", "master"], "guardar": ["save"], "escena": ["scene"], "cancion": ["song"],
    "canción": ["song"], "bateria": ["drum"], "batería": ["drum"], "deshacer": ["undo"], "audifonos": ["hp safe"],
    "audífonos": ["hp safe"], "afinar": ["fine", "semi"], "ancho": ["unison", "sprd"], "octava": ["oct"],
    "ajustes": ["settings"], "instalar": ["install"], "borrar": ["clear", "erase"],
}


def slug(t):
    t = re.sub(r"<[^>]+>|[`*]", "", t).lower().replace("…", "")
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "s"


def esc(t):
    return H.escape(t, quote=False)


def inline(t):
    t = esc(t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])", r"<em>\1</em>", t)
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', t)


def plain(t):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", t)).strip()


# --------------------------------------------------------------------------------------------- the Markdown ---
def parse(md):
    """-> {title, intro: [lines], sections: [{title, flags, lines, subs: [{title, lines, items: [...]}]}]}"""
    doc = {"title": "", "intro": [], "sections": []}
    sec = sub = item = None
    for ln in md.splitlines():
        if ln.startswith("# "):
            doc["title"] = ln[2:].strip()
            continue
        if ln.startswith("## "):
            sec = {"title": ln[3:].strip(), "flags": set(), "lines": [], "subs": []}
            doc["sections"].append(sec)
            sub = item = None
            continue
        if ln.startswith("### ") and sec:
            sub = {"title": ln[4:].strip(), "lines": [], "items": []}
            sec["subs"].append(sub)
            item = None
            continue
        if ln.startswith("#### ") and sub:
            item = {"title": ln[5:].strip(), "press": [], "screen": "", "lines": []}
            sub["items"].append(item)
            continue
        m = re.match(r"\s*<!--\s*(.*?)\s*-->\s*$", ln)
        if m and not sec:
            continue
        if m and sec and not sub:
            sec["flags"] |= set(m.group(1).split())
            continue
        if item is not None:
            if ln.startswith("press:"):
                item["press"] = [g.strip() for g in ln[6:].split("|") if g.strip()]
            elif ln.startswith("screen:"):
                item["screen"] = ln[7:].strip()
            else:
                item["lines"].append(ln)
        elif sub is not None:
            sub["lines"].append(ln)
        elif sec is not None:
            sec["lines"].append(ln)
        else:
            doc["intro"].append(ln)
    return doc


def blocks(lines, lang, model=False):
    """Markdown lines -> HTML: paragraphs, lists, tables (rows that light the drawing when model), > detail"""
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
            continue
        if ln.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append("<pre><code>" + esc("\n".join(lines[i + 1:j])) + "</code></pre>")
            i = j + 1
            continue
        if ln.startswith(">"):
            para = []
            while i < len(lines) and lines[i].startswith(">"):
                para.append(lines[i][1:].strip())
                i += 1
            out.append(f'<details class="mt-more"><summary>{T[lang]["detail"]}</summary><p>{inline(" ".join(para))}'
                       f"</p></details>")
            continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not set("".join(r)) <= set("-: ")]
            if model and len(head) > 3:      # (too wide beside the drawing: each row a block, its cells labelled)
                out.append('<div class="mt-rows">' + "".join(
                    f'<div class="mt-row"{lit(r)}><h4>{inline(r[0])}</h4><dl>' + "".join(
                        f"<dt>{inline(h)}</dt><dd>{inline(c)}</dd>" for h, c in zip(head[1:], r[1:]) if c and c != "—")
                    + "</dl></div>" for r in body) + "</div>")
                continue
            trs = []
            for r in body:
                attrs = lit(r) if model else ""
                trs.append(f"<tr{attrs}>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
            out.append('<div class="mt-table" tabindex="0" role="region" aria-label="'
                       + H.escape(", ".join(plain(inline(c)) for c in head if c)) + '"><table><thead><tr>'
                       + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>" + "".join(trs)
                       + "</tbody></table></div>")
            continue
        if re.match(r"(\d+\.|-) ", ln):
            ordered = ln[0].isdigit()
            items = []
            while i < len(lines) and (re.match(r"(\d+\.|-) ", lines[i]) or (lines[i].startswith("  ") and items)):
                if lines[i].startswith("  "):
                    items[-1] += " " + lines[i].strip()
                else:
                    items.append(re.sub(r"^(\d+\.|-) ", "", lines[i]))
                i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(t)}</li>" for t in items) + f"</{tag}>")
            continue
        para = [ln]
        while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"(#|\||```|>|\d+\. |- )", lines[i + 1]):
            i += 1
            para.append(lines[i])
        out.append(f"<p>{inline(' '.join(p.strip() for p in para))}</p>")
        i += 1
    return "\n".join(out)


def lit(row):
    """a table row's attributes for the drawing: the controls its first cell names (else its last)"""
    on = controls(row[0]) or controls(row[-1])
    if not on:
        return ""
    press = [c for c in on if c in BUTTONS]
    return f' tabindex="0" data-on="{",".join(on)}"' + (f' data-press="{press[-1]}"' if press else "")


def controls(text):
    """the drawing's names for the controls a table cell names, in order: SHIFT + GLO -> SHIFT,GLO"""
    t = re.sub(r"<[^>]+>|\*\*|`", "", text)
    found = []

    def add(n):
        if n not in found:
            found.append(n)
    pats = [(r"\bSHIFT\b", "SHIFT"), (r"\bOCT[−-]", "OCT-"), (r"\bOCT\+", "OCT+"),
            (r"\bKNOB 1[–-]4\b|\bK1[–-]K4\b", "KNOBS"), (r"\bKNOB ([1-4])\b|\bK([1-4])\b", "KNOB"),
            (r"\b(FX|SEL|ENV|LFO|EDIT|GLO|HOME|SAVE|ARP|SEQ|REC|SELECT|ALGORITHM|PRESETS|MASTER)\b", None),
            (r"\bPLAY\b", "PLAY STOP"),
            (r"\b[A-G][#♯]?[0-9]\b|\b[A-G]#|\bOP[1-6]\b|\bkeys?\b|\bteclas?\b|\bblack keys?\b|\bwhite key", "KEYS")]
    hits = []
    for p, name in pats:
        for m in re.finditer(p, t):
            if name == "KNOB":
                n = "KNOB" + (m.group(1) or m.group(2))
            elif name is None:
                n = m.group(1)
            else:
                n = name
            hits.append((m.start(), n))
    for _, n in sorted(hits):
        if n == "KNOBS":
            for k in ("KNOB1", "KNOB2", "KNOB3", "KNOB4"):
                add(k)
        elif n == "OCT-" and "SHIFT" in found:
            continue
        else:
            add(n)
    return found


# ----------------------------------------------------------------------------------------------- the answers ---
NAMES = {"OCT-": "OCT−", "PLAY STOP": "PLAY", "KNOB1": "KNOB 1", "KNOB2": "KNOB 2", "KNOB3": "KNOB 3",
         "KNOB4": "KNOB 4", "SCREEN": "SCREEN"}


def label(group, lang):
    parts = [p.strip() for p in group.split(",")]
    if parts == ["KEYS"]:
        return T[lang]["keys"]
    return " + ".join(T[lang]["key"] if p == "KEYS" else NAMES.get(p, p) for p in parts)


def device_steps(press, screen):
    """an answer's press line as device.js steps: each group lit, its last button pressed, the screen at the end"""
    out = []
    for k, g in enumerate(press):
        parts = [p.strip() for p in g.split(",")]
        st = {"on": ",".join(parts)}
        dip = [p for p in parts if p in BUTTONS]
        if dip:
            st["press"] = dip[-1]
        st["screen"] = (screen or "PLAY_MAIN") if k == len(press) - 1 else "PLAY_MAIN"
        out.append(st)
    return out


def card(item, ids, lang):
    steps = device_steps(item["press"], item["screen"])
    chips = "".join(f"<li><b>{esc(label(g, lang))}</b></li>" for g in item["press"])
    text = blocks(item["lines"], lang)
    return (f'<article class="mt-card" id="{ids}" data-steps="{H.escape(json.dumps(steps), quote=True)}" '
            f'data-search tabindex="0"><h4>{inline(item["title"])}<a class="mt-anchor" href="#{ids}" '
            f'aria-label="#">#</a></h4><ol class="mt-press" aria-label="{T[lang]["press"]}">{chips}</ol>{text}'
            f"</article>")


# -------------------------------------------------------------------------------------------------- the page ---
CSS = """
.mt-hero{padding:88px 0 48px}
.mt-hero h1{margin-bottom:8px}
.mt-lang{float:right;font:13px var(--mono);letter-spacing:.06em;color:var(--dim)}
.mt-lead p{color:var(--dim);font-size:clamp(17px,1.6vw,19px);max-width:36em;margin-top:16px}
.mt-lead ul{list-style:none;margin:24px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));
  gap:8px 32px;font-size:15px;color:var(--dim)}
.mt-lead li{padding-left:16px;position:relative}
.mt-lead li::before{content:"";position:absolute;left:0;top:.7em;width:6px;height:1px;background:var(--red)}
.mt-lead strong,.mt-sec strong{color:var(--fg);font-weight:500}
/* the bar under the site's nav, always there: the contents (the section you're in) and the search */
.mt-bar{position:sticky;top:64px;z-index:9;background:color-mix(in srgb,var(--bg) 92%,transparent);
  backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
.mt-bar-in{display:flex;align-items:center;gap:16px;height:56px}
.mt-tocbtn{display:inline-flex;align-items:center;gap:10px;min-width:0;max-width:40%;height:38px;padding:0 14px;
  border:1px solid var(--edge);border-radius:999px;background:none;color:var(--text);font:400 14px var(--sans);cursor:pointer}
.mt-tocbtn:hover,.mt-tocbtn[aria-expanded="true"]{border-color:var(--fg);color:var(--fg)}
.mt-tocbtn .k{font:11px var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--faint);flex:none}
.mt-tocbtn .here{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.mt-tocbtn svg{flex:none;width:10px;height:10px;stroke:currentColor;fill:none}
.mt-search{position:relative;flex:1;min-width:0;max-width:520px}
.mt-search input{width:100%;height:38px;padding:0 36px 0 16px;border:1px solid var(--edge);border-radius:999px;background:none;
  color:var(--fg);font:400 15px var(--sans)}
.mt-search input:focus{outline:none;border-color:var(--fg)}
.mt-search kbd{position:absolute;right:12px;top:50%;transform:translateY(-50%);font:11px var(--mono);color:var(--faint);
  border:1px solid var(--edge);border-radius:4px;padding:0 5px;pointer-events:none}
.mt-search input:focus+kbd,.mt-search input:not(:placeholder-shown)+kbd{display:none}
.mt-lang{margin-left:auto;flex:none;font:13px var(--mono);letter-spacing:.06em;color:var(--dim)}
.mt-hits{position:absolute;left:0;right:0;top:46px;list-style:none;margin:0;padding:4px 16px;max-height:min(60vh,520px);
  overflow:auto;background:var(--bg);border:1px solid var(--edge);border-radius:16px;overscroll-behavior:contain}
.mt-hits:empty{display:none}
.mt-hits[hidden]{display:none}
.mt-hits li{padding:12px 0;border-bottom:1px solid var(--line)}
.mt-hits li:last-child{border-bottom:0}
.mt-hits a{color:var(--fg);background:none!important}
.mt-hits a[aria-selected="true"]{color:var(--red)}
.mt-hits span{display:block;font-size:13px;color:var(--dim);margin-top:2px}
.mt-sheet{position:fixed;inset:128px auto auto max(32px,calc(50vw - 528px));margin:0;width:min(380px,calc(100vw - 64px));
  max-height:calc(100vh - 152px);padding:12px 20px 20px;background:var(--bg);color:var(--text);border:1px solid var(--edge);
  border-radius:16px;overflow:auto;overscroll-behavior:contain}
.mt-sheet::backdrop{background:color-mix(in srgb,var(--bg) 40%,transparent)}
.mt-sheet .top{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px}
.mt-sheet .top .kicker{margin:0}
.mt-sheet .close{background:none;border:0;color:var(--dim);font:13px var(--mono);cursor:pointer;padding:8px 0}
.mt-sheet ol{list-style:none;margin:0;padding:0}
.mt-sheet a{display:block;padding:7px 0 7px 14px;border-left:1px solid var(--line);color:var(--dim);font-size:15px;line-height:1.35;
  background:none!important}
.mt-sheet a:hover{color:var(--fg)}
.mt-sheet a[aria-current="true"]{color:var(--fg);border-left-color:var(--red)}
.mt-sheet ol ol a{padding-left:28px;font-size:14px}
[id]{scroll-margin-top:136px}
.mt-toc{display:flex;flex-wrap:wrap;gap:8px;margin:32px 0 0;padding:0;list-style:none}
.mt-toc a{display:inline-flex;align-items:center;min-height:34px;padding:0 14px;border:1px solid var(--edge);border-radius:999px;
  font-size:14px;color:var(--text);background:none!important}
.mt-toc a:hover{border-color:var(--fg);color:var(--fg)}
.mt-sec{padding:88px 0;border-top:1px solid var(--line)}
.mt-sec>.wrap>h2{margin-bottom:12px}
.mt-sec>.wrap>.mt-intro>p,.mt-sec .mt-body>p{max-width:40em;margin:0 0 16px}
.mt-sec h3{margin:56px 0 16px;font-size:22px}
.mt-sec .mt-sublead{color:var(--dim);margin:-8px 0 16px}
.mt-sec code{font:.86em var(--mono);color:var(--fg);border:1px solid var(--edge);border-radius:4px;padding:0 4px}
.mt-sec ul,.mt-sec ol:not(.mt-press){margin:0 0 18px;padding-left:1.2em;color:var(--dim)}
.mt-sec li{margin:6px 0}
.mt-sec li::marker{color:var(--faint)}
.mt-anchor{margin-left:8px;color:var(--faint);opacity:0;font-size:.8em;background:none!important}
:is(h2,h3,h4):hover>.mt-anchor,.mt-anchor:focus{opacity:1}
/* the quick answers: the drawing on one side, the answers beside it, the one in view (or tapped) played on it */
.mt-groups{display:flex;flex-wrap:wrap;gap:8px;margin:28px 0 8px;padding:0;list-style:none}
.mt-groups a{font:12px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--dim);border:1px solid var(--edge);
  border-radius:999px;padding:6px 12px;background:none!important}
.mt-groups a:hover{color:var(--fg);border-color:var(--fg)}
.mt-split{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr);gap:56px;align-items:start;margin-top:40px}
.mt-stage{position:sticky;top:144px}
.mt-stage .fm1-3d{aspect-ratio:4/3}
.mt-now{min-height:22px;margin-top:6px;text-align:center;font:12px var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--faint)}
.mt-now b{color:var(--fg);font-weight:400}
.mt-list h3:first-child{margin-top:0}
.mt-card{position:relative;padding:20px 0 20px 24px;border-left:1px solid var(--line);cursor:pointer;transition:border-color .4s}
.mt-card h4{font-size:18px;font-weight:500;line-height:1.3;color:var(--text);transition:color .3s}
.mt-card p{margin:8px 0 0;font-size:15px;max-width:34em}
.mt-card.on{border-left-color:var(--red)}
.mt-card.on h4{color:var(--fg)}
.mt-card:focus-visible{outline:2px solid var(--red);outline-offset:4px}
.mt-press{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:10px 0 0;padding:0;list-style:none;
  font:12px var(--mono);letter-spacing:.04em;color:var(--dim)}
.mt-press li{display:inline-flex;align-items:center;gap:6px}
.mt-press li+li::before{content:"→";color:var(--faint)}
.mt-press b{font-weight:400;color:var(--text);border:1px solid var(--edge);border-radius:6px;padding:2px 7px;transition:color .3s,border-color .3s}
.mt-press li[aria-current] b{color:var(--fg);border-color:var(--red)}
/* explore: tap a control */
.mt-explore{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:48px;align-items:center;margin-top:32px}
.mt-explore .fm1-3d{aspect-ratio:3/2}
.mt-pcard{border-left:1px solid var(--red);padding:4px 0 4px 24px;min-height:180px}
.mt-pcard h3{margin:0 0 8px}
.mt-pcard p{margin:0 0 10px}
.mt-pcard .try b{color:var(--fg);font-weight:500}
.mt-chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:28px}
.mt-chips button{font:12px var(--mono);letter-spacing:.04em;color:var(--dim);background:none;border:1px solid var(--edge);
  border-radius:6px;padding:4px 9px;cursor:pointer}
.mt-chips button:hover,.mt-chips button[aria-pressed="true"]{color:var(--fg);border-color:var(--red)}
/* the reference: tables (rows that light the drawing), detail folded away */
.mt-table{overflow-x:auto;margin:12px 0 28px;border-top:1px solid var(--edge)}
.mt-table table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.5}
.mt-table th,.mt-table td{text-align:left;vertical-align:top;padding:10px 16px 10px 0;border-bottom:1px solid var(--edge)}
.mt-table th{font:12px var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--faint);font-weight:400}
.mt-table td{color:var(--dim)}
.mt-table td:first-child{color:var(--fg);white-space:nowrap}
.mt-table tr[data-on]{cursor:pointer;transition:background .2s}
.mt-table tr[data-on] td:first-child{box-shadow:inset 1px 0 0 transparent;padding-left:12px;transition:box-shadow .3s}
.mt-table tr[data-on].on td:first-child{box-shadow:inset 2px 0 0 var(--red)}
.mt-table tr[data-on]:focus-visible{outline:2px solid var(--red);outline-offset:-2px}
.mt-ref{grid-template-columns:minmax(0,1fr) minmax(0,1.25fr)}
.mt-rows{border-top:1px solid var(--edge);margin:12px 0 28px}
.mt-row{padding:14px 0 14px 14px;border-bottom:1px solid var(--edge);box-shadow:inset 1px 0 0 transparent;transition:box-shadow .3s}
.mt-row[data-on]{cursor:pointer}
.mt-row.on{box-shadow:inset 2px 0 0 var(--red)}
.mt-row:focus-visible{outline:2px solid var(--red);outline-offset:-2px}
.mt-row h4{font-size:17px;font-weight:500;color:var(--fg);margin-bottom:6px}
.mt-row dl{display:grid;grid-template-columns:max-content 1fr;gap:4px 16px;font-size:14px;line-height:1.5}
.mt-row dt{font:11px var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--faint);padding-top:3px}
.mt-row dd{color:var(--dim)}
.mt-tip{font:12px var(--mono);letter-spacing:.06em;color:var(--faint);margin:0 0 8px}
.mt-more{margin:0 0 28px;border-left:1px solid var(--edge);padding-left:16px}
.mt-more summary{cursor:pointer;font:12px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--faint);list-style:none}
.mt-more summary::-webkit-details-marker{display:none}
.mt-more summary::before{content:"+ ";color:var(--red)}
.mt-more[open] summary::before{content:"− "}
.mt-more p{margin:10px 0 0;font-size:15px;max-width:44em}
.mt-faq{border-top:1px solid var(--edge);margin-top:24px}
.mt-q{border-bottom:1px solid var(--edge)}
.mt-q summary{cursor:pointer;list-style:none;padding:16px 0;font-size:18px;font-weight:500;color:var(--text);display:flex;justify-content:space-between;gap:16px}
.mt-q summary::-webkit-details-marker{display:none}
.mt-q summary::after{content:"+";font:16px var(--mono);color:var(--red)}
.mt-q[open] summary::after{content:"−"}
.mt-q[open] summary{color:var(--fg)}
.mt-q>div{padding:0 0 16px}
.mt-q p{margin:0 0 10px;max-width:44em}
.mt-pn{display:flex;justify-content:flex-end;margin-top:40px;font-size:14px}
.mt-agents{padding:40px 0 72px;border-top:1px solid var(--line);font-size:14px}
.mt-agents p{max-width:none}
.mt-agents code{font:.9em var(--mono)}
@media(max-width:860px){
  .mt-hero{padding:48px 0 32px}
  .mt-sec{padding:56px 0}
  .mt-split,.mt-explore{grid-template-columns:1fr;gap:16px}
  .mt-split>.mt-stage{top:120px;z-index:2;background:var(--bg);padding-bottom:4px;border-bottom:1px solid var(--line)}
  .mt-split>.mt-stage .fm1-3d{aspect-ratio:16/9;max-height:30vh;margin:0 auto}
  .mt-pcard{min-height:0}
  .mt-table td:first-child{white-space:normal}
  .mt-bar-in{gap:8px;height:52px;padding:0 16px}
  .mt-tocbtn{max-width:none;flex:none;padding:0 12px}
  .mt-tocbtn .here{display:none}
  .mt-search kbd{display:none}
  .mt-lang{font-size:12px}
  .mt-hits{position:fixed;left:8px;right:8px;top:124px;max-height:calc(100vh - 140px)}
  .mt-sheet{inset:auto 0 0 0;width:100%;max-width:none;max-height:80vh;border-radius:16px 16px 0 0;border-width:1px 0 0;
    padding:12px 20px calc(20px + env(safe-area-inset-bottom))}
  .mt-sheet a{padding-top:10px;padding-bottom:10px}
  [id]{scroll-margin-top:124px}
  .mt-how .mt-card{scroll-margin-top:calc(150px + min(30vh,56vw))}   /* (below the bar and the drawing above them) */
}
"""


def section_html(sec, sid, lang, k, ids):
    """one ## section; ids: the anchors its answers and questions take (the English manual's)"""
    flags, t = sec["flags"], T[lang]
    has_how = any(it["press"] for s in sec["subs"] for it in s["items"])
    title = inline(sec["title"])
    head = f'<h2 id="{sid}" data-search>{title}<a class="mt-anchor" href="#{sid}" aria-label="#">#</a></h2>'
    if has_how:
        groups = "".join(f'<li><a href="#{ids["subs"][j]}">{esc(s["title"])}</a></li>' for j, s in enumerate(sec["subs"]))
        body = []
        for j, s in enumerate(sec["subs"]):
            cards = "".join(card(it, ids["items"][j][n], lang) for n, it in enumerate(s["items"]))
            body.append(f'<div class="mt-split" id="{ids["subs"][j]}"><div class="mt-stage"><div class="fm1-3d" '
                        f'data-mode="still" data-view="three" data-screen="PLAY_MAIN"></div><p class="mt-now" '
                        f'aria-live="polite"></p></div><div class="mt-list"><h3>{inline(s["title"])}</h3>{cards}'
                        f"</div></div>")
        return (f'<section class="mt-sec mt-how" id="sec-{sid}"><div class="wrap"><div class="kicker"><b>●</b> '
                f'{t["how_k"]}</div>{head}<p class="lead">{t["how_lead"]}</p><ul class="mt-groups">{groups}</ul>'
                + "".join(body) + "</div></section>")
    intro = blocks(sec["lines"], lang, "model" in flags)
    subs = []
    for j, s in enumerate(sec["subs"]):
        sub_id = ids["subs"][j]
        if "faq" in flags:
            subs.append(f'<details class="mt-q" id="{sub_id}" data-search><summary><span>{inline(s["title"])}</span></summary>'
                        f'<div>{blocks(s["lines"], lang)}</div></details>')
        else:
            subs.append(f'<h3 id="{sub_id}" data-search>{inline(s["title"])}<a class="mt-anchor" href="#{sub_id}" '
                        f'aria-label="#">#</a></h3>{blocks(s["lines"], lang, "model" in flags)}')
    inner = intro + ("<div class=\"mt-faq\">" + "".join(subs) + "</div>" if "faq" in flags else "".join(subs))
    if "model" in flags:
        inner = (f'<div class="mt-split mt-ref"><div class="mt-stage"><div class="fm1-3d" data-mode="still" '
                 f'data-view="three" data-screen="PLAY_MAIN"></div><p class="mt-now" aria-live="polite"></p></div>'
                 f'<div class="mt-body"><p class="mt-tip">{t["model_tip"]}</p>{inner}</div></div>')
    else:
        inner = f'<div class="mt-intro">{inner}</div>'
    return (f'<section class="mt-sec" id="sec-{sid}"><div class="wrap">{head}{inner}'
            f'<nav class="mt-pn"><a href="#top">{t["top"]}</a></nav></div></section>')


def explore(lang):
    t = T[lang]
    i = 0 if lang == "en" else 1
    cards = {k: {"term": v[i][0], "plain": v[i][1], "try": v[i][2], "at": v[2]} for k, v in CARDS.items()}
    chips = "".join(f'<button type="button" data-part="{H.escape(k)}" aria-pressed="false">'
                    f'{esc(v[i][0].split(" (")[0])}</button>' for k, v in CARDS.items())
    return (f'<section class="mt-sec" id="sec-explore"><div class="wrap"><div class="kicker"><b>●</b> {t["pick_k"]}'
            f'</div><h2 id="explore">{t["pick_h"]}</h2><p class="lead">{t["pick_lead"]}</p>'
            f'<div class="mt-explore"><div class="fm1-3d" data-mode="still" data-view="three" data-pick '
            f'data-screen="PLAY_MAIN" id="mt-pick"></div><div class="mt-pcard" id="mt-pcard" aria-live="polite">'
            f'<div class="kicker">{t["control"]}</div><h3>{t["pick_card"]}</h3></div></div>'
            f'<div class="mt-chips">{chips}</div>'
            f'<script type="application/json" id="mt-cards">{json.dumps(cards, ensure_ascii=False)}</script>'
            f"</div></section>")


def anchors(doc):
    """the anchors of a manual's sections, groups and answers (its own titles)"""
    out, seen = [], {"top", "content", "explore"}

    def one(t):                          # (each once on the page: a second "Scenes and songs" is scenes-and-songs-2)
        a = b = slug(t)
        n = 2
        while b in seen:
            b, n = f"{a}-{n}", n + 1
        seen.add(b)
        return b
    for s in doc["sections"]:
        out.append({"id": one(s["title"]), "subs": [], "items": []})
    for k, s in enumerate(doc["sections"]):
        out[k]["subs"] = [one(x["title"]) for x in s["subs"]]
        out[k]["items"] = [[one(it["title"]) for it in x["items"]] for x in s["subs"]]
    return out


def page(doc, lang, version, ids):
    t = T[lang]
    intro = blocks(doc["intro"], lang)
    toc = "".join(f'<li><a href="#{ids[k]["id"]}">{esc(re.sub(r"[*`◆]", "", s["title"]).strip())}</a></li>'
                  for k, s in enumerate(doc["sections"]))
    sheet = ""                           # (the contents: each section, its groups or parts under it)
    for k, s in enumerate(doc["sections"]):
        name = esc(re.sub(r"[*`◆]", "", s["title"]).strip())
        subs = "" if "faq" in s["flags"] else "".join(
            f'<li><a href="#{ids[k]["subs"][j]}">{esc(re.sub(r"[*`◆]", "", x["title"]).strip())}</a></li>'
            for j, x in enumerate(s["subs"]))
        sheet += f'<li><a href="#{ids[k]["id"]}">{name}</a>' + (f"<ol>{subs}</ol>" if subs else "") + "</li>"
        if k == 0:
            sheet += f'<li><a href="#explore">{esc(t["pick_h"])}</a></li>'
    secs = []
    for k, s in enumerate(doc["sections"]):
        secs.append(section_html(s, ids[k]["id"], lang, k, ids[k]))
        if k == 0:
            secs.append(explore(lang))
    alt_en, alt_es = LIVE, LIVE + "es/"
    md = "manual.md"
    agents = t["agents"].format(md=f'<a href="{md}"><code>manual.md</code></a>',
                                json=f'<a href="{"" if lang == "en" else "../"}howto.json"><code>howto.json</code></a>',
                                llms=f'<a href="{"" if lang == "en" else "../"}llms.txt"><code>llms.txt</code></a>')
    syn = json.dumps(SYNONYMS, ensure_ascii=False)
    words = json.dumps({"none": t["none"], "now": t["now"]}, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t["title"]}</title>
<meta name="description" content="{H.escape(t["desc"])}">
<meta name="color-scheme" content="dark light">
<link rel="alternate" hreflang="en" href="{alt_en}">
<link rel="alternate" hreflang="es" href="{alt_es}">
<link rel="alternate" type="text/markdown" href="{md}" title="The manual as Markdown">
<style>{CSS}</style>
</head>
<body>
<a class="skip" href="#content">{t["skip"]}</a>
<main id="content" class="mt" data-manual="{lang}">
<div class="mt-bar"><div class="wrap mt-bar-in">
<button type="button" class="mt-tocbtn" aria-haspopup="dialog" aria-expanded="false" aria-controls="mt-sheet"><span class="k">{t["contents"]}</span><span class="here" aria-live="polite"></span><svg viewBox="0 0 10 10" aria-hidden="true"><path d="M1 3l4 4 4-4"/></svg></button>
<div class="mt-search" role="search"><input type="search" id="mt-q" placeholder="{H.escape(t["ph"])}" data-short="{t["short"]}" aria-label="{t["search"]}" autocomplete="off" enterkeyhint="search"><kbd>/</kbd>
<ol class="mt-hits" id="mt-hits" aria-live="polite"></ol></div>
<a class="mt-lang" href="{t["other"]}" hreflang="{t["langcode"]}" lang="{t["langcode"]}">{t["lang"]}</a>
</div></div>
<dialog class="mt-sheet" id="mt-sheet" aria-label="{t["contents"]}"><div class="top"><div class="kicker">{t["contents"]}</div><button type="button" class="close">{t["close"]}</button></div><nav><ol>{sheet}</ol></nav></dialog>
<header class="wrap mt-hero" id="top">
<div class="kicker"><b>●</b> {t["kicker"]} {esc(version)}</div>
<h1>{esc(t["h1"])}</h1>
<div class="mt-lead">{intro}</div>
<ul class="mt-toc" aria-label="{t["contents"]}">{toc}</ul>
</header>
{"".join(secs)}
<div class="wrap mt-agents"><p>{agents}</p></div>
</main>
<script type="application/json" id="mt-syn">{syn}</script>
<script type="application/json" id="mt-words">{words}</script>
</body>
</html>
"""


# --------------------------------------------------------------------------------------- for programs, agents ---
def howto(docs, ids):
    out = []
    en = docs["en"]
    for k, s in enumerate(en["sections"]):
        for j, sub in enumerate(s["subs"]):
            for n, it in enumerate(sub["items"]):
                if not it["press"]:
                    continue
                rec = {"id": ids[k]["items"][j][n], "group": ids[k]["subs"][j], "press": [g.split(",") for g in it["press"]],
                       "screen": it["screen"] or None, "title": {}, "text": {},
                       "url": LIVE + "#" + ids[k]["items"][j][n]}
                for lang, d in docs.items():
                    o = d["sections"][k]["subs"][j]["items"][n]
                    rec["title"][lang] = plain(inline(o["title"]))
                    rec["text"][lang] = plain(inline(" ".join(x for x in o["lines"] if x.strip())))
                out.append(rec)
    return {"product": "nullwave fm1", "about": "Quick answers for the nullwave firmware on the M-VAVE FM-1. press: the "
            "controls to use, in order; each inner list is pressed or held together. Control names: "
            + ", ".join(sorted(GROUPS - {"PLAY", "STOP", "KNOBS", "BUTTONS"})) + " (SHIFT: OCT− or OCT+ held; "
            "KEYS: the keyboard, the text says which key). screen: what the FM-1's screen shows after.",
            "manual": {"en": LIVE + "manual.md", "es": LIVE + "es/manual.md"}, "answers": out}


def llms(version, n):
    return f"""# nullwave fm1 manual

> nullwave is open firmware that turns the M-VAVE FM-1 keyboard into a six-channel groovebox (14 instruments, loops,
> scenes, songs). This is its manual, version {version}, in English and Spanish.

The Markdown files are the whole manual, as plain text: every button, page, knob and setting in tables. Controls are
written as printed on the FM-1 (FX, SEL, ENV, LFO, EDIT, GLO, HOME, SAVE, ARP, SEQ, PLAY, REC, OCT−, OCT+, SELECT,
ALGORITHM, PRESETS, MASTER, KNOB 1–4). SHIFT means OCT− or OCT+ held. In "press:" lines, "A,B" is together and "|"
is then.

## Manual

- [Manual, English (Markdown)]({LIVE}manual.md): the complete reference
- [Manual, Spanish (Markdown)]({LIVE}es/manual.md): el manual completo en español
- [Quick answers (JSON)]({LIVE}howto.json): {n} "how do I" answers, each with the controls to press in order and the
  screen shown after, in both languages

## Pages

- [Manual]({LIVE}): the same, with the FM-1 drawn in 3D lighting what to press
- [Quick start](https://nullwave.cc/fm1/quick-start/): eleven steps from switching on to a song
- [Installer](https://nullwave.cc/fm1/installer/): installs nullwave from Chrome or Edge over USB
- [Source](https://github.com/nullwave-cc/fm1): the firmware, its docs and this manual's source (app/docs/MANUAL.md)
"""


def main(site, version):
    out = Path(site) / "manual"
    docs = {lang: parse(p.read_text(encoding="utf-8")) for lang, p in SOURCES.items() if p.exists()}
    ids = anchors(docs["en"])
    for lang, d in docs.items():
        if lang != "en" and len(d["sections"]) != len(ids):
            sys.exit(f"manual_page: {SOURCES[lang].name} has {len(d['sections'])} sections, the English {len(ids)}")
    out.mkdir(parents=True, exist_ok=True)
    for lang, d in docs.items():
        dst = out if lang == "en" else out / lang
        dst.mkdir(exist_ok=True)
        (dst / "index.html").write_text(page(d, lang, version, ids), encoding="utf-8")
        shutil.copyfile(SOURCES[lang], dst / "manual.md")
    h = howto(docs, ids)
    (out / "howto.json").write_text(json.dumps(h, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "llms.txt").write_text(llms(version, len(h["answers"])), encoding="utf-8")
    print(f"manual: {', '.join(docs)}; {len(h['answers'])} answers; {out}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__.strip().splitlines()[4].strip())
    main(*sys.argv[1:3])
