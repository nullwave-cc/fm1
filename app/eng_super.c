/* SPDX-License-Identifier: MPL-2.0
 * Copyright (C) 2026 nullwave contributors */
/* SUPER: stacks of detuned oscillators through a 24 dB low-pass, in the engine interface (felucca_engine.h), written for
 * nullwave. WAVE picks the stack: SAW, SQR, TRI (seven oscillators, spread by DTN, the outer six at MIX against the
 * middle one), or a single shape that the shape modulation moves (a mod slot's SHP target, the LFO's SHP, ENV's SHP):
 * PULSE (its width), SYNC (a saw synced to the note, its ratio) and MORPH (saw, then square, then triangle). SHAPE sets
 * where that sits. DRIFT lets each oscillator wander a little, slowly, as old hardware does; SUB adds a square an
 * octave down. CUT and RES are the filter (four one-pole stages, the last fed back), CUT moved by the filter's
 * modulation (ENV's and the slots' CUT).
 * The oscillators are integer phases (the outer ones without band-limiting: they are detuned and mixed under the
 * middle one, which is band-limited, polyBLEP); the filter is floating point. State: sup[][] (beside the voice),
 * its phases, the filter's four stages, each oscillator's drift. */
#define SUP_N 7
static const char *const N_SUPER_WAVE[] = {"SAW", "SQR", "TRI", "PULSE", "SYNC", "MORPH", 0};
static const float SUP_SPREAD[SUP_N] = {0.0f, -1.0f, 1.0f, -0.62f, 0.62f, -0.31f, 0.31f};   /* each one's share of DTN */
static struct {
    uint32_t ph[SUP_N], sub, sync;
    float y[4], drift[SUP_N];
    int32_t rnd;
} sup[NPART][4];                         /* (its four voices' state: the engine's poly) */

static void super_note_on(track_t *t, voice_t *v)
{
    uint32_t ch = (uint32_t)(t - trk), k = (uint32_t)(v - t->v) % 4u, i;
    sup[ch][k].rnd = (int32_t)(v->age * 2654435761u) | 1;
    for (i = 0; i < SUP_N; i++) {        /* each oscillator from a phase of its own (spread, the stack never starts as
                                          * one), give or take a little each note: alive, yet each note as loud as the
                                          * last (fully free phases let the stack add or cancel: 2 .. 6 dB note to note) */
        static const uint32_t SPREAD[SUP_N] = {0x00000000u, 0x9E3779B9u, 0x3C6EF372u, 0xDAA66D2Bu, 0x78DDE6E4u,
                                               0x1715609Du, 0xB54CDA56u};   /* (i x the golden ratio, a turn) */
        sup[ch][k].ph[i] = SPREAD[i] + (noise32(&sup[ch][k].rnd) >> 6);   /* (+- 1/128 of a cycle) */
    }
    for (i = 0; i < 4u; i++)
        sup[ch][k].y[i] = 0.0f;
    for (i = 0; i < SUP_N; i++)          /* (DRIFT's wander from the middle each note: one note's walk does not carry
                                          * the next note's tuning, and its level, somewhere else) */
        sup[ch][k].drift[i] = 0.0f;
}

static inline float sup_blep(float t, float dt, float idt)   /* the polyBLEP residual at phase t (0..1), step dt
                                          * (idt: 1 / dt, a block's: no divide a sample) */
{
    if (t < dt) {
        t *= idt;
        return t + t - t * t - 1.0f;
    }
    if (t > 1.0f - dt) {
        t = (t - 1.0f) * idt;
        return t * t + t + t + 1.0f;
    }
    return 0.0f;
}

