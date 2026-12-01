#!/bin/sh
# SPDX-License-Identifier: MPL-2.0
# Host tests: build the host simulator and run every script in app/tests.
set -e
cd "$(dirname "$0")/.."
./build.sh --host
for t in app/tests/basic.txt app/tests/companion.txt app/tests/engines.txt app/tests/mvp.txt app/tests/graphs.txt app/tests/midi.txt app/tests/seqviews.txt app/tests/layout.txt app/tests/fm6.txt app/tests/buttons.txt app/tests/idle.txt app/tests/glo.txt app/tests/chords.txt app/tests/recmodes.txt app/tests/legends.txt app/tests/logo.txt app/tests/names.txt app/tests/replace.txt app/tests/views.txt app/tests/keys.txt app/tests/modulation.txt app/tests/usernames.txt app/tests/silence.txt app/tests/settings_reset.txt app/tests/factory_reset.txt app/tests/stress.txt app/tests/battery.txt app/tests/chord_mode.txt app/tests/chain_entry.txt app/tests/song_rec.txt app/tests/drone.txt app/tests/editor.txt app/tests/editor_push.txt app/tests/save_quiet.txt app/tests/stack.txt app/tests/lfo_ui.txt app/tests/motion.txt app/tests/motion_mode.txt app/tests/lfo_dot.txt app/tests/fine.txt app/tests/mono.txt app/tests/keylights.txt; do
    echo "== $t"
    app/build/host/nullwave_host "$t" app/build/host
done
echo "== app/tests/installed.txt (a new build's first start)"
NW_FRESH=1 app/build/host/nullwave_host app/tests/installed.txt app/build/host
echo "== the editor's way in (the companion: parameters, the preset file)"
python3 tests/editor_test.py
echo "== the editor's views (0x70..0x73)"
python3 tests/editor_views_test.py
echo "== the names a computer sees (USB, Bluetooth)"
python3 tests/device_names_test.py
echo "== the installer finds an FM-1 back from an update on a new device"
python3 tests/installer_reconnect_test.py
echo "== every factory sound as loud as the others (LUFS), the limiter light"
python3 tests/loudness_test.py
echo "== a factory sound brings its own modulation, never the sound's before"
python3 tests/factory_mod_test.py
echo "== BASS LIFT: low notes heard on the speaker, headphones as they are"
python3 tests/bass_lift_test.py
echo "== ear safety: a sound change never jumps, the ceiling, HEADPHONE SAFE"
python3 tests/safety_test.py
echo "== a held note never clicks (every sustained factory sound)"
python3 tests/click_test.py
python3 tests/cpu_test.py
echo "== the factory sounds' levels and DC (rendered on the host)"
python3 tests/sound_levels_test.py
echo "== the modulation: LFO 2, the eight slots, the curves, the song's version 6, the cost"
python3 tests/modulation_test.py
echo "== every factory sound's level across the keyboard (C1..C6, a kit's pads)"
python3 tests/keyboard_levels_test.py
echo "== a knob's moves glided: no steps heard (CUT, the engine's cutoff, PAN; FINE; the LFO's RATE)"
python3 tests/zipper_test.py
echo "== a PRESET is a start: each LFO value turned changes its picture and the sound"
python3 tests/lfo_tweak_test.py
echo "== the LFO picture's dot where the sound is (0.1 .. 20 Hz, synced): within half a frame"
python3 tests/lfo_latency_test.py
echo "== does each control change the sound (every engine's first sound, each control at its ends)"
python3 tests/audible_test.py
echo "== the factory reset over the companion (the installer's way)"
python3 tests/factory_test.py
echo "== the chord names (app/chords.c)"
cc -o app/build/host/chord_test tests/chord_test.c
app/build/host/chord_test
echo "== the manual against the firmware"
python3 tools/doc_check.py
