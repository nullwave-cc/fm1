/* SPDX-License-Identifier: MPL-2.0
 * Copyright (C) 2026 nullwave contributors */
/* The factory sounds that come with modulation of their own (synth.c synth_preset, synth_engine): their LFO 1, ENV 2
 * and slots 1..4 (synth_mod_t), and LFO 2, slots 5..8 and the rest (synth_mod2_t). Loading one sets the channel's
 * modulation to it; loading a sound without one after it puts the default back (a sound with none of its own keeps
 * what the channel had, as before) */
#pragma once

typedef struct {
    uint8_t engine, preset;
    uint8_t lfo_rate, lfo_wave, lfo_sync, lfo_trig;   /* LFO 1, the sound's own */
    int8_t lfo_pit, lfo_flt, lfo_shp;
    synth_mod_t m;
    synth_mod2_t m2;
} factory_mod_t;

#define FM_SLOT(s, d, a) {(s), (d), (a)}
static const factory_mod_t FACTORY_MOD[] = {
    /* SUPER WOBBLE: LFO 2 on the tempo (1/8), a sine from each note, on the cutoff; the velocity opens it more; the
     * wheel speeds the wobble up (its rate, +2 octaves at full) */
    {13, 7, 40, 0, 0, 0, 0, 0, 0,
     {SYN_MOD_VER, {0, 40, 0, 20}, {FM_SLOT(MS_LFO2, MT_CUT, 58), FM_SLOT(MS_VEL, MT_CUT, 16),
                                    FM_SLOT(MS_MW, MT_L2RATE, 32), FM_SLOT(0, 0, 0)}, {0, 0, 0}},
     {{{0, 0, 0}, {0, 0, 0}, {0, 0, 0}, {0, 0, 0}}, 60, 0 | 0 << 3, 0, 0, 6, 0, 10, 0, 0, 0, 0, 0}},
    /* SUPER REESE: LFO 2, a slow drift (0.2 Hz), moves the detune and the cutoff; LFO 1 a touch of vibrato */
    {13, 8, 30, 0, 0, 1, 2, 0, 0,
     {SYN_MOD_VER, {0, 40, 0, 20}, {FM_SLOT(MS_LFO2, MT_E2, 22), FM_SLOT(MS_LFO2, MT_CUT, 14),
                                    FM_SLOT(0, 0, 0), FM_SLOT(0, 0, 0)}, {0, 0, 0}},
     {{{0, 0, 0}, {0, 0, 0}, {0, 0, 0}, {0, 0, 0}}, 56, 7 | 1 << 3, 0, 0, 0, 0, 40, 0, 0, 0, 0, 0}},
    /* SUPER DRIFT PAD: each note its own: LFO 1 (POLY, DRIFT) wanders its pitch a little, LFO 2 (POLY, a smooth
     * random, slow) moves its cutoff and its pan; ENV 2 swells the shape */
    {13, 9, 34, 7, 0, 0, 3, 0, 0,
     {SYN_MOD_VER, {90, 100, 60, 90}, {FM_SLOT(MS_LFO2, MT_CUT, 20), FM_SLOT(MS_LFO2, MT_PAN, 36),
                                       FM_SLOT(MS_ENV2, MT_SHP, 18), FM_SLOT(0, 0, 0)}, {0, 0, 0}},
     {{{0, 0, 0}, {0, 0, 0}, {0, 0, 0}, {0, 0, 0}}, 40, 5 | 1 << 6, 0, 30, 0, 0, 30, 0, 0, 1, 0, 0}},
};
