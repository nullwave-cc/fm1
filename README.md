<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logotype-dark.svg">
    <img src="assets/logotype-light.svg" width="420" alt="nullwave">
  </picture>
</p>

# nullwave for the FM-1

A groovebox firmware for the M-VAVE FM-1 where no channel is fixed. Any of the six can be a synth, a drum kit or a
sampler, so you can run two kits or six synths, and each one loops its own length, from 1 to 8 bars. Build scenes from
them and launch them live, then chain the scenes into songs.

**Version 1.0.0**, the current release. It is tested on real FM-1 units, not only in the emulator. Install it from the browser at
[nullwave.cc/fm1/installer](https://nullwave.cc/fm1/installer/), then follow the
[quick start](https://nullwave.cc/fm1/quick-start/). [CHANGELOG.md](CHANGELOG.md) lists what is in each version;
the 0.1.x releases before 1.0 were betas.

| | |
| --- | --- |
| Installer | [nullwave.cc/fm1/installer](https://nullwave.cc/fm1/installer/) (English and Spanish) |
| Quick start | [nullwave.cc/fm1/quick-start](https://nullwave.cc/fm1/quick-start/) |
| Manual | [English](https://nullwave.cc/fm1/manual/), [Spanish](https://nullwave.cc/fm1/manual/es/); sources [MANUAL.md](app/docs/MANUAL.md), [MANUAL.es.md](app/docs/MANUAL.es.md) |
| Editor | [nullwave.cc/fm1/editor](https://nullwave.cc/fm1/editor/), the FM-1's sounds, patterns, scenes and songs from the browser, its backups made and put back ([nullwave-cc/fm1-editor](https://github.com/nullwave-cc/fm1-editor)) |
| Emulator | [nullwave.cc/fm1/emulator](https://nullwave.cc/fm1/emulator/), this firmware running in the browser |
| Sound packs | [nullwave-cc/soundbank](https://github.com/nullwave-cc/soundbank): Ochre, Gunmetal, Parallax and Rainlight, sent to the FM-1 from the editor's Library |
| Editor protocol | [docs/EDITOR-PROTOCOL.md](docs/EDITOR-PROTOCOL.md), how a program reads and changes the FM-1 over USB |

## What's in it

- Six equal channels, each a synth, a drum kit or a sampler, with its own patterns (1 to 8 bars, its own step size),
  MIDI channel, level, pan and sends. All six share a pool of eight voices; DRUM and SLICE hits apart.
- Loop recording from the keys, step editing, recorded knob moves, scenes launched live, songs chained from them.
- Fourteen instruments: ANALOG, FM6 (six operators, 32 algorithms), PHASE, LOFI, TRIO, WHEEL, NOISE, SUPER (supersaw
  stacks), SAMPLE, SLICE, GRAIN, VOICE (formants), PHYS (physical models) and DRUM.
- Two envelopes, two LFOs (each MONO or per note) and eight mod slots on every channel.
- 64 user sound slots, each keeping every setting of its sound (its modulation, both LFOs, its FM6 patch, its
  name); the editor backs all of them up and puts them back.
- Delay, reverb and chorus sends, drive, fold, crush and an insert per channel, DUCK (sidechain) and punch-in effects
  on the master.
- Scales and chords on the keys, the keys lit by the scale.
- Velocity and pressure from all 27 keys.
- MIDI in and out over USB and Bluetooth, MIDI in and clock over TRS; the editor over USB.
- The second core shares the sound's work with the first, so every channel can play at once without running late.

## Tested on a real FM-1

Each release is played and installed on a real FM-1, not only in the emulator or the host simulator: installed with
the browser installer, the six channels played at once, the keys' velocity and pressure and the lights checked, and
the sound engine's load measured on the unit itself. The host tests (`tests/run_tests.sh`) run before every build.

## Not yet

An audio looper, a wavetable engine, a master compressor, a control mode for music apps, time signatures other than
4/4, user samples, more kits, and ties and slides on steps.

## Reporting a problem

Open an issue at [github.com/nullwave-cc/fm1/issues](https://github.com/nullwave-cc/fm1/issues) with the version (SETTINGS →
SYSTEM shows it), what you did and what happened. If the FM-1 crashed, keep it switched on, connect it by USB and use
**Report a problem** at the bottom of the [installer](https://nullwave.cc/fm1/installer/#report): it reads the crash
record, which survives a restart but not switching off. Paste it into the issue.

## Layout

| Path | What |
| --- | --- |
| `app/` | The firmware: UI, sequencer, sound engine, projects, MIDI |
| `base/` | [nullwave-cc/fm1-base](https://github.com/nullwave-cc/fm1-base/tree/nullwave) (submodule, branch `nullwave`): nullwave's fork of [fm1-base](https://github.com/charlesvestal/fm1-base), with the key-light compensation, the top row's pressure and velocity, the installer in English and Spanish and the emulator's phone layout. Its `bsp/` is [nullwave-cc/felucca-bsp](https://github.com/nullwave-cc/felucca-bsp/tree/nullwave) (branch `nullwave`), a fork of [felucca-bsp](https://github.com/hugelton/felucca-bsp) |
| `engines/felucca/` | [Felucca-Engines](https://github.com/hugelton/Felucca-Engines) (submodule) |
| `tests/` | Host tests |
| `fmhub.json` | The card on [The Firmware Hub](https://thefirmwarehub.com/) |

The firmware's identity is FM-1_248 (a release: FM-1_248 and its version's digits, 1.0.0 is FM-1_248010000).

## Build

    git clone --recursive https://github.com/nullwave-cc/fm1
    ./build.sh --host               # the host simulator, no toolchain needed
    sh tests/run_tests.sh           # host tests, with the docs check
    ./build.sh --setup              # once: the pinned JieLi toolchain and SDK files
    ./build.sh                      # the FM-1 package: app/build/nullwave.fwsc
    ./build.sh --web                # the browser emulator

Releases are made with nullwave's dev tool (`./nw release`): the tests, the package, the pages on nullwave.cc and the
editor in one run.

## Install

From the browser: [nullwave.cc/fm1/installer](https://nullwave.cc/fm1/installer/). From a terminal, or to go back to
the stock firmware: [docs/INSTALL.md](docs/INSTALL.md). Back up the FM-1 first.

## Licence

MPL-2.0, see [LICENSE](LICENSE). Credits for the parts this is built on are in [CREDITS.md](CREDITS.md).

M-VAVE and FM-1 are trademarks of their owners. nullwave is not affiliated with M-VAVE.
