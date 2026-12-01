# Changelog

## 1.0.0

nullwave 1.0: the first stable release, after the 0.1.x betas, tested on real FM-1 units.

- **64 user slots**, up from 32. The new 32 live in flash the update loader leaves alone, so an update keeps them.
- **Pack names.** A sound stored to a user slot remembers the pack it came from. PLAY shows it, dimmed, after the
  sound's name; SAVE USER and PRESETS say it too, and the editor's slot list carries it (PRESETS v2).
- **Backups hold everything.** The editor's user-presets file has all 64 slots with every setting and their pack
  names, and restoring it puts them back; a damaged slot is skipped, not written.
- **BASS LIFT** (SETTINGS > AUDIO 2, on): low notes no longer fade away down the keyboard. On the speaker, which
  can't play the lowest tones, a low note's own overtones are added; in headphones the lows are lifted a little, most at
  the bottom. Sounds with plenty of their own overtones are left nearly as they are, and notes from C4 up are untouched.
- **Headphones are noticed.** The FM-1 now reads its headphone jack: BASS LIFT, SPEAKER LOWCUT and HEADPHONE SAFE
  AUTO work as they say with headphones in (before, the FM-1 always took them for its speaker).
- **A cleaner reverb.** Eight echo lines and four diffusers in floating point, where there were four in 16 bits: no
  distortion at high REV, and it leaves the bass below ~250 Hz dry, as a mix does, so a held bass note no longer
  clicks or warbles in it and low notes no longer clash.
- **A factory sound brings its own modulation.** Picking one after a pack sound, a user slot or another factory sound
  no longer keeps that sound's mod slots.
- **SETTINGS > SYSTEM VERSION** shows the whole version.
- **Sound packs 1.5.0.**
- Everything from the betas: the sound engine that stays inside the FM-1's time on both cores, the levels matched,
  velocity and pressure on all 27 keys, mute and solo from the editor, the installer wizard, the manual in English
  and Spanish.
- Built on the updated nullwave forks of fm1-base and felucca-bsp, with the same update loader as 0.1.5.
- The README says what is in it, what is not yet, where the editor, the emulator, the sound packs and the editor
  protocol are, and how to report a problem.

## 0.1.5

Still a beta: the top row of keys plays as the others do, the editor mutes and solos, and the manual is new, in
English and Spanish.

- **Pressure on the top keys.** Keys 21 to 27 from the left (the top row, read through its LED line, not a converter
  of its own) send aftertouch and drive PRESSURE now; before, they never did.
- **Velocity on the top keys.** A press there waits a few milliseconds for its reading, so it plays at the velocity
  it landed with, never at the fallback of 100.
- **Mute and solo from the editor.** The channel strips' M and S buttons mute and solo the FM-1's channels as GLO's
  keys do (STATE ops 7 and 8, editor_cmds 70:3).
- **A new manual**, at nullwave.cc/fm1/manual/ and in Spanish at /fm1/manual/es/: the FM-1 drawn beside each section,
  lighting what to press, and quick answers for the common tasks.
- The editor: PLAY stops while playing, a beat dot on each step, and the strips keep the channel you picked.

## 0.1.4

0.1.4 is a beta: the sound engine rebuilt to stay inside the FM-1's time, the levels matched, and a new installer.
Play it and tell us what breaks before 1.0.

- **No more CPU overload.** The second core shares the channels with the first, both taking the next channel from
  one queue, while the effects of the stretch before run alongside. FM6 is in whole numbers with its sine table in
  RAM, SUPER's soft clip comes from a table, and the channels render several control blocks at a time so their code
  stays in the cache. With every channel busy (FM6 chords, SUPERSAW, a PHYS arpeggio, a GRAIN pad, a lead and drums)
  the slowest block takes 82 % of its time, where 0.1.3 ran late.
- **A voice pool of 8**, as the FM-1's own firmware, and a voice budget weighed by what each engine costs on the
  FM-1: a note past it takes a tail first, never a held note on another channel.
- **Matched levels.** Factory and pack sounds are matched by loudness, the output 6 dB lower; each sound carries its
  TRIM. HEADPHONE SAFE and the peak limiter reworked: turning MASTER up no longer gets quieter.
- **Notes held from a MIDI keyboard** are no longer cut after a few seconds.
- **Clicks gone** from SAMPLE loops, GRAIN grains, PHYS strings and the end of a sound.
- **Key lights stay on** while a key is read (SETTINGS → SYSTEM 3, KEY READ: COMP); BLANK is the old way.
- **The installer is a five-step wizard** (connect, back up, confirm, install, done), each step moved on by you, and
  it speaks English and Spanish.
- The diagnostics kept for players: STALL, PEAK and CPU. The debugging readouts are gone.
- LFO presets, fine control, mono note memory, and the manual for all of the above.
- **A new identity, FM-1_248**, nullwave's own on The Firmware Hub (it was FM-1_60, which another firmware uses).
  Installing over 0.1.3 works as before; a tool that matches firmwares by identity sees 0.1.4 as new once.

## 0.1.3

- A new fm1 logo on the boot, install and factory-reset screens: the fm1 mark over "nullwave fm1".
- The installer finds the FM-1 again when it comes back from an update as a new USB device, waits longer for it, and
  says what to do if it does not answer.
- The fm1 icons on the installer, emulator, quick start and manual pages.

## 0.1.2

- Over USB the FM-1 now shows as "FM-1" by nullwave, with a serial number of its own (from its chip), so a computer
  sets it up under this name whichever port it is in, and tells two FM-1s apart.
- Over Bluetooth it shows as "nullwave FM-1" and four characters of its own (nullwave FM-1 A1B2).
- The manual says what a computer lists, and how to clear an old name in Audio MIDI Setup on a Mac.

## 0.1.1

The nullwave editor (nullwave.cc/fm1/editor/) now works with the FM-1 over USB.

- The editor follows and controls the FM-1: the transport (PLAY, STOP, REC, the tempo, launching a scene, LOOP or
  SONG), a bar's notes, the scenes and the song's order, the presets, and the settings of SEL KEY, MIDI and the clock.
- SETTINGS → SYSTEM 2 → EDITOR opens the EDITOR page: the knobs set the parameters the editor shows, and the editor
  follows the channel, the preset, SAVE and HOME.
- The FM-1's own rules hold when the editor changes things: a scene launched while playing waits for its point, the
  tempo follows an outside clock, a bar being recorded can't be rewritten.
- The manual describes the editor's page and links the editor; the pages' footers link it too.
- The emulator was listed twice in the pages' footers: once now.
- The editor protocol is in docs/EDITOR-PROTOCOL.md (version 3).

## 0.1.0

First release.