static void super_render(track_t *t, voice_t *v, int32_t *out, uint32_t n, const vmod_t *m)
{
    uint32_t ch = (uint32_t)(t - trk), k = (uint32_t)(v - t->v) % 4u, i, j;
    int32_t wave = clamp(t->p[P_E0], 0, 5), dtn = clamp(t->p[P_E1], 0, 127), mixp = clamp(t->p[P_E2], 0, 127);
    int32_t shp = clamp(t->p[P_E3] + ((m->shape - (64 << 8)) >> 8), 0, 127);   /* (SHAPE, moved by the modulation) */
    int32_t cut = clamp(t->p[P_E4] * 256 + m->cutoff, 0, 127 << 8), res = clamp(t->p[P_E5], 0, 127);
    int32_t drift = clamp(t->p[P_E6], 0, 127), subl = clamp(t->p[P_E7], 0, 127);
    uint32_t inc[SUP_N], nosc = wave <= 2 ? SUP_N : 3u, sinc = m->inc >> 1, w;
    float side = (float)mixp / 127.0f, norm, fc, g, fb = (float)res / 127.0f * 3.6f, dt = (float)m->inc / 4294967296.0f;
    float sh = (float)shp / 127.0f, subg = (float)subl / 127.0f * 0.7f, pdc, idt = dt > 0.0f ? 1.0f / dt : 0.0f;
    for (j = 0; j < nosc; j++) {         /* each one's pitch: its share of DTN (up to ~ +-60 cents), its drift */
        float d = sup[ch][k].drift[j];
        if (drift) {                     /* (a slow random walk, a block at a time, pulled back to the middle) */
            d += ((float)((int32_t)(noise32(&sup[ch][k].rnd) >> 20) - 2048) / 2048.0f) * 0.02f - d * 0.01f;
            sup[ch][k].drift[j] = d;
        }
        inc[j] = (uint32_t)((float)m->inc * fm_exp2f((SUP_SPREAD[j] * (float)dtn * 0.6f + d * (float)drift * 0.12f)
                                                      / 1200.0f));
    }
    norm = 1.0f / (1.0f + side * (float)(nosc - 1u) * 0.55f);
    fc = 30.0f * fm_exp2f((float)cut / (127.0f * 256.0f) * 9.4f);   /* 30 Hz .. ~20 kHz */
    g = fm_minf(0.95f, 6.2831853f * fc / (float)FS);
    w = (uint32_t)(0.05f + sh * 0.9f > 0.95f ? 0.95f * 4294967295.0f : (0.05f + sh * 0.9f) * 4294967295.0f);
    pdc = 2.0f * ((float)w / 4294967296.0f) - 1.0f;   /* (PULSE: its mean, taken off, so a narrow pulse has no DC) */
    uint32_t ph[SUP_N], sync = sup[ch][k].sync, sub = sup[ch][k].sub;   /* (the voice's state in locals for the
                                          * block: held in registers, not stored and reloaded every sample) */
    float yv[4];
    memcpy(ph, sup[ch][k].ph, sizeof ph);
    memcpy(yv, sup[ch][k].y, sizeof yv);
    for (i = 0; i < n; i++) {
        float x = 0.0f, y;
        if (wave <= 1) {                 /* SAW, SQR (most of the sounds): the six outer ones summed in whole numbers,
                                          * one conversion a sample (the FM-1's float unit is slow); the middle one as
                                          * before (SAW: band-limited) */
            uint32_t p0 = ph[0] += inc[0];
            int64_t acc = 0;
            float tt = (float)p0 / 4294967296.0f, o;
            for (j = 1; j < SUP_N; j++) {
                uint32_t p = ph[j] += inc[j];
                acc += wave ? (p < 0x80000000u ? 2147483647 : -2147483647) : (int32_t)(p - 0x80000000u);
            }
            o = wave ? (p0 < 0x80000000u ? 1.0f : -1.0f) : tt * 2.0f - 1.0f - sup_blep(tt, dt, idt);
            x = o + (float)(int32_t)(acc >> 3) * (side * (8.0f / 2147483648.0f));   /* (/8: 32 bits, no 64-bit float call) */
        } else
        for (j = 0; j < nosc; j++) {
            uint32_t p = ph[j] += inc[j];
            float o, tt = (float)p / 4294967296.0f;
            switch (wave) {
            case 1: o = p < 0x80000000u ? 1.0f : -1.0f; break;                          /* SQR */
            case 2: o = tt < 0.5f ? tt * 4.0f - 1.0f : 3.0f - tt * 4.0f; break;          /* TRI */
            case 3: o = (p < w ? 1.0f : -1.0f) - pdc; break;                           /* PULSE: SHAPE the width */
            case 4:                                                                     /* SYNC: a saw reset each cycle */
                if (j == 0u) {
                    sync += (uint32_t)((float)inc[0] * (1.0f + sh * 3.0f));
                    if (p < inc[0])      /* (the note's cycle begins again: so does the synced saw) */
                        sync = 0;
                    o = (float)sync / 2147483648.0f - 1.0f;
                } else
                    o = tt * 2.0f - 1.0f;
                break;
            case 5: {                                                                   /* MORPH: saw, square, tri */
                float saw = tt * 2.0f - 1.0f, sq = p < 0x80000000u ? 1.0f : -1.0f;
                float tri = tt < 0.5f ? tt * 4.0f - 1.0f : 3.0f - tt * 4.0f;
                o = sh < 0.5f ? saw + (sq - saw) * sh * 2.0f : sq + (tri - sq) * (sh - 0.5f) * 2.0f;
                break;
            }
            default:                                                                    /* SAW: the middle band-limited */
                o = tt * 2.0f - 1.0f;
                if (j == 0u)
                    o -= sup_blep(tt, dt, idt);
                break;
            }
            x += j ? o * side : o;
        }
        x *= norm;
        if (subg > 0.0f) {               /* SUB: a square an octave down */
            sub += sinc;
            x += (sub < 0x80000000u ? subg : -subg);
        }
        /* the filter: four one-pole stages, the last fed back (RES), softly clipped */
        x -= fb * yv[3];
        {                                /* (tanh from the table, as Felucca's softclip: its exp and divide a sample
                                          * were a third of SUPER's time on the FM-1; past 2 it holds, as the table) */
            float a = fm_fabsf(x) * 128.0f;
            int32_t i = (int32_t)a;
            float t;
            if (i >= 256) {              /* (past 2, rare: tanh's tail, 1 - 2 e^-2x, near enough without its exp) */
                float d = (a - 256.0f) * (1.0f / 128.0f);
                t = 32768.0f - (32768.0f - (float)TANH_Q15[256]) / (1.0f + 2.0f * d + 2.0f * d * d);
            } else
                t = (float)TANH_Q15[i] + (float)(TANH_Q15[i + 1] - TANH_Q15[i]) * (a - (float)i);
            x = x < 0.0f ? t * (-1.0f / 32768.0f) : t * (1.0f / 32768.0f);
        }
        yv[0] += g * (x - yv[0]);
        yv[1] += g * (yv[0] - yv[1]);
        yv[2] += g * (yv[1] - yv[2]);
        yv[3] += g * (yv[2] - yv[3]);
        y = yv[3] * (1.0f + fb * 0.6f);
        out[i] += voice_amp((int32_t)fm_clampf(y * 26000.0f, -32767.0f, 32767.0f), m, i);
    }
    memcpy(sup[ch][k].ph, ph, sizeof ph);   /* (the state back) */
    memcpy(sup[ch][k].y, yv, sizeof yv);
    sup[ch][k].sync = sync;
    sup[ch][k].sub = sub;
}

