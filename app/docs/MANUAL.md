# nullwave fm1 manual

nullwave turns the M-VAVE FM-1 into a six-channel groovebox: fourteen instruments, loops recorded from the keys,
scenes you switch live, and songs. New to it? Start with the [quick start](https://nullwave.cc/fm1/quick-start/).

- **Tap** a button: its pages. **Hold** it: its layer (the keys and KNOB 1–4 do that button's job).
- **SHIFT** is OCT− or OCT+ held.
- **◆** marks what is nullwave's own.

<!-- For programs: a "press:" line lists what to press, in order ("A,B" together, "|" then), by the names device.js and howto.json use; "screen:" names what the screen shows after. -->

## How do I…

### Play

#### Pick a channel and its sound

press: ALGORITHM | PRESETS
screen: PLAY_ANALOG

**ALGORITHM** picks one of six channels, **PRESETS** its sound: favourites, every engine's sounds, then yours.

#### Change the tempo

press: SELECT | GLO,KEYS
screen: PLAY_MAIN

Turn **SELECT** on the main screen. To tap it: hold **GLO** and tap **G5**.

#### Play in a key, never a wrong note

press: SEL,KEYS | SEL | KNOB2 | KNOB3
screen: PLAY_CHORD

Hold **SEL** and press a key: the root. Tap SEL: KNOB 2 the SCALE, KNOB 3 KEYS **SNAP** (no wrong notes) or
**WHITE** (the white keys play the scale, C4 the root).

#### Play chords with one finger

press: SEL | KNOB4 | KEYS
screen: PLAY_CHORD

Tap **SEL**, turn KNOB 4 CHORD to TRIAD, 7TH, 9TH, SUS4 or POWER. Each key plays a chord of the scale. Hold a black key
to colour it (CHORD+).

#### Change the octave

press: OCT- | OCT+ | OCT-,OCT+

Tap **OCT−** or **OCT+**. Both together: octave 0.

#### Hold notes on (a drone)

press: SHIFT,PLAY STOP | KEYS
screen: PLAY_ANALOG

**SHIFT + PLAY**: HOLD. Each key you tap stays on; tap it again to end it. SHIFT + PLAY again: all off.

#### Play an effect live (punch-in)

press: FX,KEYS
screen: LAYER_FX

Hold **FX** and press keys: 27 effects (loops, stutter, tape stop, sweeps …) while held. Several stack.

#### Arpeggiate a chord

press: ARP | KNOB1 | KEYS
screen: PLAY_ANALOG

Tap **ARP**, turn KNOB 1 MODE to UP (or any of 14 modes), hold a chord.

#### Roll a note (note repeat)

press: ARP,KEYS | ARP,KNOB1

Hold **ARP** and hold keys: they repeat at ROLL (KNOB 1). OCT− held: ghost notes, OCT+: hard.

### Shape the sound

#### Make a sound move (an LFO)

press: LFO | KNOB1 | KNOB2 | KNOB3
screen: LFO_VIBRATO

Tap **LFO**, turn KNOB 1 PRESET: VIBRATO, TREMOLO, WOBBLE … KNOB 2 RATE how fast, KNOB 3 DEPTH how far, KNOB 4 DEST
what it moves.

#### Make the filter wobble on the beat

press: LFO | KNOB1 | KNOB2
screen: LFO_WOBBLE

**LFO**, PRESET **WOBBLE**: the filter opens and closes every eighth note, in time. RATE 1/4 slower, 1/16 faster.

#### Make it brighter or darker (the filter)

press: EDIT | EDIT | KNOB1 | KNOB2
screen: PLAY_ANALOG

Tap **EDIT** twice for EDIT 2: KNOB 1 CUT (cutoff) darker or brighter, KNOB 2 RES (resonance) a peak, a "wah".

#### Shape how notes start and end

press: ENV | KNOB1 | KNOB4
screen: graph-env

Tap **ENV**: ATK, DEC, SUS, REL. A long ATK swells in like a pad; a short REL is a pluck.

#### Make it wider (stereo, unison)

press: EDIT | KNOB1 | EDIT | KNOB2 | KNOB3
screen: EDIT_UNI

EDIT's VOICE page: VCE **UNI** (three voices a note). VOICE 2: DETUNE spreads them in pitch, SPRD across the stereo.

#### Detune or transpose a sound

press: EDIT | KNOB1 | KNOB2 | KNOB3
screen: EDIT_PITCH

EDIT's PITCH page: OCT (octaves), SEMI (semitones), FINE (cents, ±50).

#### Fine-tune a value

press: OCT- | KNOB2 | KNOB3
screen: LFO_FINE

Hold **OCT−** and turn a knob: **FINE**, a tenth of a step a detent, the exact value shown in its unit.

#### Play harder for a brighter sound (a mod slot)

press: LFO,SELECT | KNOB1 | KNOB2 | KNOB3
screen: LFO_SHAPE

Hold **LFO** and turn **SELECT** to MOD 1: SRC VEL, DEST CUT, AMT 40.

#### Save a sound I made

press: SAVE | SELECT | KNOB1 | KNOB4
screen: SAVE_USER

Tap **SAVE**, SELECT to USER: KNOB 1 a slot, KNOB 4 SAVE (turn twice).

#### Name a channel

press: SHIFT,SAVE | KNOB1 | KNOB2 | SAVE
screen: NAME

**SHIFT + SAVE**: KNOB 1 the cursor, KNOB 2 the letter, KNOB 3 a ready name. SAVE keeps it.

### Record and loop

#### Record a loop

press: PLAY STOP | REC | KEYS | REC
screen: LOOP_MAIN

**PLAY**, then **REC**, play, **REC** again. Each pass adds (OVERDUB). QUANT (REC page) snaps to the steps.

#### Record from silence

press: REC | KEYS | REC
screen: LOOP_MAIN

Stopped, tap **REC**: armed. FREE: the first note starts, REC closes the loop and sets the tempo. COUNT: PLAY counts in
a bar.

#### Overdub or replace

press: SHIFT,REC
screen: LOOP_MAIN

**SHIFT + REC**: OVERDUB (each pass adds) or REPLACE (each full pass is the new take).

#### Enter steps

press: SEQ,KEYS | SEQ,SELECT
screen: SEQ_DRUMS

Hold **SEQ**: the keys are the 16 steps of a bar. SELECT picks the bar.

#### Record a knob's movement (a filter sweep)

press: PLAY STOP | SEQ,REC | EDIT | KNOB1 | REC
screen: LOOP_MAIN

With a loop playing, **SEQ + REC**: MOTION RECORD. Turn a knob: the move plays back every time round. Notes stay.

#### Undo or redo

press: EDIT,OCT- | EDIT,OCT+

**EDIT + OCT−** undoes, **EDIT + OCT+** redoes: recordings, clears, erased notes, knob moves.

#### Clear a channel

press: EDIT,REC

**EDIT + REC** clears it at once (or hold REC 2 s). Undo brings it back.

#### Mute, solo and mix

press: GLO,KEYS | GLO,KNOB1
screen: LAYER_GLO

Hold **GLO**: F4–D5 mute channels 1–6, black keys F#4–F#5 solo them, KNOB 1–4 the levels of channels 1–4.

#### Play a fill

press: GLO,KEYS
screen: LAYER_GLO

Hold **GLO**: E4 a fill while held, C4 a fill on the next bar.

### Scenes and songs

#### Launch a scene

press: SAVE,KEYS
screen: LAYER_SAVE

Hold **SAVE**, press a white key: that scene, when you let go (playing: at SCENE LAUNCH's point).

#### Store what plays into a scene

press: SAVE,KEYS
screen: LAYER_SAVE

Hold **SAVE** and hold a white key 1 s: `SCENE 3 STORED`.

#### Put a song in order

press: SAVE | SELECT | KEYS
screen: SAVE_CHAIN

**SAVE**, SELECT to CHAIN, tap scene keys: `A1 A2 A2 A1 A3`. F#3 deletes, G#3 undoes, A#3 sets END.

#### Record a song by playing it

press: PLAY STOP | SAVE,KEYS | SAVE,KEYS
screen: SAVE_CHAIN

Playing, **SAVE + A#**: SONG REC. Each scene you launch is written in order. PLAY stops it.

#### Save the song

press: SAVE | SAVE

Tap **SAVE** twice. AUTOSAVE also saves 3 s after you stop.

### Settings and care

#### Open SETTINGS

press: HOME
screen: SET_SCREEN

Hold **HOME** (or SHIFT + GLO). SELECT turns pages, HOME tapped the next group, held again leaves.

#### Switch the main view (PLAY or LOOP)

press: SHIFT,HOME
screen: LOOP_MAIN

**SHIFT + HOME**: PLAY (the sound as a wave) or LOOP (four channels and their steps).

#### See a page's graph

press: SHIFT,ENV
screen: graph-env

**SHIFT +** the page's button: its graph on or off (ENV, FX, EDIT, ARP, SEL, LFO).

#### Protect my ears

press: HOME | SELECT | KNOB4
screen: SET_SCREEN

SETTINGS → AUDIO, KNOB 4 HP SAFE: AUTO (with headphones in), ON or OFF.

#### Reset the settings, keep my songs

press: HOME

Hold **HOME** while switching on: `SETTINGS RESET` `SONGS KEPT`.

#### Start over (factory reset)

press: HOME | SELECT | KNOB1 | PLAY STOP
screen: FACTORY_RESET

SETTINGS → SYSTEM 2, turn KNOB 1 (RESET), hold **PLAY** 3 s. Every song and sound is erased.

#### Reinstall when the computer can't see it

press: REC
screen: UPDATE_MODE

Hold **REC** while switching on: update mode. The installer can write it again.

## The buttons
<!-- model -->

| Button | Tap | Hold (layer) | SHIFT + it | With it |
|---|---|---|---|---|
| **FX** | FX, FILTER, SLICER, INSERT, INSERT 2, DELAY, REVERB | 27 punch-ins on the keys; K1 FILT (master DJ filter), K2 DUST, K3 DUCK, K4 the channel's filter | **◆** graph | + OCT−: reverb throw, + OCT+: echo throw, + SELECT: punch-in fade |
| **SEL** | KEY, KEY 2 | Key layer: a key the root; K1 CHORD, K2 SCALE, K3 KEYS, K4 TRANSPOSE | **◆** scale graph | + key: the root |
| **ENV** | ENV, ENV DEST, **◆** ENV 2, ENV 2 MORE | — | **◆** ADSR graph | — |
| **LFO** | LFO, **◆** LFO SHAPE, LFO 2, LFO 2 SHAPE | + SELECT: ADVANCED (LFO MORE, LFO 2 MORE, LFO VOICE, LFO 2 VOICE, LFO DEST, MOD 1 … MOD 8) | **◆** the LFO picture off / on | — |
| **EDIT** | EDIT 1, EDIT 2, the engine's own, VOICE, VOICE 2, PITCH | Erase layer: K1 SHIFT, K2 LENGTH (×2 / ½), K3 TRANSPOSE | **◆** scope, filter graph | + key: erase that note. + black keys: OP1–OP6, PIT, GLO, MONO, POLY (a kit: mute lanes 1–8). + OCT−: undo, + OCT+: redo, + REC: clear |
| **GLO** | GLOBAL, MASTER, TEXTURE, TEXTURE 2, DRUMS | Mix layer: C4 fill next bar, D4 MIDI LEARN, E4 fill, F4–D5 mutes, F#4–F#5 solos, G5 tap tempo; K1–K4 levels | **◆** SETTINGS | — |
| **HOME** | MAIN (the main view). In SETTINGS: the next group. With a layer held: keeps it open | SETTINGS (again: out) | **◆** PLAY ↔ LOOP | — |
| **SAVE** | The SONG page; tapped again, saves. SELECT: PRESETS, USER, SONG, SCENE, CHAIN, TOOLS | Scene layer: white keys launch scenes (held 1 s: store); several keys chain; F# copy; G# loop / song; A# song recording | **◆** NAME | — |
| **ARP** | ARP, ARP 2 | Roll layer: held keys repeat at ROLL (K1); OCT− ghost, OCT+ hard | **◆** graph | — |
| **SEQ** | PATTERN, NOTES (a synth) or DRUMS (a kit), **◆** MOTION | Step layer: keys are 16 steps; SELECT the bar; K1 note, K2 DIV, K3 swing, K4 bars. Hold a step: K1 NOTE, K2 VEL, K3 RATCH, K4 NUDGE | — | + REC: **◆** MOTION RECORD. Held step + OCT−: clear its extras, + OCT+: fill condition. A kit, + black key: the lane |
| **PLAY** | Play / stop | — | **◆** HOLD (latch) | — |
| **REC** | Playing: record (again: stop). Stopped: arm | 2 s: clear the channel | **◆** REC MODE | EDIT + REC: clear at once |
| **OCT−** / **OCT+** | Octave down / up. Both: octave 0 | SHIFT | — | + a knob: **◆** FINE |

> **Timing.** A tap (under half a second, nothing else touched) acts when you let go. A hold acts once its time comes: a
> layer after 0.35 s or as soon as you use a key or knob, SETTINGS after 0.7 s, REC's clear after 2 s. PLAY acts as you
> press it. LOAD, SAVE, NEW, CLRSQ, INIT and ERASE ask once (`AGAIN: …`): turn again within 1.5 s.

## SHIFT combinations
<!-- model -->

| Combination | Does |
|---|---|
| SHIFT + GLO | SETTINGS |
| SHIFT + HOME | **◆** the main view: PLAY ↔ LOOP |
| SHIFT + PLAY | **◆** HOLD: the keys latch their notes |
| SHIFT + REC | REC MODE: OVERDUB ↔ REPLACE |
| SHIFT + SAVE | **◆** NAME the channel |
| SHIFT + ENV | the envelope graph |
| SHIFT + LFO | the LFO picture off / on |
| SHIFT + FX | the FILTER, SLICER, INSERT or DELAY graph |
| SHIFT + EDIT | the scope or the engine filter's graph |
| SHIFT + ARP | the ARP graph |
| SHIFT + SEL | the scale graph |
| SHIFT + a knob | **◆** FINE: a tenth of a step a detent |
| OCT− + OCT+ | octave 0 |

> A graph stays on or off for that kind of page. SETTINGS → SCREEN → GRAPHS sets what every page starts with (OFF) and
> clears the per-page choices.

## The knobs
<!-- model -->

| Knob | Does |
|---|---|
| MASTER | the volume |
| SELECT | main screen: the tempo. A page: its button's pages. SETTINGS: its pages. FX held: the punch-in fade |
| ALGORITHM | the channel, 1–6. A SEQ step held: the parameter to lock |
| PRESETS | the channel's sound. A SEQ step held: the lock's value |
| KNOB 1–4 | the four values in the footer; in SETTINGS, its four rows |

## The screen

| View | Shows |
|---|---|
| **◆** PLAY | the channel's sound as a wave, red at the newest note; the chord (`Cm7`), the notes and the key (`C MINOR`) under it. In red: why it is silent |
| **◆** LOOP | four channels: name, the bar's 16 steps, level, **M**ute, **S**olo. KNOB 1–4: SWING, LEVEL, BARS, PAN |
| Top bar | song and scene (`A1`), bars, `>A3` a queued scene, tempo, play, record, battery |
| Footer | channel and name, page title (messages for a moment), page dots, the four knobs |

> MAIN shows PLAY at power-on (HOME VIEW). PLAY and REC switch to LOOP while they last (AUTO LOOP); SHIFT + HOME keeps
> the view you pick. A held layer shows its 16 keys as tiles. A knob shown dim does nothing on the sound as it is (an
> unused EDIT value, CUT and RES with FILTER OFF, DTUNE unless VCE is UNI, a mod slot's AMT while its SRC is OFF …).

## Pages

What each button's pages put on KNOB 1–4.

### ENV and LFO

| Page | KNOB 1 | KNOB 2 | KNOB 3 | KNOB 4 |
|---|---|---|---|---|
| ENV | ATK | DEC | SUS | REL |
| ENV DEST | FLT | PIT | SHP | **◆** CURVE |
| **◆** ENV 2 | ATK | DEC | SUS | REL |
| **◆** ENV 2 MORE | CURVE | LOOP OFF / ON | | |
| LFO | PRESET (LFO PRESET) | RATE (LFO RATE) | DEPTH (LFO DEPTH) | DEST |
| **◆** LFO SHAPE | WAVE | SYNC | RETRIG | PHASE |
| LFO MORE | POL | FADE | DELAY | SLEW |
| LFO VOICE | VOICE | RANGE | | |
| LFO DEST | PIT | CUT | SHP | AMP |
| **◆** MOD 1, MOD 2, MOD 3, MOD 4, MOD 5, MOD 6, MOD 7, MOD 8 | SRC | DEST | AMT | VIA |

LFO 2, LFO 2 SHAPE, LFO 2 MORE and LFO 2 VOICE are the same for the second LFO.

> ENV DEST moves the cutoff, pitch and shape by the envelope (−64..63). CURVE shapes the attack: up a slow start, down a
> fast one. ENV 2 is a second envelope for the mod slots (MOD 1 is ready as ENV 2 → CUT at AMT 0); LOOP ON makes it
> cycle while the note is held. LFO DEST is LFO 1's own routes, several at once; LFO 2 reaches its targets through the
> mod slots.

### LFO presets

| PRESET | You hear | Settings |
|---|---|---|
| VIBRATO | the pitch wavers | SINE, 5.5 Hz, PITCH |
| TREMOLO | the volume pulses | SINE, 6 Hz, AMP |
| WOBBLE | the filter opens and closes on the beat | SINE, 1/8 synced, CUTOFF |
| SWEEP | the filter rises and falls slowly | TRI, 0.35 Hz, CUTOFF |
| AUTOPAN | the sound moves left and right | SINE, 0.5 Hz, PAN |
| S&H | the filter jumps to random steps | S&H, 1/16 synced, CUTOFF |
| DRIFT | each note wanders, like an old analog | DRIFT, per note, PITCH |
| GATE | the volume chops in time | SQUARE, 1/16 synced, AMP |
| CUSTOM | set by hand | |

A preset is a starting point: change anything and it shows a `*` (WOBBLE*). The screen draws the LFO from a note's
start, a red dot where it is now, and what it moves under it.

| Option | Values |
|---|---|
| WAVE | SINE, TRI, SAW, SQUARE, S&H (random steps), S&G (random, gliding), SAW DN, DRIFT |
| SYNC | OFF (RATE in Hz) or a note length: 4/1 … 1/64, dotted (.), triplet (T) |
| RETRIG | RETRIG (restarts each note), FREE (runs on), ONESHOT (one cycle) |
| DEPTH | 0..63 (0: off) |
| DEST | PITCH, CUTOFF, SHAPE, AMP, PAN |
| POL | BI (up and down), UNI (up only) |
| VOICE | MONO (one for all notes), POLY (one per note) |
| FADE / DELAY | fade in after a note / wait before starting |
| SLEW | rounds the edges |
| PHASE | where a note starts the cycle, in degrees |
| RANGE | NORM (0.05–27 Hz), WIDE (0.01–200 Hz) |

### Mod slots

Each slot adds SRC × AMT to DEST, scaled by VIA, on top of ENV DEST and LFO DEST.

| | Values |
|---|---|
| SRC | OFF, ENV, ENV2, LFO, VEL, PRS (pressure), RND, LFO2, MW (mod wheel), KEY (the note) |
| DEST | OFF, CUT, PIT, SHP, AMP, PAN, LFO, LFO2, L1RT, L2RT, FINE, RES, DRIVE, DLY, REV, GLD, E1 … E8 (the engine's EDIT values) |
| AMT | −64..63 |
| VIA | OFF, VEL, PRS, MW |

### FX

| Page | KNOB 1 | KNOB 2 | KNOB 3 | KNOB 4 |
|---|---|---|---|---|
| FX | DST (drive) | CHO (chorus) | DLY (delay) | REV (reverb) |
| FILTER | FILT (left low-pass, right high-pass) | FILTER OFF, LP, HP, BP | CUT | RES |
| SLICER | SLCR OFF, GATE, STUT | PAT 1–16 | RATE | DEPTH |
| INSERT | INSRT SOFT, HARD, FOLD, FUZZ, CRUSH, PHASR, FLANG, CHOR | A | B | C |
| INSERT 2 | MIX | | | |
| DELAY | TIME | FDBK | TONE | LEVEL |
| REVERB | SIZE | DAMP | CRT | CDP |

> INSERT's A, B, C: on the drives drive, tone, level; on CRUSH bits, rate, low-pass; on the modulations rate, depth,
> feedback.

### SEL, EDIT, ARP

| Page | KNOB 1 | KNOB 2 | KNOB 3 | KNOB 4 |
|---|---|---|---|---|
| KEY | ROOT | SCALE | KEYS OFF / SNAP / WHITE | CHORD |
| KEY 2 | TRANSP ±24 | STRUM ±60 ms | VLEAD | |
| EDIT 1, EDIT 2 | the engine's four | | | |
| VOICE | VCE POLY / MONO / LEG / UNI | GLD (GLIDE) | GLMOD RATE / TIME | PRIO LAST / LOW / HIGH |
| VOICE 2 | ALLOC ROT / REUSE | DTUNE (DETUNE) | **◆** SPRD | MUTE |
| **◆** PITCH | OCT −3..3 | SEMI −12..12 | FINE ±50 cents | ENV |
| ARP | MODE | RATE 1/4 … 1/32 | OCT 1–4 | GATE |
| ARP 2 | SWG | PROB | HOLD | ORD NOTE / PLAY |

ANALOG adds FILTER (TYPE, CUT, RES, KTR). FM6 adds OPERATOR (OP, RATIO, FINE, LEVEL), OP ENV (OP, STAGE, RATE, LEVEL),
OPERATOR 2 (OP, MODE, DTUN, VEL). DRUM adds LANES and LANES 2 (each lane's level).

ARP MODE: OFF, UP, DN, UPDN, RND, ORD, REPEAT, DNUP, UP+8, CONV, DIVG, PINKY, THUMB, WALK, CHORD.

> **MONO** and **LEG** remember held notes: let go of the newest and the one before plays again. PRIO picks which held
> note sounds (LAST, LOW, HIGH). MONO restarts the envelope, LEG (legato) only moves the pitch. **UNI** plays three
> voices a note, detuned by DTUNE; SPRD places them left, centre and right. HOLD with MODE OFF latches the keys.

### SEQ, REC, GLO

| Page | KNOB 1 | KNOB 2 | KNOB 3 | KNOB 4 |
|---|---|---|---|---|
| PATTERN | BARS 1–8 | DIV 1/32 … 2 BAR | SWING | PATTERN 1–16 |
| NOTES (a synth) | NOTE# | PITCH | MOVE | LENGTH |
| DRUMS (a kit) | LANE | STEP | HIT | VEL |
| **◆** MOTION | LANE (MOTION LANE) | ON (LANE ON) | GLIDE | CLEAR (CLEAR LANE) |
| REC (armed) | MODE FREE / TEMPO | BARS 1 / 2 / 4 / 8 | START NOTE / COUNT | QUANT |
| GLOBAL | BPM | SWING | CLICK OFF / REC / ON | TUNE ±50 cents |
| MASTER | DUST | DUCK | FILT (DJ filter) | ROLL |
| DRUMS (GLO) | LVL | REV | DLY | |
| TEXTURE | SRC OFF, VINYL, TAPE, RAIN, WIND, RADIO, ROOM | LEVEL | TONE | MOVE |
| TEXTURE 2 | RATE 1–16 bars | WHEN PLAY / ALWAYS | DUCK | |

### SAVE and NAME

| Page | KNOB 1 | KNOB 2 | KNOB 3 | KNOB 4 |
|---|---|---|---|---|
| PRESETS | SOUND | ENGINE | FAV | |
| USER | SLOT 1–64 | LOAD | ERASE | SAVE |
| SONG | SONG A–H | LOAD | SAVE | NEW |
| SCENE | SCENE | CHANNEL | PATTERN | SOUND |
| **◆** CHAIN | STEP | SCENE | BARS | REPEAT |
| TOOLS | CLRSQ | INIT | NEW | |
| **◆** NAME | CURSOR 1–8 | CHAR | NAME (DRUMS, BASS, KEYS, LEAD, PAD …) | CLEAR |

> NAME: up to 8 characters (A–Z, 0–9, space, `- . / + # & !`). SAVE keeps it, HOME leaves it as it was. The names are
> the song's.

## SETTINGS

Hold HOME (or SHIFT + GLO). Settings save themselves.

| Group | KNOB 1 | KNOB 2 | KNOB 3 | KNOB 4 |
|---|---|---|---|---|
| SCREEN | THEME DARK / LIGHT | KNOB ACCEL | GRAPHS OFF / ON | |
| SCREEN 2 | HOME VIEW PLAY / LOOP | AUTO LOOP ON / OFF | | |
| LIGHTS | BUTTON LIGHTS OFF / LOW / HIGH | SCALE ON KEYS | | |
| AUDIO | SPEAKER LOWCUT | USB AUDIO MASTER / FULL | FILTER RESO | **◆** HP SAFE (HEADPHONE SAFE) AUTO / ON / OFF |
| AUDIO 2 | **◆** BASS (BASS LIFT) ON / OFF | | | |
| SEQ | STEP ADVANCE | DRUM PREVIEW | SCENE LAUNCH BAR / LOOP / NOW | REC MODE |
| SYSTEM | VERSION | AUTOSAVE | CPU | BATTERY |
| SYSTEM 2 | FACTORY RESET | EDITOR | STALL (STALLS) | PEAK (RENDER PEAK) |
| SYSTEM 3 | **◆** KEY READ COMP / BLANK | | | |
| MIDI 1/4 | CHANNEL 1 | CHANNEL 2 | CHANNEL 3 | CHANNEL 4 |
| MIDI 2/4 | CHANNEL 5 | CHANNEL 6 | MIDI IN | OTHER CH |
| MIDI 3/4 | MIDI OUT KEYS / SEQ | BEND RANGE 1–12 | DRUM MAP GM / 1-16 | FX CHANNEL |
| MIDI 4/4 | REMOTE | CLOCK OUT | SYNC INT / USB / TRS / BLE | |
| KEYS | VELOCITY −5..+5 | KEY LEARN | FIXED VEL | PRESSURE OFF / FILTER / VOLUME / BOTH |
| BLUETOOTH | BLUETOOTH | DEVICE | CONNECT | |

> BATTERY is an estimate from the voltage, in steps of 5 %, within about 15 %; USB or CHARGING with power in. CPU shows
> the sound engine's load. STALL and PEAK count hold-ups since the last reset (turn PEAK to clear): send them with a
> report. KEY READ COMP keeps a held key's lights on while it is read; BLANK is the old way. BASS LIFT (on by
> default) keeps low notes from fading away. The ear hears a low note as quieter than a high one at the same level, and
> the speaker can't play the lowest tones at all. On the speaker it adds a low note's overtones, so you hear it; in
> headphones it lifts the lows a little, most at the bottom of the keyboard. Sounds that already have plenty of their
> own are left nearly as they are.

## Instruments

| Engine | EDIT 1 | EDIT 2 | Sounds |
|---|---|---|---|
| ANALOG | WAVE, DTN, MIX, NOIS | CUT, RES, DRV, KTR | SAW LEAD, SOFT PAD, SQR BASS, PWM STR, ACID, SINE KEY, RAVE, SUB BASS, PLUCK, BRASS, WIND, STRINGS |
| FM6 | ALG, FB, MLVL, MRAT | MEG, VMOD, DTUN, SLOT | TINE EP, BELL, FM BASS, BRASS, PAD, MARIMBA, ORGAN, PLUCK |
| PHASE | WAVE, WAVE2, DCW, ENV | DTN, LINE, SUB, FOLD | BRASS, ORGAN, STRING, RESO, BELL, WIRE |
| LOFI | CHIP, WAVE, DUTY, CRSH | SWP, VIB, ARP, TONE | PULSE LD, WAVE BASS, ARP 8BIT, WAVE LEAD, STEP LEAD |
| SAMPLE | SET, TUNE, BITS, LOOP | CUT, DRV | PIANO, FLUTE, SAX |
| VOICE | VOWL, VOWL2, TALK, SHIFT | BUZZ, BRTH, Q, RAND | CHOIR AAH, VOX LEAD, WOW BASS, WHISPER |
| TRIO | WAVE, INT2, INT3, DTN | MODE, CUT, RES, PW | FAT BASS, ARP LEAD, SYNC LEAD, RING BELL, CHIP CHOIR |
| WHEEL | REG, SUB, BODY, TOP | PERC, CLICK, DRV, ROTR | FULL ORGAN, JAZZ PERC, GOSPEL, SOFT FLUTE, ROCK DRIVE |
| GRAIN | SRC, POS, SIZE, DENS | PTCH, SPRD, RAND, TONE | CLOUD PAD, GLITCH, FROZEN, SHIMMER |
| PHYS | MODEL, STRC, BRIT, DAMP | POS, ACC, BOW, EXC | BELL TREE, MARIMBA, PLUCK, BOWED METAL, KALIMBA, HAND DRUM, TOMS, DRONE STRING, HARP |
| NOISE | MODE, COLR, FREQ, RES | TRK, DENS, DRFT, CRSH | WIND, RAIN, ARCADE, METAL |
| SLICE | SRC, SLCS, TUNE, LEN | RVRS, TONE, DRV, CRSH | CHOP, STUTTER |
| DRUM | KIT, TUNE, DECAY, TONE | DRIVE, CRUSH, ACCENT, LEVEL | DRUM KIT (STD), DEEP KIT, TIGHT KIT, PERC KIT |
| **◆** SUPER | WAVE, DTN, MIX, SHAPE | CUT, RES, DRIFT, SUB | SUPERSAW, HOOVER, SQR PAD, PWM PAD, SYNC LEAD, MORPH KEYS, TRI BASS |

A new song starts with:

| Channel | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Engine, sound | ANALOG, SAW LEAD | FM6, TINE EP | SAMPLE, PIANO | WHEEL, FULL ORGAN | PHASE, BRASS | DRUM, DRUM KIT (named DRUMS) |

**Voices.** Up to 6 notes a channel (FM6, SUPER, VOICE 4; SAMPLE, GRAIN, PHYS 3; MONO and LEG 1), 8 in all (DRUM and SLICE hits apart). A note
past that takes the oldest's place, never one you hold.

**DRUM keys** (any octave; F3–B3 as F4–B4):

| Key | C4 | C#4 | D4 | D#4 | E4 | F#4 | G#4 | A#4 | F4 G4 A4 B4 C5 D5 | C#5 D#5 E5… |
|---|---|---|---|---|---|---|---|---|---|---|
| Plays | KICK | RIM | SNARE | CLAP | SNARE | HATCL | HATCL (pedal) | HATOP | TOM, low to high | BELL (cymbals) |

> DRUM's eight lanes: KICK (MIDI 36), SNARE (38), CLAP (39), HATCL (42), HATOP (46), TOM (45), RIM (37), BELL (56). The
> closed hat cuts the open one. KIT: STD, 80, 10, 66, 55, 77, DEEP, TIGHT, PERC (or program change 0–8). EDIT + black
> keys 1–8 mute lanes. SLICE puts a slice on each key from F3. FM6 SLOT: F1–F8 (factory), OWN (edited, or a DX7 voice
> SysEx), B1–B32 (a DX7 bank sent by SysEx). SUPER's WAVE: SAW, SQR, TRI stacks of seven; PULSE, SYNC, MORPH.

## Keys, scales and chords
<!-- model -->

| Do | How |
|---|---|
| Set the root | hold SEL + a key |
| Pick a scale | SEL, KNOB 2 |
| KEYS mode | SEL, KNOB 3 |
| Chords from one key | SEL, KNOB 4 CHORD |
| Change a chord as you play | CHORD on, hold black keys |
| Transpose the song | SEL, SEL, KNOB 1 TRANSP |

16 scales: CHROM, MAJOR, MINOR, DORIAN, PHRYG, LYDIAN, MIXO, LOCR, HARM, MELOD, PENT, MPENT, BLUES, WHOLE, HIRAJ, DIM.

| KEYS | The keys |
|---|---|
| OFF | every key its own note; the scale only lights up |
| SNAP | a key off the scale plays the scale note below |
| WHITE | the white keys walk the scale, C4 the root |

| CHORD+ (black key held) | The chord |
|---|---|
| F# | major ↔ minor |
| G# | add the 7th |
| A# | sus4 |
| C# | add the 9th |
| D# | an inversion |

**Try it.** Hold SEL, press C. Tap SEL: SCALE MINOR, KEYS WHITE, CHORD TRIAD. Press C4, A4, E4, B4: Cm, A♭, E♭, B♭,
one finger each. Hold G# with C4: Cm7.

> STRUM plays a chord's notes apart (+ up, − down, up to 60 ms). VLEAD keeps each chord near the last. TRANSP moves the
> song ±24 semitones, never the drums. Changing the chord, scale, root or octave ends held notes. Chords are named as
> you hold them (triads, sixths, sevenths, 9, 11, 13, slash chords like `C/E`), spelled in the song's key.

## Punch-in effects
<!-- model -->

Hold FX and press keys. They last while held, and stack.

| White key | Effect | Black key | Effect |
|---|---|---|---|
| F3 | LOOP 1/4 | F#3 | KILL LOW |
| G3 | LOOP 1/8 | G#3 | KILL MID |
| A3 | LOOP 1/16 | A#3 | KILL HIGH |
| B3 | LOOP 1/32 | C#4 | REWIND |
| C4 | STUTTER | D#4 | OCT UP |
| D4 | REVERSE | F#4 | FLANGER |
| E4 | TAPE STOP | G#4 | AUTO-PAN |
| F4 | HALF | A#4 | FREEZE |
| G4 | LP SWEEP | C#5 | LOOP 8T |
| A4 | HP SWEEP | D#5 | MONO |
| B4 | PHONE | F#5 | FADE OUT |
| C5 | CRUSH | | |
| D5 | ALIAS | | |
| E5 | GATE | | |
| F5 | ECHO | | |
| G5 | WOBBLE | | |

## Sequencer and motion

- **REC MODE:** OVERDUB adds each pass; REPLACE makes each full pass the new take (stopped short: `KEPT LAST TAKE`).
- **Steps:** hold SEQ, press keys. **Locks:** hold a step, ALGORITHM picks the parameter, PRESETS sets it.
- **Fills:** GLO + E4 (now) or C4 (next bar). Steps marked FILL ONLY play only then, NO FILL never then.
- **◆ Drones:** a note held for the whole loop while recording stays on as a DRONE until stopped or erased.
- **◆ Motion:** knob moves recorded with the pattern, gliding back each time round. Up to four parameters a pattern.
- **Undo / clear:** EDIT + OCT− / EDIT + REC, REC held 2 s, or SAVE → TOOLS → CLRSQ.

> Motion points share the pattern's 128 events with its notes; a full pattern says `PATTERN FULL`. A second pass changes
> only what you move again. Turning a knob while its move plays takes over for a second. On SEQ's MOTION page: LANE
> picks a move, ON mutes it, GLIDE OFF holds each point, CLEAR (turn twice) erases it. For a slow drone LFO: RATE 0 is
> 0.05 Hz; with RANGE WIDE, 0.01 Hz.

## Scenes and songs

- 16 scenes a song, one a white key: each channel's pattern, mutes, solos, levels (and with SOUND on, the sounds).
- SAVE + key launches (stopped: at once; playing: at SCENE LAUNCH, BAR, LOOP or NOW). Held 1 s: stores.
- SAVE + several keys: a quick chain. SAVE + F#, then a key: copy. SAVE + G#: loop ↔ song.
- **◆** SAVE → CHAIN types the song's order; SAVE + A# records it as you launch scenes.
- Eight songs, A–H, 32 KB each. While a song plays, LOOP's title says where (`SONG 3/5 A2`).

## MIDI

Channels 1–6 on MIDI channels 1–6 (SETTINGS → MIDI). A computer lists it as **FM-1** by nullwave over USB, and
**nullwave FM-1** and four characters over Bluetooth (nullwave FM-1 A1B2).

| In | Does |
|---|---|
| Notes, bend, poly aftertouch | play the channel |
| CC 1 | mod wheel (a vibrato, unless a slot uses MW) |
| CC 5 / 7, 11 / 10 | GLIDE / level / PAN |
| CC 71 / 72 / 73 / 74 / 75 | RES / REL / ATK / CUT / DEC |
| CC 91 / 93 / 94 | REV / CHO / DLY |
| CC 64 / 121 | sustain / reset |
| Program change | the engine's preset (DRUM: 0–8 the kit) |
| CC 102–115 | REMOTE: press the buttons |
| FX CHANNEL notes 36–62 | the punch-ins |

**MIDI LEARN:** GLO + D4, turn a knob, send a CC (8 kept). **Clock:** SYNC follows USB, TRS or BLE; CLOCK OUT sends
over USB. A lost clock keeps its tempo.

## The editor's page

With the [nullwave editor](https://nullwave.cc/fm1/editor/) open and the FM-1 on USB, the FM-1 opens its **EDITOR**
page: the editor picks what KNOB 1–4 set.

| Control | On the EDITOR page |
|---|---|
| KNOB 1–4 | the four parameters |
| SELECT | the next four, then the editor's next page |
| ALGORITHM | the channel |
| PRESETS | the editor's next or previous sound |
| SAVE | the editor saves; SAVE + a scene key launches it |
| HOME | leaves the page |

> SETTINGS → SYSTEM 2 → EDITOR opens it from the FM-1. The editor also sees and sets transport, tempo, scenes, mutes and
> solos, the song's order, notes, presets, SEL KEY, MIDI and clock settings; the FM-1's own rules still hold.

## Saving and backup

- **Songs:** SAVE twice. SAVE → SONG: LOAD, SAVE, NEW (each turned twice). The FM-1 opens the song you used last.
- **AUTOSAVE** (on): saves 3 s after you stop, once nothing is sounding.
- **Sounds:** SAVE → USER, 64 slots with their names, every setting of the sound kept (its modulation, both LFOs, its FM6 patch). The editor's backup has all 64 and puts them back. A sound sent from a sound pack keeps the pack's name: PLAY shows it after the sound's name (CARAVAN OCHRE), and SAVE → USER and PRESETS say it as you turn to it. FAV puts a sound first in PRESETS.
- **Backup:** the installer's "Download a backup" saves songs, sounds, the FM6 bank and settings. `SONG FULL`: the song
  is too big for its slot.

## Installing and going back to stock
<!-- model -->

Back up first with [M-Flasher](https://github.com/jvitkauskas/m-flasher). Then open the
[installer](https://nullwave.cc/fm1/installer/) in Chrome or Edge, connect the FM-1 by USB and follow it. The FM-1's
own cream UPDATING screen is normal. Later versions install over the top; songs and settings stay.

| At power-on, hold | Does |
|---|---|
| REC | update mode: the installer can write it again |
| HOME | settings back to new (`SETTINGS RESET` `SONGS KEPT`) |
| PLAY | the recovery bootloader's menu, if you installed it |

| To | Do |
|---|---|
| Go back to M-VAVE's firmware | the installer's "Back to the stock firmware", or M-UPGRADE |
| Get exactly what you had | restore the M-Flasher backup |
| Start over | FACTORY RESET: SETTINGS → SYSTEM 2, KNOB 1, hold PLAY 3 s; or "Reset to factory" on the installer |

> From a terminal: `python3 -m pip install --user mido python-rtmidi`, then `python3 base/tools/fm1_install.py
> nullwave.fwsc`. FACTORY RESET erases songs, user sounds, the FM6 bank and settings; nullwave, calibration, Bluetooth
> pairings and the updater stay. After two failed starts, nullwave opens a safe mode where USB still works.
> [docs/INSTALL.md](https://github.com/nullwave-cc/fm1/blob/main/docs/INSTALL.md) has every step.

## Shortcuts
<!-- model -->

| Do | How |
|---|---|
| Channel / sound | ALGORITHM / PRESETS |
| Tempo / tap tempo | SELECT / GLO + G5 |
| Play, record | PLAY, REC |
| Overdub ↔ replace | SHIFT + REC |
| Clear the channel | EDIT + REC |
| Undo / redo | EDIT + OCT− / EDIT + OCT+ |
| Steps / their bar | hold SEQ / SEQ + SELECT |
| Lock a step | SEQ, hold a step: ALGORITHM, PRESETS |
| Fill condition | SEQ, hold a step + OCT+ |
| Fill now / next bar | GLO + E4 / GLO + C4 |
| Mute / solo | GLO + F4–D5 / GLO + F#4–F#5 |
| Scene: launch / store / copy | SAVE + key / held 1 s / SAVE + F# |
| Loop ↔ song / song recording | SAVE + G# / SAVE + A# |
| Punch-ins / throws | hold FX + keys / FX + OCT− or OCT+ |
| Rolls | hold ARP + keys |
| Root note | SEL + key |
| Mute a drum lane | EDIT + black keys 1–8 |
| FM6 operator / mute it | EDIT + OP1–OP6 / held 0.5 s |
| Pitch page, glide, mono, poly | EDIT + PIT, GLO, MONO, POLY |
| Keep a layer open | hold its button + tap HOME |
| MIDI LEARN | GLO + D4 |
| Save the song | SAVE, SAVE |
| Name a channel | SHIFT + SAVE |
| Latch notes | SHIFT + PLAY |

## Troubleshooting
<!-- faq -->

### No sound

The screen says why in red: `MUTED` or `SOLO ELSEWHERE` (hold GLO, fix the mutes), `LEVEL 0` (LOOP, KNOB 2),
`MASTER FILTER` (hold FX, KNOB 1 to the middle), `OPS MUTED` (FM6: EDIT + black keys), `TOO LOW` / `TOO HIGH` (OCT− +
OCT+, TRANS to 0). `TAP SEL TO PLAY`: a layer kept open, tap its button. Headphones in mute the speaker. Still silent:
hold HOME while switching on.

### The keys play the wrong notes

Check the octave (OCT− + OCT+), KEYS and CHORD on SEL, and TRANSP.

### A recording is late or early

Turn QUANT on (the REC page), or nudge the steps.

### A scene doesn't change

SCENE LAUNCH (SETTINGS → SEQ) LOOP waits for the longest pattern. Try BAR or NOW.

### The tempo won't change

SYNC follows an outside clock (SETTINGS → MIDI). Set it to INT.

### `VOICE LIMIT` or `CPU OVERLOAD`

The channels share one budget; the quietest or oldest voice fades instead of the sound breaking up. Hold fewer notes,
use a lighter engine than FM6 or SUPER, or shorten releases. SETTINGS → SYSTEM → CPU shows the load.

> The FM-1 times every block of sound and keeps a third of its time spare. An FM6 or SUPER voice costs about ten ANALOG
> ones. It never fades the last few voices: a high load with few notes is the effects'.

### Some sounds are louder than others

Factory sounds are matched by loudness (about −19 LUFS at MASTER half way). A sound you change a lot can drift: use the
channel's level. A sound from the editor or a pack carries its TRIM.

### Protecting your ears

A limiter keeps the output under −1 dBFS. A new sound never jumps in loud: it is held for 3 s near what you just heard.
**HEADPHONE SAFE** (SETTINGS → AUDIO, HP SAFE AUTO) lowers the ceiling to −6 dBFS and the loudness to about −16 LUFS
whenever headphones are in.

### A button's light dims while a key is held

The keys are read through the lights' columns. KEY READ COMP (SETTINGS → SYSTEM 3) keeps them on; if velocity feels
off, try BLANK.

### A computer shows an old name for the FM-1

macOS: Audio MIDI Setup → Window → Show MIDI Studio, delete the greyed-out device, plug it in again.

### A setting seems stuck

Settings save when the FM-1 is quiet: leave two seconds of silence before switching off.

### The sound breaks up

SETTINGS → SYSTEM 2: STALL and PEAK count what happened. Send those numbers with a report.

### Something is badly wrong

Hold REC while switching on and reinstall, or go back to stock (Installing and going back to stock).

## Glossary

| Term | Means |
|---|---|
| ADSR | an envelope's attack, decay, sustain, release (ATK, DEC, SUS, REL) |
| AMP | the volume |
| Cutoff (CUT) | where the filter starts taking the bright part away |
| Resonance (RES) | a peak at the cutoff |
| DEPTH, AMOUNT (AMT) | how far a modulation moves something |
| DEST | what a modulation moves |
| Detune (DTN, DETUNE) | voices a little out of tune, for a thicker sound |
| Envelope (ENV) | a shape over a note's time |
| FINE | a value moved by a tenth of a step |
| Glide (portamento) | the pitch sliding between notes |
| LFO | low-frequency oscillator: a slow, repeating movement |
| Legato (LEG) | a new note moves only the pitch; retrigger (MONO) restarts the envelope |
| Limiter, ceiling | what keeps the output under its top level |
| Loudness, LUFS | how loud a sound is to the ear; 1 LU is 1 dB |
| Mod slot | a source connected to a destination by an amount |
| Motion | knob moves recorded into a pattern |
| Note priority (PRIO) | which held note a mono sound plays |
| Oscillator (OSC) | the tone generator; its WAVE sets the colour |
| POL BI / UNI | a modulation both ways, or up only |
| RETRIG (key sync) | the LFO restarting at each note |
| S&H | sample and hold: a random value each step |
| Slew | a glide that rounds off jumps |
| Spread (SPRD) | voices placed across the stereo |
| Sync | an LFO locked to a note length; dotted ×1.5, triplet ×⅔ |
| Unison (UNI) | several voices a note, detuned and spread |
| Zipper noise | steps heard when a value jumps; the FM-1 glides cutoff, resonance and pan |

## Not yet

User samples, more kits, ties and slides on steps.