static const preset_t SUPER_PRESETS[] = {
    /*                     WAVE DTN MIX SHAPE CUT RES DRIFT SUB */
    {.name = "SUPERSAW", .e = {0, 60, 90, 64, 100, 20, 20, 0}, .env = {6, 70, 110, 60}, FX(0, 30, 25, 50)},
    {.name = "HOOVER", .e = {0, 110, 127, 64, 85, 40, 40, 60}, .env = {10, 70, 100, 50}, .mono = 1},
    {.name = "SQR PAD", .e = {1, 40, 80, 64, 70, 10, 30, 0}, .env = {70, 80, 110, 90}, FX(0, 50, 20, 70)},
    {.name = "PWM PAD", .e = {3, 20, 60, 40, 80, 10, 25, 0}, .env = {60, 80, 110, 90}, .fenv = 0, FX(0, 40, 20, 70)},
    {.name = "SYNC LEAD", .e = {4, 10, 30, 60, 110, 20, 10, 30}, .env = {2, 70, 100, 40}, .mono = 1},
    {.name = "MORPH KEYS", .e = {5, 15, 40, 30, 90, 15, 15, 0}, .env = {2, 60, 70, 40}},
    {.name = "TRI BASS", .e = {2, 8, 30, 64, 70, 30, 5, 80}, .env = {0, 60, 90, 20}, .mono = 1},
    /* the modulation's (synth.c FACTORY_MOD: LFO 2 and the slots): a wobble on the tempo, a slowly moving reese, a pad
     * each of whose notes drifts on its own */
    {.name = "WOBBLE", .e = {0, 30, 50, 64, 45, 75, 10, 90}, .env = {0, 64, 127, 20}, .mono = 1, FX(25, 0, 0, 15)},
    {.name = "REESE", .e = {0, 26, 110, 64, 60, 30, 20, 70}, .env = {2, 64, 120, 30}, .mono = 1, FX(15, 20, 0, 25)},
    {.name = "DRIFT PAD", .e = {0, 50, 85, 64, 70, 20, 60, 0}, .env = {70, 80, 110, 100}, FX(0, 50, 30, 90)},
};

static const engine_t ENG_SUPER = {
    .name = "SUPER",
    .page_title = {"STACK", "FILTER"},
    .edit = {{"WAVE", F_ENUM, 0, 5, 0, N_SUPER_WAVE, 0}, {"DTN", F_PCT, 0, 127, 60, 0, 0},
             {"MIX", F_PCT, 0, 127, 90, 0, 0}, {"SHAPE", F_PCT, 0, 127, 64, 0, 0},
             {"CUT", F_PCT, 0, 127, 100, 0, 0}, {"RES", F_PCT, 0, 127, 20, 0, 0},
             {"DRIFT", F_PCT, 0, 127, 20, 0, 0}, {"SUB", F_PCT, 0, 127, 0, 0, 0}},
    .presets = SUPER_PRESETS,
    .npresets = NELEM(SUPER_PRESETS),
    .knob = {P_E0, P_E1, P_E2, P_E3},
    .poly = 4,                           /* (seven oscillators a voice: four voices at most) */
    .note_on = super_note_on,
    .render = super_render,
};
