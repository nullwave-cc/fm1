/* SPDX-License-Identifier: MPL-2.0
 * Copyright (C) 2026 nullwave contributors */
/* nullwave's sound (synth.h): the host of the six Felucca-Engines engines (engines/felucca/src, MIT, Leo Kuroshita,
 * Hügelton Instruments) and nullwave's own engines: FM6 (eng_fm6.c), SAMPLE, GRAIN, SLICE (eng_sample.c), VOICE
 * (eng_voice.c), PHYS (eng_phys.c), DRUM (eng_drum.c): thirteen in all.
 * One translation unit with them, as felucca_engine.h asks: our definitions, the header, the tables (fe_tables.h, from
 * engines/felucca/tools/gen_engine_tables.py at 44.1 kHz), dsp.c, the engines.
 *
 * Per channel: a track_t (the engine's parameters and NVOICE voices), the voices' ADSR (once per CTL block), the
 * velocity's loudness, the envelope's amount on the cutoff, then the channel's filter, its level and pan, and its
 * sends. The render works in CTL blocks: the queue's notes, then each channel's voices into its buffer, the channels
 * panned into the mix and sent to the delay and the reverb, those added, the master and a soft limit. */
#include <stdint.h>
#include <stddef.h>
#include "fastmath.h"
#define memset __builtin_memset        /* (no string.h for the FM-1: the chip's own memset / memcpy, bsp chip/libc.c) */
#define memcpy __builtin_memcpy
#include "synth.h"
#ifndef PLAT_POOL                        /* (plat.h's: the pool's RAM, for what is not in the way of the main RAM) */
#if defined PLAT_HOST
#define PLAT_POOL
#else
#define PLAT_POOL __attribute__((section(".pool")))
#endif
#endif
extern uint32_t plat_ms(void);
extern uint32_t plat_core(void);         /* (plat.h: 0 the first core, 1 the second, running a job) */
#if FM1B_CPU2
extern int plat_cpu2_on(void);
extern int plat_cpu2_run(void (*fn)(uint32_t), uint32_t arg);
extern int plat_cpu2_wait(void);
extern void plat_cpu2_sync(void);
extern int plat_cpu2_busy(void);
#endif
#ifndef PLAT_RAM_CODE                    /* (plat.h's, which this unit does not include: a hot loop run from RAM) */
#ifdef PLAT_HOST
#define PLAT_RAM_CODE
#else
#define PLAT_RAM_CODE __attribute__((section(".app_ram")))
#endif
#endif
#ifdef PLAT_HOST
#define PLAT_POOL
#else
#define PLAT_POOL __attribute__((section(".pool")))
#endif

/* ------------------------------------------------- the engines' host part --- */
#define NVOICE 6
#define NPART NCH
#include "fe_tables.h"
#include "felucca_engine.h"

enum { P_ATK, P_REL, P_FTYPE, P_E0, P_E1, P_E2, P_E3, P_E4, P_E5, P_E6, P_E7, P_DEC, P_SUS, P_COUNT };
_Static_assert(P_COUNT == SYN_NPARAM, "synth.h SYN_NPARAM");
typedef struct track {
    int16_t p[P_COUNT];
    voice_t v[NVOICE];
    uint8_t ext[16];                     /* the sound's ext: an engine's extras (DRUM: its lanes' levels) */
    uint8_t lmute;                       /* DRUM: the lanes muted (EDIT held, a black key): they play on, unheard */
} track_t;
static track_t trk[NPART];

#include "dsp.c"
#include "eng_analog.c"
#include "eng_lofi.c"
#include "eng_trio.c"
#include "eng_wheel.c"
#include "eng_noise.c"
#include "eng_phase.c"
#include "eng_fm6.c"
#include "eng_sample.c"
#include "eng_voice.c"
#include "eng_phys.c"
#include "eng_drum.c"
#include "eng_super.c"

/* the fourteen engines, by number (kept in songs and presets: a new one goes at the end); PRESETS lists them in
 * KIND_ORDER */
static const engine_t *const ENGINES[] = {&ENG_ANALOG, &ENG_FM6, &ENG_PHASE, &ENG_LOFI, &ENG_SAMPLE, &ENG_VOICE,
                                          &ENG_TRIO, &ENG_WHEEL, &ENG_GRAIN, &ENG_PHYS, &ENG_NOISE, &ENG_SLICE,
                                          &ENG_DRUM, &ENG_SUPER};
enum { E_ANALOG, E_FM6, E_PHASE, E_LOFI, E_SAMPLE, E_VOICE, E_TRIO, E_WHEEL, E_GRAIN, E_PHYS, E_NOISE, E_SLICE, E_DRUM,
       E_SUPER };
#define NENG ((uint32_t)NELEM(ENGINES))
#include "factory_levels.h"


/* ------------------------------------------------------------- the state --- */
static sound_t snd[NCH];                 /* the main loop's: what each channel plays */
static int16_t ovr[NCH][SP_N];           /* the sequencer's locks (OVR_NONE: none) */
static uint8_t ovr_any[NCH] = {1, 1, 1, 1, 1, 1};   /* (a lock may be set on the channel: the render looks; none found,
                                          * it stops looking until one is set) */
#define OVR_NONE 0x7FFF
static uint8_t run_eng[NCH];             /* the render's: the engine each track runs (a change resets it) */
static int32_t last_amp[NCH][NVOICE];    /* each voice's amplitude at the end of the last block (the ramp) */
static uint8_t prs_to[NCH][NVOICE];      /* each held voice's pressure, as it came in */
static int32_t prs_now[NCH][NVOICE];     /* and glided to, a block at a time (x 256) */
static uint8_t prs_mode = PRS_BOTH;
static uint32_t vage;

/* the envelope's times, per parameter value: attack's step a tick (Q24), decay's / release's share a tick (Q15) */
static int32_t atk_step[128];
static int32_t fall_k[128];              /* Q15 */
static int32_t vel_gain[128];            /* Q15, the loudness of a velocity */

/* notes from the main loop and the sequencer to the render */
#define QN 128u
static struct { uint8_t on, ch, note, vel; } q[QN];   /* on: 0 off, 1 on, 2 pressure (vel), 3 channel off */
static volatile uint32_t q_w, q_r;
static volatile uint8_t all_off, silence;
static uint8_t vuni[NCH][NVOICE];        /* a voice of a UNI stack (its level a third down: the stack as one) */
static int16_t shed_q[NPART][NVOICE];     /* a voice being shed: its fade, Q15 (32767: not) */
static volatile uint32_t budget_sheds;    /* voices the budget faded (the screen says VOICE LIMIT) */
static uint32_t prot[NCH][4];            /* notes held on purpose (drones, HOLD): faded last by the budget, bit note */
void synth_protect(uint32_t ch, uint32_t note, int on)
{
    ch %= NCH;
    note &= 127u;
    if (on)
        prot[ch][note >> 5] |= 1u << (note & 31u);
    else
        prot[ch][note >> 5] &= ~(1u << (note & 31u));
}
uint32_t synth_budget_sheds(void) { return budget_sheds; }

/* --------------------------------------------------------------- tables --- */
static void times_init(void)
{
    uint32_t p;
    for (p = 0; p < 128u; p++) {
        float x = (float)p / 127.0f;
        float ms = 1.0f + 4000.0f * x * x * x;                  /* 1 ms .. 4 s, most of the range below a second */
        float ticks = ms * (float)FS / 1000.0f / (float)CTL;
        if (ticks < 1.0f)
            ticks = 1.0f;
        atk_step[p] = (int32_t)((float)(1 << 24) / ticks);
        fall_k[p] = (int32_t)(32768.0f * fm_minf(1.0f, 4.6f / ticks));   /* ~1 % left after the time */
        if (fall_k[p] < 1)
            fall_k[p] = 1;
    }
}

void synth_vel_sens(int32_t sens)
{
    /* a floor (a soft press is quieter, never near silent), then the curve: + lifts the soft presses */
    float gamma = 1.0f - 0.13f * (float)clamp(sens, -5, 5), floor = 0.25f;
    uint32_t v;
    vel_gain[0] = 0;
    for (v = 1; v < 128u; v++) {
        float g = floor + (1.0f - floor) * fm_powf((float)v / 127.0f, gamma);
        vel_gain[v] = (int32_t)(g * 32767.0f);
    }
}

/* ---------------------------------------------------------- the sounds --- */
static const param_desc_t D_ATK = {"ATK", F_TIME, 0, 127, 0, 0, 0};
static const param_desc_t D_REL = {"REL", F_TIME, 0, 127, 20, 0, 0};
static const param_desc_t D_DEC = {"DEC", F_TIME, 0, 127, 40, 0, 0};
static const param_desc_t D_SUS = {"SUS", F_PCT, 0, 127, 100, 0, 0};
static const char *const N_FTYPE[] = {"LP", "BP", "HP"};
static const param_desc_t D_FTYPE = {"TYPE", F_ENUM, 0, 2, 0, N_FTYPE, 0};
/* the sound's other values: where they are in sound_t and what they are */
static const char *const N_VCE[] = {"POLY", "MONO", "LEG", "UNI"};
static const char *const N_FLT[] = {"OFF", "LP", "HP", "BP"};
static const char *const N_INS[] = {"OFF", "SOFT", "HARD", "FOLD", "FUZZ", "CRUSH", "PHASR", "FLANG", "CHOR"};
static const char *const N_SLC[] = {"OFF", "GATE", "STUT"};
static const char *const N_SLCR[] = {"1/8", "1/16", "1/32", "8T", "16T", "32T"};
static const char *const N_WAVE[] = {"SINE", "TRI", "SAW", "SQUARE", "S&H", "S&G", "SAW DN", "DRIFT"};   /* RND: a smooth
                                         * random; SAW-: falling; DRIFT: a slow random walk */
#define NSYNC 28u                        /* SYNC's values: OFF, then 4/1 .. 1/64 straight, dotted and triplet */
static const char *const N_LSYNC[NSYNC] = {"OFF", "4/1", "2/1", "1/1", "1/2", "1/4", "1/8", "1/8T", "1/16", "1/16T",
                                           "1/32", "1/2.", "1/4.", "1/8.", "1/16.", "1/2T", "1/4T", "1/32T", "4/1.",
                                           "4/1T", "2/1.", "2/1T", "1/1.", "1/1T", "1/32.", "1/64", "1/64.", "1/64T"};
                                         /* (. dotted, T triplet; the values kept from release to release, new ones at
                                          * the end: a knob goes through them in SYNC_ORDER, slow to fast) */
static const uint8_t SYNC_ORDER[NSYNC] = {0, 18, 1, 19, 20, 2, 21, 22, 3, 23, 11, 4, 15, 12, 5, 16, 13, 6, 7, 14, 8, 9,
                                          24, 10, 17, 26, 25, 27};
static const char *const N_TRIG[] = {"RETRIG", "FREE", "ONESHOT"};   /* NOTE: from its start each note; FREE: it runs on;
                                         * ONCE: one cycle from the note, then held */
static const char *const N_POL[] = {"BI", "UNI"};   /* (MOVES: both ways from where it is set, or only up) */
static const char *const N_GLMOD[] = {"RATE", "TIME"};
static const char *const N_PRIO[] = {"LAST", "LOW", "HIGH"};
static const char *const N_ALLOC[] = {"ROT", "REUSE"};
static const char *const N_ARP[] = {"OFF", "UP", "DN", "UPDN", "RND", "ORD", "REPEAT", "DNUP", "UP+8", "CONV", "DIVG",
                                    "PINKY", "THUMB", "WALK", "CHORD"};
static const char *const N_ARATE[] = {"1/4", "1/8", "1/8T", "1/16", "1/16T", "1/32"};
static const char *const N_ORD[] = {"NOTE", "PLAY"};
static const char *const N_OFFON[] = {"OFF", "ON"};
#define SOFF(f) ((uint16_t)offsetof(sound_t, f))
static const struct { uint16_t off; uint8_t sgn; param_desc_t d; } SPX[SP_X0 - SP_FENV] = {
    [SP_FENV - SP_FENV] = {SOFF(fenv), 1, {"FLT", F_INT, -64, 63, 0, 0, 0}},
    [SP_MONO - SP_FENV] = {SOFF(mono), 0, {"VCE", F_ENUM, 0, 3, 0, N_VCE, 0}},
    [SP_FLT - SP_FENV] = {SOFF(flt), 0, {"FILTER", F_ENUM, 0, 3, 0, N_FLT, 0}},
    [SP_CUT - SP_FENV] = {SOFF(cut), 0, {"CUT", F_INT, 0, 127, 127, 0, 0}},
    [SP_RES - SP_FENV] = {SOFF(res), 0, {"RES", F_INT, 0, 127, 0, 0, 0}},
    [SP_DLY - SP_FENV] = {SOFF(dly), 0, {"DLY", F_INT, 0, 127, 0, 0, 0}},
    [SP_REV - SP_FENV] = {SOFF(rev), 0, {"REV", F_INT, 0, 127, 0, 0, 0}},
    [SP_PAN - SP_FENV] = {SOFF(pan), 1, {"PAN", F_INT, -64, 63, 0, 0, 0}},
    [SP_DST - SP_FENV] = {SOFF(dst), 0, {"DST", F_INT, 0, 127, 0, 0, 0}},
    [SP_CHO - SP_FENV] = {SOFF(cho), 0, {"CHO", F_INT, 0, 127, 0, 0, 0}},
    [SP_INS - SP_FENV] = {SOFF(ins), 0, {"INSRT", F_ENUM, 0, 8, 0, N_INS, 0}},
    [SP_INS_A - SP_FENV] = {SOFF(ins_a), 0, {"A", F_INT, 0, 127, 64, 0, 0}},
    [SP_INS_B - SP_FENV] = {SOFF(ins_b), 0, {"B", F_INT, 0, 127, 64, 0, 0}},
    [SP_INS_C - SP_FENV] = {SOFF(ins_c), 0, {"C", F_INT, 0, 127, 64, 0, 0}},
    [SP_INS_MIX - SP_FENV] = {SOFF(ins_mix), 0, {"MIX", F_PCT, 0, 127, 127, 0, 0}},
    [SP_SLC - SP_FENV] = {SOFF(slc), 0, {"SLCR", F_ENUM, 0, 2, 0, N_SLC, 0}},
    [SP_SLC_PAT - SP_FENV] = {SOFF(slc_pat), 0, {"PAT", F_INT, 1, 16, 1, 0, 0}},
    [SP_SLC_RATE - SP_FENV] = {SOFF(slc_rate), 0, {"RATE", F_ENUM, 0, 5, 1, N_SLCR, 0}},
    [SP_SLC_DEPTH - SP_FENV] = {SOFF(slc_depth), 0, {"DEPTH", F_PCT, 0, 127, 127, 0, 0}},
    [SP_LFO_RATE - SP_FENV] = {SOFF(lfo_rate), 0, {"RATE", F_INT, 0, 127, 40, 0, 0}},
    [SP_LFO_WAVE - SP_FENV] = {SOFF(lfo_wave), 0, {"WAVE", F_ENUM, 0, 7, 0, N_WAVE, 0}},
    [SP_LFO_PHASE - SP_FENV] = {SOFF(lfo_phase), 0, {"PHASE", F_INT, 0, 127, 0, 0, 0}},
    [SP_LFO_FADE - SP_FENV] = {SOFF(lfo_fade), 0, {"FADE", F_TIME, 0, 127, 0, 0, 0}},
    [SP_LFO_SYNC - SP_FENV] = {SOFF(lfo_sync), 0, {"SYNC", F_ENUM, 0, NSYNC - 1, 0, N_LSYNC, 0}},
    [SP_LFO_TRIG - SP_FENV] = {SOFF(lfo_trig), 0, {"RETRIG", F_ENUM, 0, 2, 0, N_TRIG, 0}},
    [SP_LFO_POL - SP_FENV] = {SOFF(lfo_pol), 0, {"POL", F_ENUM, 0, 1, 0, N_POL, 0}},
    [SP_LFO_PIT - SP_FENV] = {SOFF(lfo_pit), 1, {"PIT", F_INT, -64, 63, 0, 0, 0}},
    [SP_LFO_FLT - SP_FENV] = {SOFF(lfo_flt), 1, {"CUT", F_INT, -64, 63, 0, 0, 0}},
    [SP_LFO_SHP - SP_FENV] = {SOFF(lfo_shp), 1, {"SHP", F_INT, -64, 63, 0, 0, 0}},
    [SP_LFO_AMP - SP_FENV] = {SOFF(lfo_amp), 1, {"AMP", F_INT, -64, 63, 0, 0, 0}},
    [SP_PENV - SP_FENV] = {SOFF(penv), 1, {"PIT", F_INT, -64, 63, 0, 0, 0}},
    [SP_SENV - SP_FENV] = {SOFF(senv), 1, {"SHP", F_INT, -64, 63, 0, 0, 0}},
    [SP_GLIDE - SP_FENV] = {SOFF(glide), 0, {"GLIDE", F_TIME, 0, 127, 0, 0, 0}},
    [SP_GLMOD - SP_FENV] = {SOFF(glmod), 0, {"GLMOD", F_ENUM, 0, 1, 0, N_GLMOD, 0}},
    [SP_PRIO - SP_FENV] = {SOFF(prio), 0, {"PRIO", F_ENUM, 0, 2, 0, N_PRIO, 0}},
    [SP_ALLOC - SP_FENV] = {SOFF(alloc), 0, {"ALLOC", F_ENUM, 0, 1, 0, N_ALLOC, 0}},
    [SP_DTUNE - SP_FENV] = {SOFF(dtune), 0, {"DETUNE", F_INT, 0, 127, 20, 0, 0}},
    [SP_SPREAD - SP_FENV] = {SOFF(spread), 0, {"SPRD", F_PCT, 0, 127, 0, 0, 0}},
    [SP_VMUTE - SP_FENV] = {SOFF(vmute), 0, {"MUTE", F_ENUM, 0, 1, 0, N_OFFON, 0}},
    [SP_ARP - SP_FENV] = {SOFF(arp), 0, {"MODE", F_ENUM, 0, 14, 0, N_ARP, 0}},
    [SP_ARP_RATE - SP_FENV] = {SOFF(arp_rate), 0, {"RATE", F_ENUM, 0, 5, 3, N_ARATE, 0}},
    [SP_ARP_OCT - SP_FENV] = {SOFF(arp_oct), 0, {"OCT", F_INT, 1, 4, 1, 0, 0}},
    [SP_ARP_GATE - SP_FENV] = {SOFF(arp_gate), 0, {"GATE", F_PCT, 1, 127, 64, 0, 0}},
    [SP_ARP_SWING - SP_FENV] = {SOFF(arp_swing), 0, {"SWG", F_INT, 0, 100, 0, 0, 0}},
    [SP_ARP_PROB - SP_FENV] = {SOFF(arp_prob), 0, {"PROB", F_PCT, 0, 127, 127, 0, 0}},
    [SP_ARP_HOLD - SP_FENV] = {SOFF(arp_hold), 0, {"HOLD", F_ENUM, 0, 1, 0, N_OFFON, 0}},
    [SP_ARP_ORDER - SP_FENV] = {SOFF(arp_order), 0, {"ORD", F_ENUM, 0, 1, 0, N_ORD, 0}},
    [SP_TFILT - SP_FENV] = {SOFF(tfilt), 1, {"FILT", F_INT, -64, 63, 0, 0, 0}},
};
static const param_desc_t D_LANE[8] = {
    {"KICK", F_INT, 0, 127, 100, 0, 0}, {"SNARE", F_INT, 0, 127, 100, 0, 0}, {"CLAP", F_INT, 0, 127, 100, 0, 0},
    {"HATCL", F_INT, 0, 127, 100, 0, 0}, {"HATOP", F_INT, 0, 127, 100, 0, 0}, {"TOM", F_INT, 0, 127, 100, 0, 0},
    {"RIM", F_INT, 0, 127, 100, 0, 0}, {"BELL", F_INT, 0, 127, 100, 0, 0}};
static const param_desc_t D_NOX = {"-", F_INT, 0, 0, 0, 0, 0};
/* the channel's modulation (synth_mod_t): ENV 2 and the four slots */
static const char *const N_MSRC[MS_N] = {"OFF", "ENV", "ENV2", "LFO", "VEL", "PRS", "RND", "LFO2", "MW", "KEY"};
static const char *const N_MDST[MT_N] = {"OFF", "CUT", "PIT", "SHP", "AMP", "PAN", "LFO", "LFO2", "L1RT", "L2RT",
                                         "FINE", "RES", "DRIVE", "DLY", "REV", "GLIDE", "E1", "E2", "E3", "E4", "E5",
                                         "E6", "E7", "E8"};
static const char *const N_MVIA[MV_N] = {"OFF", "VEL", "PRS", "MW"};
static const char *const N_LVOICE[] = {"MONO", "POLY"};   /* ALL: one LFO for all the notes; EACH: one a note */
static const char *const N_LRANGE[] = {"NORM", "WIDE"};   /* NORM 0.05..27 Hz (as before); WIDE 0.01..200 Hz */
static const param_desc_t D_MVIA = {"VIA", F_ENUM, 0, MV_N - 1, 0, N_MVIA, 0};
static const param_desc_t D_L2[10] = {{"RATE", F_INT, 0, 127, 40, 0, 0}, {"WAVE", F_ENUM, 0, 7, 0, N_WAVE, 0},
                                      {"PHASE", F_INT, 0, 127, 0, 0, 0}, {"FADE", F_TIME, 0, 127, 0, 0, 0},
                                      {"SYNC", F_ENUM, 0, NSYNC - 1, 0, N_LSYNC, 0}, {"RETRIG", F_ENUM, 0, 2, 0, N_TRIG, 0},
                                      {"POL", F_ENUM, 0, 1, 0, N_POL, 0}, {"VOICE", F_ENUM, 0, 1, 0, N_LVOICE, 0},
                                      {"DELAY", F_TIME, 0, 127, 0, 0, 0}, {"SLEW", F_INT, 0, 127, 0, 0, 0}};
static const param_desc_t D_L1X[4] = {{"VOICE", F_ENUM, 0, 1, 0, N_LVOICE, 0}, {"DELAY", F_TIME, 0, 127, 0, 0, 0},
                                      {"SLEW", F_INT, 0, 127, 0, 0, 0}, {"RANGE", F_ENUM, 0, 1, 0, N_LRANGE, 0}};
#define EXT_OCT 13u
#define EXT_SEMI 14u
#define EXT_FINE 15u
static const param_desc_t D_TRIM = {"TRIM", F_INT, -36, 120, 0, 0, 0};   /* (the sound's level trim, half dB:
                                          * -18 .. +60 dB; set by the factory sounds' matching, or a pack's, the editor's) */
static const param_desc_t D_PITCH[3] = {{"OCT", F_INT, -3, 3, 0, 0, 0}, {"SEMI", F_INT, -12, 12, 0, 0, "st"},
                                        {"FINE", F_INT, -50, 50, 0, 0, "ct"}};   /* (the sound's own pitch) */
static const param_desc_t D_ENVX[3] = {{"CURVE", F_INT, -64, 63, 0, 0, 0}, {"CURVE", F_INT, -64, 63, 0, 0, 0},
                                       {"LOOP", F_ENUM, 0, 1, 0, N_OFFON, 0}};
static const param_desc_t D_E2[4] = {{"ATK", F_TIME, 0, 127, 0, 0, 0}, {"DEC", F_TIME, 0, 127, 40, 0, 0},
                                     {"SUS", F_PCT, 0, 127, 0, 0, 0}, {"REL", F_TIME, 0, 127, 20, 0, 0}};
static const param_desc_t D_MSRC = {"SRC", F_ENUM, 0, MS_N - 1, 0, N_MSRC, 0};
static const param_desc_t D_MDST = {"DEST", F_ENUM, 0, MT_N - 1, 0, N_MDST, 0};
static const param_desc_t D_MAMT = {"AMT", F_INT, -64, 63, 0, 0, 0};
static synth_mod_t smod[NCH];            /* each channel's (the main loop's; the render reads it, as snd) */
static uint8_t fmod_set[NCH];            /* the channel's modulation came from a factory sound's own (FACTORY_MOD) */
void synth_default_mod(synth_mod_t *m)
{
    memset(m, 0, sizeof *m);
    m->ver = SYN_MOD_VER;
    m->e2[0] = 0;
    m->e2[1] = 40;
    m->e2[2] = 0;
    m->e2[3] = 20;
    m->m[0].src = MS_ENV2;               /* (slot 1 ready as a filter envelope: turn its AMT) */
    m->m[0].dst = MT_CUT;
}
int synth_mod_ok(const synth_mod_t *m)
{
    uint32_t k;
    if (m->ver != SYN_MOD_VER)
        return 0;
    for (k = 0; k < 4u; k++)
        if (m->e2[k] > 127u)
            return 0;
    for (k = 0; k < SYN_MODS; k++)
        if ((m->m[k].src & 15u) >= MS_N || (m->m[k].src >> 4) >= MV_N || m->m[k].dst >= MT_N || m->m[k].amt < -64
            || m->m[k].amt > 63)
            return 0;
    return 1;
}
void synth_set_mod(uint32_t ch, const synth_mod_t *m)
{
    synth_mod_t d;
    if (!synth_mod_ok(m)) {
        synth_default_mod(&d);
        m = &d;
    }
    smod[ch % NCH] = *m;
    fmod_set[ch % NCH] = 0;
}
const synth_mod_t *synth_mod(uint32_t ch) { return &smod[ch % NCH]; }
static synth_mod2_t smod2[NCH];          /* the rest: slots 5..8, LFO 2, LFO 1's more, the curves */
static uint8_t mw[NCH];                  /* the mod wheel (CC 1), 0..127 */
void synth_default_mod2(synth_mod2_t *m)   /* LFO 2 at its RATE's default (its slots off: it reaches nothing) */
{
    memset(m, 0, sizeof *m);
    m->l2_rate = 40;
}
int synth_mod2_ok(const synth_mod2_t *m)
{
    uint32_t k;
    for (k = 0; k < 4u; k++)
        if ((m->m[k].src & 15u) >= MS_N || (m->m[k].src >> 4) >= MV_N || m->m[k].dst >= MT_N || m->m[k].amt < -64
            || m->m[k].amt > 63)
            return 0;
    return m->l2_rate < 128u && (m->l2_wm & 7u) < 8u && ((m->l2_wm >> 3) & 3u) < 3u && !(m->l2_wm & 0x80u)
        && m->l2_phase < 128u && m->l2_fade < 128u && m->l2_sync < NSYNC && m->l2_delay < 128u && m->l2_smooth < 128u
        && m->l1_delay < 128u && m->l1_smooth < 128u && m->l1_mode < 8u && m->env_curve >= -64 && m->env_curve <= 63 && m->e2_curve >= -64
        && m->e2_curve <= 63;
}
void synth_set_mod2(uint32_t ch, const synth_mod2_t *m)
{
    if (m && synth_mod2_ok(m))
        smod2[ch % NCH] = *m;
    else
        synth_default_mod2(&smod2[ch % NCH]);
}
const synth_mod2_t *synth_mod2(uint32_t ch) { return &smod2[ch % NCH]; }
void synth_modwheel(uint32_t ch, uint32_t v) { mw[ch % NCH] = (uint8_t)(v > 127u ? 127u : v); }
/* slot j (0..7): its source (and VIA in the high four bits), target, amount */
static void slot_of(uint32_t ch, uint32_t j, uint32_t *src, uint32_t *via, uint32_t *dst, int32_t *amt)
{
    uint8_t sv = j < 4u ? smod[ch].m[j].src : smod2[ch].m[j - 4u].src;
    *src = sv & 15u;
    *via = sv >> 4;
    *dst = j < 4u ? smod[ch].m[j].dst : smod2[ch].m[j - 4u].dst;
    *amt = j < 4u ? smod[ch].m[j].amt : smod2[ch].m[j - 4u].amt;
}

/* the fine values (OCT- held while a knob turns): the continuous parameters that have one take tenths of a step,
 * value + fine / 10, in the bytes a sound and its modulation had spare, so a song, a scene, a user preset and the preset
 * file keep them as they are (a sound from before: 0, its value exactly as it was). The sound's twelve: ext[8..12] and
 * rsv[2], a nibble each (0..9; anything else reads 0); FINE_ECUT: the engine's own cutoff (its F_CUTOFF parameter, if it
 * has one). The modulation's six: synth_mod_t's rsv. The render takes them where the value is used (the filters'
 * cutoffs in Q8, the times, the depths, the rates), so a tenth is heard */
#define FINE_ECUT 0xFFu
#define NFINE_SND 12u
#define NFINE 18u
static const uint8_t FINE_ID[NFINE] = {SP_CUT, SP_RES, FINE_ECUT, SP_LFO_RATE, SP_LFO_PIT, SP_LFO_FLT, SP_LFO_SHP, SP_ATK,
                                       SP_DEC, SP_REL, SP_DTUNE, SP_FINE,
                                       SP_L2_RATE, SP_M7_AMT, SP_M8_AMT, SP_E2_ATK, SP_E2_DEC, SP_E2_REL};
/* the engine's own cutoff, where it takes it in Q8 with the voice's cutoff modulation (p << 8 + cutoff): ANALOG's CUT,
 * TRIO's CUT, NOISE's FREQ, SUPER's CUT; SP_N none */
static uint32_t ecut_eng(uint32_t engine)
{
    return engine == E_ANALOG || engine == E_SUPER ? SP_E4 : engine == E_TRIO ? SP_E5 : engine == E_NOISE ? SP_E2 : SP_N;
}
static uint32_t ecut_of(uint32_t ch) { return ecut_eng(snd[ch % NCH].engine); }
static int fine_index(uint32_t ch, uint32_t id)   /* (a table, built once: the render asks this every block) */
{
    static int8_t pos[SP_N];
    static uint8_t built;
    uint32_t i;
    if (!built) {
        for (i = 0; i < SP_N; i++)
            pos[i] = -1;
        for (i = 0; i < NFINE; i++)
            if (FINE_ID[i] != FINE_ECUT && FINE_ID[i] < SP_N && pos[FINE_ID[i]] < 0)
                pos[FINE_ID[i]] = (int8_t)i;
        built = 1;
    }
    if (id < SP_N && pos[id] >= 0)
        return pos[id];
    for (i = 0; i < NFINE; i++)          /* (the engine's own cutoff: which parameter it is depends on the engine) */
        if (FINE_ID[i] == FINE_ECUT)
            return id == ecut_of(ch) ? (int)i : -1;
    return -1;
}
static uint32_t fine_nib(const sound_t *s, const synth_mod_t *m, uint32_t i)   /* fine i's nibble, 0..9 */
{
    uint32_t b = i < 10u ? s->ext[8u + i / 2u] : i < NFINE_SND ? s->rsv[2] : m->rsv[(i - NFINE_SND) / 2u], n;
    n = i & 1u ? b >> 4 : b & 15u;
    return n < 10u ? n : 0u;
}
static void fine_set_nib(uint32_t ch, uint32_t i, uint32_t f)
{
    uint8_t *b = i < 10u ? &snd[ch].ext[8u + i / 2u] : i < NFINE_SND ? &snd[ch].rsv[2] : &smod[ch].rsv[(i - NFINE_SND) / 2u];
    *b = (uint8_t)(i & 1u ? (*b & 0x0Fu) | f << 4 : (*b & 0xF0u) | f);
}

/* the default sounds: a lead, keys, chords, an organ and a pad, then the drum kit last (channel 6, named DRUMS) */
static const uint8_t DEF_ENG[NCH] = {E_ANALOG, E_FM6, E_SAMPLE, E_WHEEL, E_PHASE, E_DRUM};

#include "factory_keys.h"
/* the level trim (sound_t rsv[0], half dB) and its flag (rsv[1] bit 0): set with every factory sound, and given once
 * to a sound saved before the levels were matched (a song's, a scene's, a user sound: its flag clear), by the factory
 * sound it came from (its engine and preset), edited or not: the trim evens out the engine's own level, which edits on
 * top of it do not change much. Its flag then set, it is never given again (a trim of 0 included) */
/* a sound changed on a channel (sound_put): the render fades the channel in over ~40 ms, and for 3 s holds it to at
 * most 3 dB over what was heard before (the channel's own level, or the whole mix's if the channel was silent),
 * coming back up over a few seconds: a much louder sound after a quiet one cannot jump at the ears (sw_gain) */
static volatile uint8_t sw_new[NCH];
#define TRIM_SET 1u
#define TRIM_V2 2u                       /* (rsv[1] bit 1: the trim is the loudness-matched one, 0.1.4-dev12) */
static uint8_t factory_trim(uint32_t engine, uint32_t preset)
{
    return (uint8_t)(engine < 14u && preset < FACTORY_TRIM_MAX ? FACTORY_TRIM[engine][preset] : 0);
}
static void sound_from_preset(sound_t *s, uint32_t engine, uint32_t preset)
{
    const engine_t *e = ENGINES[engine];
    const preset_t *pr = &e->presets[preset];
    uint32_t k;
    memset(s, 0, sizeof *s);
    s->engine = (uint8_t)engine;
    s->preset = (uint8_t)preset;
    s->rsv[0] = factory_trim(engine, preset);
    s->rsv[1] = TRIM_SET | TRIM_V2;
    s->fenv = pr->fenv;
    s->mono = pr->mono;
    for (k = 0; k < 8u; k++)
        s->p[P_E0 + k] = pr->e[k];
    s->p[P_ATK] = pr->env[0];
    s->p[P_DEC] = pr->env[1];
    s->p[P_SUS] = pr->env[2];
    s->p[P_REL] = pr->env[3];
    s->p[P_FTYPE] = 0;
    s->flt = 0;
    s->cut = 127;
    s->res = 0;
    s->dst = pr->fx[0] ? (uint8_t)clamp(pr->fx[0] - 1, 0, 127) : 0;
    s->cho = pr->fx[1] ? (uint8_t)clamp(pr->fx[1] - 1, 0, 127) : 0;
    s->dly = pr->fx[2] ? (uint8_t)clamp(pr->fx[2] - 1, 0, 127) : 0;
    s->rev = pr->fx[3] ? (uint8_t)clamp(pr->fx[3] - 1, 0, 127) : (e->oneshot ? 8 : 0);
    s->pan = 0;
    for (k = 0; k < SP_X0 - SP_FENV; k++)   /* the rest at their defaults (fenv and mono came from the preset) */
        if (k + SP_FENV != SP_FENV && k + SP_FENV != SP_MONO && k + SP_FENV != SP_DST && k + SP_FENV != SP_CHO
            && k + SP_FENV != SP_DLY && k + SP_FENV != SP_REV && k + SP_FENV != SP_PAN)
            ((uint8_t *)s)[SPX[k].off] = (uint8_t)SPX[k].d.def;
    if (engine == E_DRUM)                /* (the kit's lanes' levels, the pads evened out: factory_keys.h) */
        for (k = 0; k < 8u; k++)
            s->ext[k] = preset < 4u ? FACTORY_LANES[preset][k] : 100;
}

static const param_desc_t *desc_of(uint32_t ch, uint32_t pi)
{
    const engine_t *e = ENGINES[snd[ch].engine];
    switch (pi) {
    case SP_ATK: return &D_ATK;
    case SP_REL: return &D_REL;
    case SP_DEC: return &D_DEC;
    case SP_SUS: return &D_SUS;
    case SP_FTYPE: return &D_FTYPE;
    default: break;
    }
    if (pi == SP_TRIM)
        return &D_TRIM;
    if (pi >= SP_OCT && pi < SP_N)
        return &D_PITCH[pi - SP_OCT];
    if (pi >= SP_ENV_CURVE && pi < SP_OCT)
        return &D_ENVX[pi - SP_ENV_CURVE];
    if (pi >= SP_LFO_VOICE && pi < SP_ENV_CURVE)
        return &D_L1X[pi - SP_LFO_VOICE];
    if (pi >= SP_L2_RATE && pi < SP_LFO_VOICE)
        return &D_L2[pi - SP_L2_RATE];
    if (pi >= SP_M1_VIA && pi < SP_L2_RATE)
        return &D_MVIA;
    if (pi >= SP_M5_SRC && pi < SP_M1_VIA)
        return (pi - SP_M5_SRC) % 3u == 0u ? &D_MSRC : (pi - SP_M5_SRC) % 3u == 1u ? &D_MDST : &D_MAMT;
    if (pi >= SP_E2_ATK && pi < SP_M5_SRC)   /* the channel's modulation */
        return pi < SP_M1_SRC ? &D_E2[pi - SP_E2_ATK] : (pi - SP_M1_SRC) % 3u == 0u ? &D_MSRC
             : (pi - SP_M1_SRC) % 3u == 1u ? &D_MDST : &D_MAMT;
    if (pi >= SP_X0)                     /* an engine's extras: DRUM's lanes */
        return snd[ch].engine == E_DRUM && pi - SP_X0 < 8u ? &D_LANE[pi - SP_X0] : &D_NOX;
    if (pi >= SP_FENV)
        return &SPX[pi - SP_FENV].d;
    if (e->desc) {
        const param_desc_t *d = e->desc(&trk[ch], pi - P_E0);
        if (d)
            return d;
    }
    return &e->edit[pi - P_E0];
}

int synth_sound_ok(const sound_t *s)
{
    uint32_t k;
    if (s->engine >= NENG || s->preset >= ENGINES[s->engine]->npresets)
        return 0;
    for (k = 0; k < P_COUNT; k++)
        if (s->p[k] < -128 || s->p[k] > 127)
            return 0;
    for (k = 0; k < SP_X0 - SP_FENV; k++) {   /* every other value within its range */
        int32_t v = SPX[k].sgn ? (int8_t)((const uint8_t *)s)[SPX[k].off] : ((const uint8_t *)s)[SPX[k].off];
        if (v < SPX[k].d.min || v > SPX[k].d.max)
            return 0;
    }
    return 1;
}

const sound_t *synth_sound(uint32_t ch) { return &snd[ch % NCH]; }

static char sname[NCH][SYN_NAME + 1];    /* a channel's own name (a user preset's, the editor's), "" the preset's */
static void sound_put(uint32_t ch, const sound_t *s)
{
    sname[ch][0] = 0;                    /* (a new sound: its preset's name, until a user preset names it) */
    synth_ch_off(ch);                    /* (the render resets the track when the engine changed) */
    sw_new[ch] = 1;                      /* (the render fades it in and guards its level: sw_gain) */
    snd[ch] = *s;
    if (!(snd[ch].rsv[1] & TRIM_V2)) {   /* (a sound from before the loudness matching: its factory sound's trim, once;
                                          * one trimmed by the older matching gets the new trim in its place) */
        snd[ch].rsv[0] = factory_trim(snd[ch].engine, snd[ch].preset);
        snd[ch].rsv[1] |= TRIM_SET | TRIM_V2;
    }
    if (ENGINES[s->engine]->oneshot)
        snd[ch].mono = 0;
}

void synth_default_sound(uint32_t ch, sound_t *s) { sound_from_preset(s, DEF_ENG[ch % NCH], 0); }

void synth_set_sound(uint32_t ch, const sound_t *s)
{
    sound_t d;
    ch %= NCH;
    if (s && synth_sound_ok(s)) {
        sound_put(ch, s);
        return;
    }
    synth_default_sound(ch, &d);
    sound_put(ch, &d);
}

#include "factory_mods.h"
/* a factory sound's modulation (FACTORY_MOD), set with it; a sound with none after one: the default again */
static void factory_mod(uint32_t ch, sound_t *s)
{
    uint32_t i;
    for (i = 0; i < sizeof FACTORY_MOD / sizeof FACTORY_MOD[0]; i++)
        if (FACTORY_MOD[i].engine == s->engine && FACTORY_MOD[i].preset == s->preset) {
            const factory_mod_t *f = &FACTORY_MOD[i];
            s->lfo_rate = f->lfo_rate, s->lfo_wave = f->lfo_wave, s->lfo_sync = f->lfo_sync, s->lfo_trig = f->lfo_trig;
            s->lfo_pit = f->lfo_pit, s->lfo_flt = f->lfo_flt, s->lfo_shp = f->lfo_shp;
            smod[ch] = f->m;
            smod2[ch] = f->m2;
            fmod_set[ch] = 1;
            return;
        }
    if (fmod_set[ch]) {
        synth_default_mod(&smod[ch]);
        synth_default_mod2(&smod2[ch]);
        fmod_set[ch] = 0;
    }
}
void synth_engine(uint32_t ch, uint32_t engine)
{
    sound_t s;
    sound_from_preset(&s, engine % NENG, 0);
    factory_mod(ch % NCH, &s);
    sound_put(ch % NCH, &s);
}

void synth_preset(uint32_t ch, uint32_t preset)
{
    sound_t s;
    ch %= NCH;
    sound_from_preset(&s, snd[ch].engine, preset % ENGINES[snd[ch].engine]->npresets);
    factory_mod(ch, &s);
    sound_put(ch, &s);
}

uint32_t synth_nengines(void) { return NENG; }
uint32_t synth_npresets(uint32_t ch) { return ENGINES[snd[ch % NCH].engine]->npresets; }
const char *synth_engine_name(uint32_t engine) { return ENGINES[engine % NENG]->name; }
uint32_t synth_engine_npresets(uint32_t engine) { return ENGINES[engine % NENG]->npresets; }
const char *synth_engine_preset(uint32_t engine, uint32_t i)   /* an engine's factory sound i's name (0: none) */
{
    return i < ENGINES[engine % NENG]->npresets ? ENGINES[engine % NENG]->presets[i].name : 0;
}
const char *synth_preset_name(uint32_t ch)
{
    const sound_t *s = &snd[ch % NCH];
    return sname[ch % NCH][0] ? sname[ch % NCH] : ENGINES[s->engine]->presets[s->preset].name;
}
const char *synth_own_name(uint32_t ch) { return sname[ch % NCH]; }   /* "": the preset's */
/* the channel's sound named (a user preset, a preset from the editor): capitals, digits and - . / + # & kept, the
 * rest a space, SYN_NAME at most; 0 or "" its preset's name again */
void synth_set_name(uint32_t ch, const char *nm, uint32_t len)
{
    uint32_t i, k = 0;
    ch %= NCH;
    for (i = 0; nm && i < len && nm[i] && k < SYN_NAME; i++) {
        char c = nm[i];
        if (c >= 'a' && c <= 'z')
            c = (char)(c - 32);
        if (!((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '-' || c == '.' || c == '/' || c == '+' ||
              c == '#' || c == '&'))
            c = ' ';
        sname[ch][k++] = c;
    }
    while (k && sname[ch][k - 1] == ' ')
        k--;
    sname[ch][k] = 0;
}
const char *synth_page_title(uint32_t ch, uint32_t page) { return ENGINES[snd[ch % NCH].engine]->page_title[page & 1u]; }
int synth_is_kit(uint32_t ch) { return ENGINES[snd[ch % NCH].engine]->oneshot; }
const char *synth_kit_sound(uint32_t i) { return DRUM_LANE[i % DL_N]; }
uint32_t synth_drum_note(uint32_t lane) { return DRUM_GM[lane % DL_N]; }
uint32_t synth_kit_lanes(uint32_t ch) { return snd[ch % NCH].engine == E_DRUM ? DL_N : 0u; }
/* the note key k (0 = F3) plays when the engine maps the keys itself (DRUM, SLICE), else -1 */
int32_t synth_key_note(uint32_t ch, uint32_t k)
{
    const engine_t *e = ENGINES[snd[ch % NCH].engine];
    return e->keys ? e->keys(&trk[ch % NCH], k) : -1;
}

/* PRESETS: every engine's sounds in one list, engine by engine */
static const uint8_t KIND_ORDER[NENG] = {E_ANALOG, E_FM6, E_PHASE, E_LOFI, E_SAMPLE, E_VOICE, E_TRIO, E_WHEEL,
                                        E_GRAIN, E_PHYS, E_NOISE, E_SLICE, E_DRUM, E_SUPER};   /* (a new engine after the
                                        * rest: the favourites, marked by their place in the list, stay theirs) */
uint32_t synth_nsounds(void)
{
    uint32_t e, n = 0;
    for (e = 0; e < NENG; e++)
        n += ENGINES[e]->npresets;
    return n;
}
uint32_t synth_sound_index(uint32_t ch)
{
    uint32_t i, n = 0;
    const sound_t *s = &snd[ch % NCH];
    for (i = 0; i < NENG; i++) {
        if (KIND_ORDER[i] == s->engine)
            return n + s->preset;
        n += ENGINES[KIND_ORDER[i]]->npresets;
    }
    return 0;
}
void synth_sound_pick(uint32_t ch, uint32_t index)
{
    uint32_t i;
    index %= synth_nsounds();
    for (i = 0; i < NENG; i++) {
        uint32_t np = ENGINES[KIND_ORDER[i]]->npresets;
        if (index < np) {
            sound_t s;
            sound_from_preset(&s, KIND_ORDER[i], index);
            sound_put(ch % NCH, &s);
            return;
        }
        index -= np;
    }
}

/* ------------------------------------------------------- the parameters --- */
static int32_t sp_get(const sound_t *s, uint32_t id)
{
    if (id >= SP_E2_ATK)                 /* (the modulation's: not the sound's) */
        return 0;
    if (id < SYN_NPARAM)
        return s->p[id];
    if (id >= SP_X0)
        return id - SP_X0 < 16u ? s->ext[id - SP_X0] : 0;
    {
        uint8_t b = ((const uint8_t *)s)[SPX[id - SP_FENV].off];
        return SPX[id - SP_FENV].sgn ? (int8_t)b : b;
    }
}
static void sp_put(sound_t *s, uint32_t id, int32_t v)
{
    if (id >= SP_E2_ATK)
        return;
    if (id < SYN_NPARAM)
        s->p[id] = (int16_t)v;
    else if (id >= SP_X0) {
        if (id - SP_X0 < 16u)
            s->ext[id - SP_X0] = (uint8_t)v;
    } else
        ((uint8_t *)s)[SPX[id - SP_FENV].off] = (uint8_t)v;
}

static uint8_t *slot_src(uint32_t ch, uint32_t j)   /* slot j's source byte (its VIA in the high four bits) */
{
    return j < 4u ? &smod[ch].m[j].src : &smod2[ch].m[(j - 4u) & 3u].src;
}
static int32_t mod_get(uint32_t ch, uint32_t id)
{
    const synth_mod_t *m = &smod[ch % NCH];
    const synth_mod2_t *m2 = &smod2[ch % NCH];
    uint32_t k;
    ch %= NCH;
    if (id < SP_M1_SRC)
        return m->e2[id - SP_E2_ATK];
    if (id < SP_M5_SRC || (id >= SP_M5_SRC && id < SP_M1_VIA)) {   /* a slot's SRC, DEST, AMT */
        uint32_t j = id < SP_M5_SRC ? (id - SP_M1_SRC) / 3u : 4u + (id - SP_M5_SRC) / 3u;
        k = id < SP_M5_SRC ? (id - SP_M1_SRC) % 3u : (id - SP_M5_SRC) % 3u;
        if (k == 0u)
            return *slot_src(ch, j) & 15u;
        return k == 1u ? (j < 4u ? m->m[j].dst : m2->m[j - 4u].dst) : (j < 4u ? m->m[j].amt : m2->m[j - 4u].amt);
    }
    if (id < SP_L2_RATE)
        return *slot_src(ch, id - SP_M1_VIA) >> 4;
    switch (id) {
    case SP_L2_RATE: return m2->l2_rate;
    case SP_L2_WAVE: return m2->l2_wm & 7u;
    case SP_L2_PHASE: return m2->l2_phase;
    case SP_L2_FADE: return m2->l2_fade;
    case SP_L2_SYNC: return m2->l2_sync;
    case SP_L2_TRIG: return m2->l2_wm >> 3 & 3u;
    case SP_L2_POL: return m2->l2_wm >> 5 & 1u;
    case SP_L2_VOICE: return m2->l2_wm >> 6 & 1u;
    case SP_L2_DELAY: return m2->l2_delay;
    case SP_L2_SMOOTH: return m2->l2_smooth;
    case SP_LFO_VOICE: return m2->l1_mode & 1u;
    case SP_LFO_DELAY: return m2->l1_delay;
    case SP_LFO_SMOOTH: return m2->l1_smooth;
    case SP_LFO_RANGE: return m2->l1_mode >> 1 & 1u;
    case SP_ENV_CURVE: return m2->env_curve;
    case SP_E2_CURVE: return m2->e2_curve;
    case SP_E2_LOOP: return m2->l1_mode >> 2 & 1u;
    default: return 0;
    }
}
static void mod_put(uint32_t ch, uint32_t id, int32_t v)
{
    synth_mod_t *m = &smod[ch % NCH];
    synth_mod2_t *m2 = &smod2[ch % NCH];
    uint32_t k;
    ch %= NCH;
    if (id < SP_M1_SRC) {
        m->e2[id - SP_E2_ATK] = (uint8_t)v;
        return;
    }
    if (id < SP_M5_SRC || (id >= SP_M5_SRC && id < SP_M1_VIA)) {
        uint32_t j = id < SP_M5_SRC ? (id - SP_M1_SRC) / 3u : 4u + (id - SP_M5_SRC) / 3u;
        k = id < SP_M5_SRC ? (id - SP_M1_SRC) % 3u : (id - SP_M5_SRC) % 3u;
        if (k == 0u) {
            uint8_t *sb = slot_src(ch, j);
            *sb = (uint8_t)((*sb & 0xF0u) | ((uint32_t)v & 15u));
        } else if (k == 1u) {
            if (j < 4u)
                m->m[j].dst = (uint8_t)v;
            else
                m2->m[j - 4u].dst = (uint8_t)v;
        } else if (j < 4u)
            m->m[j].amt = (int8_t)v;
        else
            m2->m[j - 4u].amt = (int8_t)v;
        return;
    }
    if (id < SP_L2_RATE) {
        uint8_t *sb = slot_src(ch, id - SP_M1_VIA);
        *sb = (uint8_t)((*sb & 15u) | ((uint32_t)v & 15u) << 4);
        return;
    }
    switch (id) {
    case SP_L2_RATE: m2->l2_rate = (uint8_t)v; break;
    case SP_L2_WAVE: m2->l2_wm = (uint8_t)((m2->l2_wm & ~7u) | ((uint32_t)v & 7u)); break;
    case SP_L2_PHASE: m2->l2_phase = (uint8_t)v; break;
    case SP_L2_FADE: m2->l2_fade = (uint8_t)v; break;
    case SP_L2_SYNC: m2->l2_sync = (uint8_t)v; break;
    case SP_L2_TRIG: m2->l2_wm = (uint8_t)((m2->l2_wm & ~0x18u) | ((uint32_t)v & 3u) << 3); break;
    case SP_L2_POL: m2->l2_wm = (uint8_t)((m2->l2_wm & ~0x20u) | ((uint32_t)v & 1u) << 5); break;
    case SP_L2_VOICE: m2->l2_wm = (uint8_t)((m2->l2_wm & ~0x40u) | ((uint32_t)v & 1u) << 6); break;
    case SP_L2_DELAY: m2->l2_delay = (uint8_t)v; break;
    case SP_L2_SMOOTH: m2->l2_smooth = (uint8_t)v; break;
    case SP_LFO_VOICE: m2->l1_mode = (uint8_t)((m2->l1_mode & ~1u) | ((uint32_t)v & 1u)); break;
    case SP_LFO_DELAY: m2->l1_delay = (uint8_t)v; break;
    case SP_LFO_SMOOTH: m2->l1_smooth = (uint8_t)v; break;
    case SP_LFO_RANGE: m2->l1_mode = (uint8_t)((m2->l1_mode & ~2u) | ((uint32_t)v & 1u) << 1); break;
    case SP_ENV_CURVE: m2->env_curve = (int8_t)v; break;
    case SP_E2_CURVE: m2->e2_curve = (int8_t)v; break;
    case SP_E2_LOOP: m2->l1_mode = (uint8_t)((m2->l1_mode & ~4u) | ((uint32_t)v & 1u) << 2); break;
    default: break;
    }
}

/* the render's view of a value with its tenths (a lock: the locked value, no tenths), x 10 */
static int32_t hr_of(uint32_t ch, const sound_t *s, uint32_t id)
{
    int fi = fine_index(ch, id);
    int32_t v = id >= SP_OCT && id <= SP_FINE ? (int8_t)s->ext[EXT_OCT + (id - SP_OCT)]
              : id >= SP_E2_ATK ? mod_get(ch, id) : sp_get(s, id);
    if (fi < 0 || (id < SP_N && ovr[ch][id] != OVR_NONE))
        return v * 10;
    return v * 10 + (int32_t)fine_nib(s, &smod[ch], (uint32_t)fi);
}
static int32_t tab10(const int32_t *tab, int32_t h)   /* a 128-point table at h tenths: between its points */
{
    int32_t i = clamp(h, 0, 1270) / 10, f = clamp(h, 0, 1270) % 10;
    return i < 127 ? tab[i] + (tab[i + 1] - tab[i]) * f / 10 : tab[127];
}
int32_t synth_param(uint32_t ch, uint32_t id)
{
    if (id >= SP_OCT && id <= SP_FINE)   /* (the sound's own pitch, in its spare extras) */
        return (int8_t)snd[ch % NCH].ext[EXT_OCT + (id - SP_OCT)];
    if (id == SP_TRIM)
        return (int8_t)snd[ch % NCH].rsv[0];
    return id >= SP_E2_ATK && id < SP_N ? mod_get(ch, id) : sp_get(&snd[ch % NCH], id);
}
void synth_param_range(uint32_t ch, uint32_t id, int32_t *lo, int32_t *hi)
{
    const param_desc_t *d = desc_of(ch % NCH, id % SP_N);
    *lo = d->min;
    *hi = d->max;
}
void synth_param_set(uint32_t ch, uint32_t id, int32_t v)
{
    int32_t lo, hi;
    ch %= NCH;
    if (id >= SP_N)
        return;
    if (id == SP_MONO && ENGINES[snd[ch].engine]->oneshot)
        return;                          /* (a kit is always poly) */
    if (id >= SP_X0 && desc_of(ch, id) == &D_NOX)
        return;
    synth_param_range(ch, id, &lo, &hi);
    if (id >= SP_OCT && id <= SP_FINE)
        snd[ch].ext[EXT_OCT + (id - SP_OCT)] = (uint8_t)(int8_t)clamp(v, lo, hi);
    else if (id == SP_TRIM) {            /* (a trim given: this sound's own, kept; the factory's not given again) */
        snd[ch].rsv[0] = (uint8_t)(int8_t)clamp(v, lo, hi);
        snd[ch].rsv[1] |= TRIM_SET | TRIM_V2;
    } else if (id >= SP_E2_ATK)
        mod_put(ch, id, clamp(v, lo, hi));
    else
        sp_put(&snd[ch], id, clamp(v, lo, hi));
    {                                    /* (a whole value set: its fine part none) */
        int fi = fine_index(ch, id);
        if (fi >= 0)
            fine_set_nib(ch, (uint32_t)fi, 0);
    }
}
int32_t synth_sync_step(int32_t v, int32_t d)   /* SYNC v moved d along SYNC_ORDER (held at its ends) */
{
    int32_t i;
    for (i = 0; i < (int32_t)NSYNC && SYNC_ORDER[i] != v; i++)
        ;
    i = clamp((i < (int32_t)NSYNC ? i : 0) + d, 0, (int32_t)NSYNC - 1);
    return SYNC_ORDER[i];
}
int synth_param_fine(uint32_t ch, uint32_t id) { return id < SP_N && fine_index(ch % NCH, id) >= 0; }
int32_t synth_param_hr(uint32_t ch, uint32_t id)   /* the value in tenths of a step: value x 10 + its fine part */
{
    int fi = id < SP_N ? fine_index(ch % NCH, id) : -1;
    return synth_param(ch, id) * 10 + (fi < 0 ? 0 : (int32_t)fine_nib(&snd[ch % NCH], &smod[ch % NCH], (uint32_t)fi));
}
void synth_param_set_hr(uint32_t ch, uint32_t id, int32_t h)   /* held to its range; a parameter with no fine part:
                                          * h / 10, rounded */
{
    int32_t lo, hi, v;
    int fi;
    ch %= NCH;
    if (id >= SP_N)
        return;
    fi = fine_index(ch, id);
    synth_param_range(ch, id, &lo, &hi);
    if (fi < 0) {
        synth_param_set(ch, id, (h + (h < 0 ? -5 : 5)) / 10);
        return;
    }
    h = clamp(h, lo * 10, hi * 10);
    v = h >= 0 ? h / 10 : -((-h + 9) / 10);   /* (floor: -12.3 is -13 and 7 tenths) */
    synth_param_set(ch, id, v);
    if (synth_param(ch, id) == v)
        fine_set_nib(ch, (uint32_t)fi, (uint32_t)(h - v * 10));
}
void synth_param_turn(uint32_t ch, uint32_t id, int32_t d)
{
    int32_t lo, hi;
    if (id == SP_LFO_SYNC || id == SP_L2_SYNC) {   /* (slow to fast, whatever the values' order) */
        synth_param_set(ch, id, synth_sync_step(synth_param(ch, id), d));
        return;
    }
    synth_param_range(ch, id, &lo, &hi);
    if (hi - lo > 100)
        d *= 2;                          /* a wide range moves two a detent */
    if (synth_param_fine(ch, id))        /* (its fine part kept) */
        synth_param_set_hr(ch, id, synth_param_hr(ch, id) + d * 10);
    else
        synth_param_set(ch, id, synth_param(ch, id) + d);
}
void synth_param_turn_fine(uint32_t ch, uint32_t id, int32_t d)   /* OCT- held: a tenth a detent where it has tenths,
                                          * else one step (not two) */
{
    if (synth_param_fine(ch, id))
        synth_param_set_hr(ch, id, synth_param_hr(ch, id) + d);
    else
        synth_param_set(ch, id, synth_param(ch, id) + d);
}
const char *synth_param_label(uint32_t ch, uint32_t id) { return desc_of(ch % NCH, id % SP_N)->label; }
const char *const *synth_param_names(uint32_t ch, uint32_t id)   /* an enum's labels (min .. max), 0 a number */
{
    const param_desc_t *d = desc_of(ch % NCH, id % SP_N);
    return d->fmt == F_ENUM ? d->names : 0;
}
int32_t synth_param_default(uint32_t ch, uint32_t id) { return desc_of(ch % NCH, id % SP_N)->def; }
uint32_t synth_knob_param(uint32_t ch, uint32_t k) { return ENGINES[snd[ch % NCH].engine]->knob[k % SYN_KNOBS]; }

static void num(int32_t v, char *b)
{
    char t[12];
    int n = 0;
    uint32_t u = (uint32_t)(v < 0 ? -v : v);
    do
        t[n++] = (char)('0' + u % 10u);
    while ((u /= 10u) && n < 11);
    if (v < 0)
        *b++ = '-';
    while (n)
        *b++ = t[--n];
    *b = 0;
}

static void copy7(char *out, const char *s)
{
    uint32_t i;
    for (i = 0; i < 7u && s[i]; i++)
        out[i] = s[i];
    out[i] = 0;
}

/* the LFOs' values in their own units: a rate in Hz (SYNC on: SYNC), a delay or a fade in ms or s, SMOOTH as its time,
 * the start in degrees (fx.c's curves) */
static float lfo_hz_of(uint32_t wide, float v)   /* RATE v (0..127, tenths in the fraction): Hz */
{
    return wide ? 0.01f * fm_exp2f(v / 8.92f) : 0.05f * fm_exp2f(v / 14.0f);
}
static int fine_text;                    /* (lfo_text: the rate from synth_param_text_hr, in tenths) */
static int lfo_text(uint32_t ch, uint32_t id, int32_t v, char *out)
{
    const synth_mod2_t *m = &smod2[ch % NCH];
    float x;
    char t[12];
    uint32_t n;
    if (id == SP_LFO_RATE || id == SP_L2_RATE) {
        int two = id == SP_L2_RATE, c;
        if (two ? m->l2_sync : snd[ch % NCH].lfo_sync) {
            copy7(out, "SYNC");
            return 1;
        }
        x = lfo_hz_of(two || (m->l1_mode & 2u), (float)v / (fine_text ? 10.0f : 1.0f));
        c = (int)(x * 100.0f + 0.5f);
        num(c / 100, t);
        for (n = 0; t[n]; n++)
            ;
        if (c < 10000 && c >= 1000 && fine_text) {   /* (fine: a tenth from 10 Hz) */
            t[n++] = '.';
            t[n++] = (char)('0' + c / 10 % 10);
        } else if (c < 1000) {           /* (two decimals under 10 Hz, none above) */
            t[n++] = '.';
            t[n++] = (char)('0' + c / 10 % 10);
            t[n++] = (char)('0' + c % 10);
        }
        t[n++] = 'H', t[n++] = 'Z', t[n] = 0;
        copy7(out, t);
        return 1;
    }
    if (id == SP_LFO_FADE || id == SP_L2_FADE || id == SP_LFO_DELAY || id == SP_L2_DELAY
        || id == SP_LFO_SMOOTH || id == SP_L2_SMOOTH) {
        int ms;
        if (!v) {
            copy7(out, "OFF");
            return 1;
        }
        ms = id == SP_LFO_SMOOTH || id == SP_L2_SMOOTH ? (int)(0.726f * (1.0f + 0.03f * (float)(v * v)) + 0.5f)
                                                        : (int)(1.0f + 4000.0f * fm_powf((float)v / 127.0f, 3.0f) + 0.5f);
        if (ms < 1000) {
            num(ms, t);
            for (n = 0; t[n]; n++)
                ;
            t[n++] = 'M', t[n++] = 'S', t[n] = 0;
        } else {
            num(ms / 1000, t);
            for (n = 0; t[n]; n++)
                ;
            t[n++] = '.', t[n++] = (char)('0' + ms / 100 % 10), t[n++] = 'S', t[n] = 0;
        }
        copy7(out, t);
        return 1;
    }
    if (id == SP_LFO_PHASE || id == SP_L2_PHASE) {   /* (a cycle 128: 0 .. 357 degrees) */
        num(v * 360 / 128, t);
        copy7(out, t);
        return 1;
    }
    return 0;
}

static void dec_text(int32_t v10, const char *unit, char *out);
void synth_param_text(uint32_t ch, uint32_t id, int32_t v, char *out)
{
    const param_desc_t *ds = desc_of(ch % NCH, id % SP_N);
    if (id == SP_TRIM) {                 /* (half dB: in dB, a decimal) */
        dec_text(v * 5, "DB", out);
        return;
    }
    if (lfo_text(ch, id, v, out))
        return;
    if (snd[ch % NCH].engine == E_FM6 && id == SP_E7) {   /* FM6's SLOT, ALG */
        char b[6];
        copy7(out, synth_fm6_slot_name(v, b));
        return;
    }
    if (snd[ch % NCH].engine == E_FM6 && id == SP_E0 && v == 0) {
        copy7(out, "PAT");
        return;
    }
    switch (ds->fmt) {
    case F_ENUM:
        if (ds->names && v >= ds->min && v <= ds->max) {
            copy7(out, ds->names[v - ds->min]);
            return;
        }
        break;
    case F_ONOFF:
        copy7(out, v ? "ON" : "OFF");
        return;
    case F_PCT:
        num(v * 100 / 127, out);
        return;
    case F_BIPCT:
        num(v * 100 / 64, out);
        return;
    default:
        if (ds->names && v >= ds->min && v - ds->min < 9 && ds->names[0]) {   /* (NOISE's LEN names) */
            uint32_t k = 0;
            while (ds->names[k] && (int32_t)k < v - ds->min)
                k++;
            if (ds->names[k] && (int32_t)k == v - ds->min) {
                copy7(out, ds->names[k]);
                return;
            }
        }
        break;
    }
    num(v, out);
}

/* a value in tenths with one decimal and a unit: "12.3CT", "-4.0%" */
static void dec_text(int32_t v10, const char *unit, char *out)
{
    char t[16];
    uint32_t n = 0, a = (uint32_t)(v10 < 0 ? -v10 : v10);
    if (v10 < 0)
        t[n++] = '-';
    num((int32_t)(a / 10u), t + n);
    while (t[n])
        n++;
    t[n++] = '.';
    t[n++] = (char)('0' + a % 10u);
    while (*unit && n < 15u)
        t[n++] = *unit++;
    t[n] = 0;
    copy7(out, t);
}
static void hz_text(float hz, char *out)   /* 83.4HZ, 834HZ, 1.25K, 12.4K */
{
    char t[12];
    uint32_t n;
    if (hz >= 1000.0f) {
        int32_t c = (int32_t)(hz / (hz >= 10000.0f ? 100.0f : 10.0f) + 0.5f);
        num(c / (hz >= 10000.0f ? 10 : 100), t);
        for (n = 0; t[n]; n++)
            ;
        t[n++] = '.';
        if (hz < 10000.0f)
            t[n++] = (char)('0' + c / 10 % 10);
        t[n++] = (char)('0' + c % 10);
        t[n++] = 'K', t[n] = 0;
    } else if (hz >= 100.0f) {
        num((int32_t)(hz + 0.5f), t);
        for (n = 0; t[n]; n++)
            ;
        t[n++] = 'H', t[n++] = 'Z', t[n] = 0;
    } else {
        dec_text((int32_t)(hz * 10.0f + 0.5f), "HZ", t);
    }
    copy7(out, t);
}
static void ms_text(float ms, char *out)   /* 4.3MS, 125MS, 1.25S */
{
    char t[12];
    uint32_t n;
    if (ms < 10.0f)
        dec_text((int32_t)(ms * 10.0f + 0.5f), "MS", t);
    else if (ms < 1000.0f) {
        num((int32_t)(ms + 0.5f), t);
        for (n = 0; t[n]; n++)
            ;
        t[n++] = 'M', t[n++] = 'S', t[n] = 0;
    } else {
        int32_t c = (int32_t)(ms / 10.0f + 0.5f);
        num(c / 100, t);
        for (n = 0; t[n]; n++)
            ;
        t[n++] = '.', t[n++] = (char)('0' + c / 10 % 10), t[n++] = (char)('0' + c % 10), t[n++] = 'S', t[n] = 0;
    }
    copy7(out, t);
}
/* a parameter that has tenths, h in tenths, in its own units: the cutoffs in Hz, the times in ms or s, the rates in
 * Hz, DETUNE and FINE in cents, the depths and amounts in % of their reach, the rest with a decimal; fine: the decimal
 * shown even at .0 (OCT- held) */
static int text_fine;
void synth_text_fine(int on) { text_fine = on; }
void synth_param_text_hr(uint32_t ch, uint32_t id, int32_t h, char *out)
{
    const param_desc_t *ds;
    int fine = text_fine;                /* (OCT- held: the decimal always) */
    ch %= NCH;
    if (!synth_param_fine(ch, id)) {
        synth_param_text(ch, id, (h + (h < 0 ? -5 : 5)) / 10, out);
        return;
    }
    ds = desc_of(ch, id);
    if (id == SP_LFO_RATE || id == SP_L2_RATE) {
        fine_text = 1;
        lfo_text(ch, id, h, out);
        fine_text = 0;
        return;
    }
    if (id == SP_CUT || (id == ecut_of(ch) && ds->fmt == F_CUTOFF)) {
        hz_text(30.0f * fm_exp2f((float)h / 1270.0f * 9.0589f), out);   /* (30 Hz .. 16 kHz: 2^9.0589 = 533) */
        return;
    }
    if (id == SP_ATK || id == SP_DEC || id == SP_REL || id == SP_E2_ATK || id == SP_E2_DEC || id == SP_E2_REL) {
        float x = (float)h / 1270.0f;
        ms_text(1.0f + 4000.0f * x * x * x, out);
        return;
    }
    if (id == SP_DTUNE) {                /* UNI's: +-cents, its square (events) */
        dec_text(h * h * 5 / 16129 + 2, "CT", out);
        return;
    }
    if (id == SP_FINE) {
        dec_text(h, "CT", out);
        return;
    }
    if (id == SP_LFO_PIT || id == SP_LFO_FLT || id == SP_LFO_SHP || id == SP_M7_AMT || id == SP_M8_AMT) {
        dec_text(h * 1000 / 630, "%", out);   /* (63: all of its reach) */
        return;
    }
    if (ds->fmt == F_PCT) {
        dec_text(h * 1000 / 1270, "%", out);
        return;
    }
    if (h % 10 || fine)
        dec_text(h, "", out);
    else
        synth_param_text(ch, id, h / 10, out);
}

int32_t synth_lock_now(uint32_t ch, uint32_t id) { return id < SP_N ? ovr[ch % NCH][id] : OVR_NONE; }
void synth_lock(uint32_t ch, uint32_t id, int32_t v)
{
    if (id < SP_N && SP_LOCKABLE(id)) {
        ovr[ch % NCH][id] = (int16_t)v;
        if (v != OVR_NONE)
            ovr_any[ch % NCH] = 1;
    }
}
void synth_unlock(uint32_t ch)
{
    uint32_t i;
    for (i = 0; i < SP_N; i++)
        ovr[ch % NCH][i] = OVR_NONE;
}

/* --------------------------------------------------------------- notes --- */
static void q_put(uint32_t on, uint32_t ch, uint32_t note, uint32_t vel)
{
    uint32_t w = q_w;
    if (w - q_r >= QN)
        return;                          /* full: dropped (128 notes within a block) */
    q[w % QN].on = (uint8_t)on;
    q[w % QN].ch = (uint8_t)(ch % NCH);
    q[w % QN].note = (uint8_t)(note & 127u);
    q[w % QN].vel = (uint8_t)vel;
    q_w = w + 1u;
}

void synth_note_on(uint32_t ch, uint32_t note, uint32_t vel) { q_put(1, ch, note, vel ? vel : 1u); }
void synth_note_off(uint32_t ch, uint32_t note) { q_put(0, ch, note, 0); }
void synth_pressure(uint32_t ch, uint32_t note, uint32_t prs) { q_put(2, ch, note, prs > 127u ? 127u : prs); }
void synth_ch_off(uint32_t ch) { q_put(3, ch, 0, 0); }

void synth_pressure_mode(uint32_t mode) { prs_mode = (uint8_t)(mode % PRS_NMODES); }
const char *synth_pressure_name(uint32_t mode)
{
    static const char *const N[PRS_NMODES] = {"OFF", "FILTER", "VOLUME", "BOTH"};
    return N[mode % PRS_NMODES];
}
void synth_all_off(void) { all_off = 1; }

/* -------------------------------------------------------------- the mix --- */
/* mute and solo: a channel sounds when it is not muted and, while any is soloed, is soloed itself; its gain glides
 * over a block to the new state, so nothing clicks. Each channel's peak, kept by the render for the screen's meters */
static volatile uint8_t mute_mask, solo_mask;
static uint8_t level[NCH];               /* 0..127 */
static int32_t ch_gain[NCH];             /* Q8, the render's (level and mute) */
static int8_t trim_hdb[NCH] = {0, 0, 0, 0, 0, 0};   /* the trim the Q8 below was made for (half dB) */
static int32_t trim_q8[NCH] = {256, 256, 256, 256, 256, 256};   /* the sound's trim (sound_t rsv[0]), Q8 */
static float dcb[4];                     /* the output's DC blocker: l x1, l y1, r x1, r y1 */
/* the output's level: the sounds are matched to -19 LUFS at MASTER half way (a note at velocity 100), an instrument's
 * level with headroom, so the limiter seldom works and MASTER at the top is loud, not hot (-7 LUFS) */
#define OUT_LEVEL 0.5f
/* the FM-1's CPU leaves a register a bit off now and then when a 32x32->64 multiply is inlined beside loads (fm1-base
 * felucca-bsp docs/CPU.md; the build lists the functions): in the render's loops such products go through these, out of
 * line, the product used at once */
__attribute__((noinline)) static int32_t mul_sh8_sat22(int32_t a, int32_t b)
{
    int64_t v = ((int64_t)a * b) >> 8;
    return v > 0x3FFFFF ? 0x3FFFFF : v < -0x3FFFFF ? -0x3FFFFF : (int32_t)v;
}
__attribute__((noinline)) static int32_t mul_sh12(int32_t a, int32_t b) { return (int32_t)(((int64_t)a * b) >> 12); }
static inline int32_t sat22(int64_t v) { return v > 0x3FFFFF ? 0x3FFFFF : v < -0x3FFFFF ? -0x3FFFFF : (int32_t)v; }
static inline int32_t sat32(int64_t v) { return v > 0x3FFFFFFF ? 0x3FFFFFFF : v < -0x3FFFFFFF ? -0x3FFFFFFF : (int32_t)v; }
static int32_t sound_trim_q8(uint32_t ch)   /* the channel's sound's trim, Q8, from its half decibels (cached) */
{
    int8_t h = (int8_t)snd[ch].rsv[0];
    if (h < -36)
        h = -36;                         /* (-18 .. +60 dB: the mix's products in 64 bits, held to the 32-bit range, so a
                                          * quiet engine's big trim cannot wrap however loud a note of it gets) */
    if (h > 120)
        h = 120;
    if (h != trim_hdb[ch]) {
        trim_hdb[ch] = h;
        trim_q8[ch] = (int32_t)(256.0f * fm_exp2f((float)h * 0.5f / 6.0206f) + 0.5f);
    }
    return trim_q8[ch];
}
static uint16_t ch_quiet[NCH];           /* blocks since the channel last had a voice (the render skips it after a while) */
static volatile int32_t ch_peak[NCH];
void synth_mute(uint32_t mask) { mute_mask = (uint8_t)(mask & 0x3Fu); }
void synth_solo(uint32_t mask) { solo_mask = (uint8_t)(mask & 0x3Fu); }
void synth_set_level(uint32_t ch, uint32_t l) { level[ch % NCH] = (uint8_t)(l > 127u ? 127u : l); }
uint32_t synth_get_level(uint32_t ch) { return level[ch % NCH]; }
int synth_audible(uint32_t ch)
{
    uint32_t b = 1u << (ch % NCH);
    return !(mute_mask & b) && (!solo_mask || (solo_mask & b));
}
int32_t synth_peak(uint32_t ch)
{
    int32_t p = ch_peak[ch % NCH];
    ch_peak[ch % NCH] = 0;
    return p;
}
void synth_panic(void) { silence = 1; }
/* the render ran close to its time (app.c): the oldest sounding voice let go fast (its level halved, released), so a
 * thick chord thins out instead of the audio breaking up */
void synth_shed(void)
{
    uint32_t ch, k, best = 0xFFFFFFFFu, bc = 0, bk = 0;
    for (ch = 0; ch < NCH; ch++)
        for (k = 0; k < NVOICE; k++) {
            voice_t *v = &trk[ch].v[k];
            if (v->active && v->stage && shed_q[ch][k] == 32767 && v->age < best) {
                best = v->age;
                bc = ch;
                bk = k;
            }
        }
    if (best != 0xFFFFFFFFu)
        shed_q[bc][bk] = 32766;          /* (channel_block fades it out) */
}
int synth_fm6_mute(uint32_t ch, uint32_t op)   /* FM6: an operator silent or back; 1 silent */
{
    fm6_mute[ch % NPART] ^= (uint8_t)(1u << (op % 6u));
    return fm6_mute[ch % NPART] >> (op % 6u) & 1u;
}
uint32_t synth_fm6_mutes(uint32_t ch) { return fm6_mute[ch % NPART]; }
int synth_lane_mute(uint32_t ch, uint32_t lane)   /* DRUM: a lane muted or back; 1 muted now */
{
    trk[ch % NCH].lmute ^= (uint8_t)(1u << (lane & 7u));
    return trk[ch % NCH].lmute >> (lane & 7u) & 1u;
}
uint32_t synth_lane_mutes(uint32_t ch) { return trk[ch % NCH].lmute; }
static volatile uint32_t lowcut_on;
static float lc[4];
void synth_lowcut(int on) { lowcut_on = on != 0; }

/* the graph view: the channel's output as it plays, its newest voice's envelope, its LFO's phase */
#define SCOPE_N 512u
static int16_t scope_buf[SCOPE_N];
static volatile uint32_t scope_w, scope_ch = NCH;
void synth_scope_ch(uint32_t ch) { scope_ch = ch < NCH ? ch : NCH; }
uint32_t synth_scope(int16_t *out, uint32_t n)
{
    uint32_t w = scope_w, i, start, back = n + 128u;
    if (n > SCOPE_N - 128u)
        n = SCOPE_N - 128u;
    start = w - back;                    /* a rising zero crossing in the oldest 128, so a wave stands still */
    for (i = 0; i < 127u; i++)
        if (scope_buf[(start + i) % SCOPE_N] < 0 && scope_buf[(start + i + 1u) % SCOPE_N] >= 0)
            break;
    start += i < 127u ? i + 1u : 0u;
    for (i = 0; i < n; i++)
        out[i] = scope_buf[(start + i) % SCOPE_N];
    return n;
}
int32_t synth_env_now(uint32_t ch, uint32_t *stage)
{
    uint32_t k, best = 0;
    int32_t e = 0;
    *stage = 0;
    for (k = 0; k < NVOICE; k++) {
        const voice_t *v = &trk[ch % NCH].v[k];
        if (v->active && v->stage && v->age >= best) {
            best = v->age;
            e = v->env >> 9;
            *stage = v->stage;
        }
    }
    return e;
}

uint32_t synth_voices(uint32_t ch)
{
    uint32_t k, n = 0;
    for (k = 0; k < NVOICE; k++)
        n += trk[ch % NCH].v[k].active;
    return n;
}

int synth_drum_lane(uint32_t note) { int l = (int)drum_lane(note); return l >= 0 && l < 8 ? l : -1; }

uint32_t synth_voice_view(uint32_t ch, synth_vview_t *out)
{
    uint32_t k, n = 0;
    ch %= NCH;
    for (k = 0; k < NVOICE && k < SYN_VMAX; k++) {
        const voice_t *v = &trk[ch].v[k];
        int32_t a = last_amp[ch][k];
        if (!v->active)
            continue;
        out[n].slot = (uint8_t)k;
        out[n].note = v->note;
        out[n].vel = v->vel;
        out[n].gate = v->gate;
        out[n].amp = (uint8_t)(a <= 0 ? 0 : a >= 32767 ? 255 : a >> 7);
        out[n].start = v->age;
        n++;
    }
    return n;
}

/* ---------------------------------------------------------- the effects --- */
/* the delay: one line, its time a note value at the tempo, its repeats through a one-pole (TONE); the reverb: four
 * combs with damping, two all-passes (Schroeder / Moorer, as Freeverb lays them out). Both mono in, the same on both
 * sides; their buffers in the pool */
#define DLY_N 22050u                      /* at half rate: 1 s */
#define RV_C0 1116u
#define RV_C1 1188u
#define RV_C2 1277u
#define RV_C3 1356u
#define RV_A0 556u
#define RV_A1 441u
static int16_t dly_buf[DLY_N] PLAT_POOL;
static int16_t rv_buf[RV_C0 + RV_C1 + RV_C2 + RV_C3 + RV_A0 + RV_A1] PLAT_POOL;
static const uint16_t RV_LEN[6] = {RV_C0, RV_C1, RV_C2, RV_C3, RV_A0, RV_A1};
static uint16_t rv_pos[6];
static int32_t rv_lp[4];
static const uint16_t RV_LEN2[6] = {RV_C0 / 2u, RV_C1 / 2u, RV_C2 / 2u, RV_C3 / 2u, RV_A0 / 2u, RV_A1 / 2u};   /* (at half
                                          * the rate: the lines' lengths in its samples) */
static int32_t rv_xa, rv_r;              /* (the half rate's: its first sample's input, its last result) */
static uint8_t rv_ph;
static uint32_t dly_w, dly_half;
static int32_t dly_prev;
static int32_t dly_lp;
static uint32_t tempo10 = 1200;
static int16_t fxv[FX_N] = {3, 50, 90, 70, 70, 50, 60};
static const char *const N_DTIME[] = {"1/32", "1/16", "1/16D", "1/8", "1/8D", "1/4", "1/4D", "1/2"};
static const uint16_t DTIME_X8[] = {1, 2, 3, 4, 6, 8, 12, 16};   /* eighths of a quarter note */
static const struct { const char *label; int16_t lo, hi; } FXD[FX_N] = {
    {"TIME", 0, 7}, {"FDBK", 0, 127}, {"TONE", 0, 127}, {"LEVEL", 0, 127},
    {"SIZE", 0, 127}, {"DAMP", 0, 127}, {"LEVEL", 0, 127},
};
static volatile uint32_t click_n;        /* the metronome: samples left */
static uint32_t click_ph, click_inc;

int32_t synth_fx(uint32_t id) { return id < FX_N ? fxv[id] : 0; }
void synth_fx_set(uint32_t id, int32_t v)
{
    if (id < FX_N)
        fxv[id] = (int16_t)clamp(v, FXD[id].lo, FXD[id].hi);
}
void synth_fx_turn(uint32_t id, int32_t d)
{
    if (id < FX_N)
        synth_fx_set(id, fxv[id] + (FXD[id].hi > 100 ? 2 * d : d));
}
const char *synth_fx_label(uint32_t id) { return id < FX_N ? FXD[id].label : ""; }
void synth_fx_text(uint32_t id, char *out)
{
    if (id == FX_DTIME)
        copy7(out, N_DTIME[fxv[id] & 7]);
    else
        num(synth_fx(id), out);
}
int32_t synth_fx_pos(uint32_t id)
{
    if (id >= FX_N)
        return 0;
    return (fxv[id] - FXD[id].lo) * 255 / (FXD[id].hi - FXD[id].lo);
}
void synth_tempo(uint32_t bpm10) { tempo10 = bpm10 < 200u ? 200u : bpm10 > 3000u ? 3000u : bpm10; }
void synth_click(uint32_t accent)
{
    click_inc = accent ? 2 * 97391u * 1000u : 97391u * 1400u;   /* (2^32 / FS a Hz) */
    click_ph = 0;
    click_n = FS / 40u;                  /* 25 ms */
}

static uint32_t dly_samples(void)
{
    uint32_t q = FS * 600u / tempo10;    /* a quarter note in samples (FS * 60 / BPM) */
    uint32_t d = q * DTIME_X8[fxv[FX_DTIME] & 7] / 8u;
    return d >= 2u * DLY_N - 4u ? 2u * DLY_N - 4u : d < 2u ? 2u : d;
}

/* a x b / 32768 rounded towards zero: the loops' quiet tails die out instead of sticking at a step (a limit cycle) */
static inline int32_t mulz15(int32_t a, int32_t b)
{
    int32_t p = a * b;
    return p < 0 ? -((-p) >> 15) : p >> 15;
}

static inline int32_t mulr15(int32_t a, int32_t b) { return (a * b + 16384) >> 15; }   /* rounded: a one-pole reaches its input */

/* one sample of the effects: the sends in (dl, rv, in the mix's units), their sum out */
static uint32_t fx_quiet;                /* samples since the delay or the reverb last wrote anything above -80 dB */
static inline int32_t fx_tick(int32_t dl, int32_t rv, uint32_t dly_d, int32_t dfb, int32_t dtone, int32_t dlvl,
                              int32_t rfb, int32_t rdamp, int32_t rlvl)
{
    int32_t y, out = 0, x, k;
    int16_t *b;
    uint32_t i, base, pos = 2u * DLY_N + 2u * dly_w + dly_half - dly_d, r;
    pos = pos >= 2u * DLY_N ? pos - 2u * DLY_N : pos;   /* (no divide a sample: 22050 is no power of two) */
    r = pos >> 1;
    /* delay: the line holds the mix's units / 4, a sample for every two (read between them) */
    y = (pos & 1u) ? (dly_buf[r] + dly_buf[r + 1u >= DLY_N ? 0u : r + 1u]) * 2 : dly_buf[r] * 4;
    dly_lp += mulr15(y - dly_lp, dtone);
    x = (dl >> 2) + mulz15(dly_lp >> 2, dfb);
    if (dly_half) {
        dly_buf[dly_w] = (int16_t)clamp((x + dly_prev) >> 1, -32767, 32767);
        dly_w = dly_w + 1u >= DLY_N ? 0u : dly_w + 1u;
    }
    dly_prev = x;
    dly_half ^= 1u;
    out += y * dlvl >> 7;
    /* reverb: the combs in parallel, the all-passes in series; at half the rate, as the delay (measured on the FM-1:
     * its six lines, read and written every sample, were the effects' biggest cost), each line half as long in
     * samples so the same times, the damping squared so the same tone, the output between its last two results */
    x = rv >> 3;
    if (!rv_ph) {                        /* (the first of two samples: kept; the last result out) */
        rv_xa = x;
        y = rv_r;
    } else {
        int32_t xin = (rv_xa + x) >> 1, r = 0, damp2 = 32767 - ((rdamp * rdamp) >> 15);
        base = 0;
        for (i = 0; i < 4u; i++) {
            b = rv_buf + base;
            k = b[rv_pos[i]];
            r += k;
            rv_lp[i] += mulr15(k - rv_lp[i], damp2);
            b[rv_pos[i]] = (int16_t)clamp(xin + mulz15(rv_lp[i], rfb), -32767, 32767);
            rv_pos[i] = rv_pos[i] + 1u >= RV_LEN2[i] ? 0u : (uint16_t)(rv_pos[i] + 1u);
            base += RV_LEN[i];
        }
        for (i = 4u; i < 6u; i++) {
            b = rv_buf + base;
            k = b[rv_pos[i]];
            b[rv_pos[i]] = (int16_t)clamp(r + k / 2, -32767, 32767);
            r = k - r;
            rv_pos[i] = rv_pos[i] + 1u >= RV_LEN2[i] ? 0u : (uint16_t)(rv_pos[i] + 1u);
            base += RV_LEN[i];
        }
        y = (rv_r + r) >> 1;
        rv_r = r;
    }
    rv_ph ^= 1u;
    out += y * rlvl >> 5;
    if ((x > 3 || x < -3 || y > 3 || y < -3 || dly_prev > 3 || dly_prev < -3))
        fx_quiet = 0;
    else if (fx_quiet < 0xFFFFFFu)
        fx_quiet++;
    return out;
}

static void synth_duck_hit(void);
/* the render's side: a voice for a note (a free one, else the oldest released, else the oldest) */
static voice_t *voice_for(track_t *t, const engine_t *e, uint32_t mono, uint32_t note, uint32_t *idx)
{
    uint32_t k, best = 0, cap = (mono == 1u || mono == 2u) ? 1u : (e->poly && e->poly < NVOICE ? e->poly : NVOICE);
    uint32_t best_age = 0xFFFFFFFFu;
    int best_rel = 0;
    if (snd[t - trk].alloc == 1u)        /* ALLOC REUSE: the voice that played this note, if it is free or let go */
        for (k = 0; k < cap; k++)
            if (t->v[k].note == note && (!t->v[k].active || !t->v[k].gate)) {
                *idx = k;
                return &t->v[k];
            }
    for (k = 0; k < cap; k++) {
        voice_t *v = &t->v[k];
        int rel = v->stage == 3u;
        if (!v->active) {
            *idx = k;
            return v;
        }
        if ((rel && !best_rel) || (rel == best_rel && v->age < best_age)) {
            best = k;
            best_age = v->age;
            best_rel = rel;
        }
    }
    *idx = best;
    return &t->v[best];
}

/* nullwave's engines whose ph[] is the note's own state (a sample's position, an exciter's age, a vowel's glide), not
 * an oscillator's phase: a voice taken for a new note starts them afresh (kept, the new note played the old one's end:
 * silence on PHYS and SAMPLE when a chord took voices) */
static int own_state(const engine_t *e)
{
    return e == &ENG_PHYS || e == &ENG_SAMPLE || e == &ENG_GRAIN || e == &ENG_SLICE || e == &ENG_VOICE;
}
/* the voices' cost, all channels together: each engine's voice weighed (in 0.1 % of the FM-1's render time, from
 * the host's measure, x40), their sum kept under a budget. A note that would go over it takes the place of the voice
 * that matters least anywhere (one already let go, the quietest; else the oldest of the heaviest), faded over four
 * blocks; and the budget follows the render's real load (synth_load, from app.c): tighter when a block runs long,
 * back up when it is easy again. So a loop of FM6 chords with effects thins out a little before it can overload */
static int voice_shed(int32_t except_ch, uint32_t except_k, int said);
static int v_gate_of(uint32_t ch, uint32_t k) { return trk[ch].v[k].gate; }
/* each engine's voice, as the FM-1 measured it (0.1.4-dev22, tools/fm1probe: the most each engine took in a second
 * with the pool full, over its eight voices), in 0.1 % of the FM-1's time (synth.c ENGINES' order) */
static const uint8_t ENG_COST[] = {30, 65, 45, 6, 22, 17, 34, 30, 23, 22, 25, 5, 28, 30};   /* (PHASE: 45, its
                                          * chords measured on the FM-1 at dev31) */
#define VB_DEF 470u                      /* the voices' share, their control counted: 47 %; the rest (measured: the
                                          * effects and the output ~18 %, the channels' set-up ~12 %, the interrupts) keeps
                                          * the render's slowest block under ~85 % with every channel busy (BENCH) */
#define VB_MIN 160u
static uint32_t vbudget = VB_DEF, vb_easy, vb_hot;
static uint32_t wb_ons;                  /* (the notes started in the render running: prf_block's worst render) */
#define VC_CTL 25u                       /* (each voice's control on top of its engine: its envelope, its LFOs, its
                                          * slots, its share of the channel's filter and post; measured: the channels'
                                          * time less their engines', ~2.5 % a voice with the pool full) */
static uint32_t eng_cost(uint32_t ch) { return (run_eng[ch] < sizeof ENG_COST ? ENG_COST[run_eng[ch]] : 10u) + VC_CTL; }
static uint32_t voices_cost(void)        /* the voices sounding, weighed (not those fading out: shedding one more
                                          * could not lower it, and the budget would shed held notes for nothing; their
                                          * fade is short instead) */
{
    uint32_t ch, k, c = 0;
    for (ch = 0; ch < NCH; ch++)
        for (k = 0; k < NVOICE; k++)
            if (trk[ch].v[k].active && shed_q[ch][k] == 32767)
                c += eng_cost(ch);
    return c;
}
static int voice_shed_one(int32_t except_ch, uint32_t except_k)   /* the voice that matters least, faded: 1 one was */
{
    return voice_shed(except_ch, except_k, 1);
}
static int voice_shed(int32_t except_ch, uint32_t except_k, int said)   /* said: counted (the screen: VOICE LIMIT) */
{
    uint32_t ch, k, bc = 0, bk = 0;
    int64_t best = -1;
    for (ch = 0; ch < NCH; ch++)
        for (k = 0; k < NVOICE; k++) {
            voice_t *v = &trk[ch].v[k];
            int64_t score;
            if (!v->active || shed_q[ch][k] != 32767 || ((int32_t)ch == except_ch && k == except_k))
                continue;
            /* (let go first, the quietest of them; then the heaviest, the oldest) */
            score = !v->gate ? ((int64_t)1 << 40) + (32767 - (v->env_out < 0 ? 0 : v->env_out))
                             : ((int64_t)eng_cost(ch) << 32) + (int64_t)(0xFFFFFFFFu - v->age);
            if (prot[ch][v->note >> 5 & 3u] >> (v->note & 31u) & 1u)
                score = (int64_t)(0xFFFFFFFFu - v->age) >> 1;   /* (a drone, a held note: only when nothing else is) */
            if (score > best) {
                best = score;
                bc = ch;
                bk = k;
            }
        }
    if (best < 0)
        return 0;
    if (!said && v_gate_of(bc, bk))
        return 0;                        /* (the pool's own: only a voice already let go, never a held one) */
    shed_q[bc][bk] = 32766;              /* (channel_block fades it out) */
    budget_sheds += said == 1;           /* (2: the budget's own, quietly) */
    return 1;
}
/* the pool, as the FM-1's own firmware: at most POOL_MAX synth voices sounding on all the channels together (a UNI
 * note's three counted; DRUM and SLICE, whose hits are short, apart), the heavy engines at most 3 a channel (their
 * engine's poly). A note past the pool takes the place of a voice already let go (its tail, the quietest), else of
 * the oldest held note on its own channel (as any synth steals a voice), faded over ~12 ms: never the audio running
 * late, never VOICE LIMIT for an ordinary chord */
#define POOL_MAX 8u
static int pool_eng(uint32_t ch) { return run_eng[ch] != E_DRUM && run_eng[ch] != E_SLICE; }
static uint32_t voices_n(void)
{
    uint32_t ch, k, c = 0;
    for (ch = 0; ch < NCH; ch++)
        if (pool_eng(ch))
            for (k = 0; k < NVOICE; k++)
                c += trk[ch].v[k].active && shed_q[ch][k] == 32767;
    return c;
}
static int steal_own(uint32_t ch, uint32_t except_k)   /* the oldest held voice on ch, faded: 1 one was */
{
    uint32_t k, bk = NVOICE, best = 0xFFFFFFFFu;
    for (k = 0; k < NVOICE; k++) {
        const voice_t *v = &trk[ch].v[k];
        if (k != except_k && v->active && shed_q[ch][k] == 32767 && v->age < best) {
            best = v->age;
            bk = k;
        }
    }
    if (bk == NVOICE)
        return 0;
    shed_q[ch][bk] = 32766;
    return 1;
}
static void voices_budget(uint32_t ch, uint32_t k)   /* a voice starts on ch: room made for it */
{
    uint32_t n = 0;
    if (pool_eng(ch))
        while (voices_n() > POOL_MAX && n++ < 6u && (voice_shed((int32_t)ch, k, 0) || steal_own(ch, k)))
            ;
    n = 0;                               /* (the voices' cost, as measured: past the budget, a tail goes, else this
                                          * channel's oldest note, as the pool; never a held note elsewhere) */
    while (voices_cost() > vbudget && n++ < 6u
           && (voice_shed((int32_t)ch, k, 0) || steal_own(ch, k) || voice_shed((int32_t)ch, k, 2)))
        ;                                /* (last: the oldest of the heaviest anywhere, faded, not said: the render
                                          * running late is worse than a long-held note ending) */
}
/* the render's load (app.c, x16 permille of a block's time), each block: the budget stays VB_DEF (the pool above
 * holds the voices); only when a block still runs past ~85 % three blocks in a row is a voice shed at once (the last
 * resort, VOICE LIMIT on the screen) */
void synth_load(uint32_t p)
{
    uint32_t used = voices_cost();
    vbudget = VB_DEF;
    if (p > 1360u && used > VB_MIN) {
        if (++vb_hot >= 3u) {            /* (three blocks running: not a single slow one) */
            vb_hot = 0;
            voice_shed_one(-1, 0);
        }
    } else
        vb_hot = 0;
    vb_easy = 0;
}
float synth_load_ratio(void) { return 1.0f; }
uint32_t synth_budget(void) { return vbudget; }
void synth_budget_reset(void) { vbudget = VB_DEF; vb_easy = 0; }   /* (a song loaded: the budget afresh) */
uint32_t synth_budget_used(void) { return voices_cost(); }

static void voice_start(uint32_t ch, uint32_t note, uint32_t vel)
{
    track_t *t = &trk[ch];
    const engine_t *e = ENGINES[run_eng[ch]];
    uint32_t idx, k;
    voice_t *v = voice_for(t, e, snd[ch].mono, note, &idx);
    int sounding = v->active && v->stage != 0u;
    uint32_t ph0 = v->ph[0], ph1 = v->ph[1], ph2 = v->ph[2];
    int32_t s[8];
    if (run_eng[ch] != snd[ch].engine)   /* (the engine changes at the block: its first notes wait for it) */
        return;
    memcpy(s, v->s, sizeof s);
    v->note = (uint8_t)note;
    v->vel = v->mvel = (uint8_t)vel;
    v->gate = 1;
    v->active = 1;
    shed_q[ch][idx] = 32767;             /* (a voice taken while it faded: its own again) */
    voices_budget(ch, idx);
    wb_ons++;                            /* (the notes started this render: the worst render's record) */
    v->stage = 1;
    v->age = ++vage;
    {                                    /* RND (the slots' source): a value of its own each note, -1..1 */
        static int32_t rs = 0x2468ACE1;
        v->mrnd = (int16_t)((int32_t)(noise32(&rs) >> 16) - 32768);
    }
    shed_q[(uint32_t)(t - trk) % NPART][(uint32_t)(v - t->v) % NVOICE] = 32767;
    v->pitch16 = (int32_t)note * 16;
    if (!sounding || !snd[ch].glide)     /* GLD: from the note before (the glide is in channel_block) */
        v->pitch_cur = v->pitch16;
    v->fine = 0;
    {                                    /* its place across the stereo (SPRD's: centre, left, right, half left, half
                                          * right, round), 64 the middle */
        static const uint8_t POS[5] = {64, 0, 128, 32, 96};
        v->side = snd[ch].mono == 1u || snd[ch].mono == 2u ? 64u : POS[vage % 5u];   /* (MONO, LEG: one voice, centred) */
    }
    vuni[ch][idx] = 0;
    if (!sounding || e->oneshot) {
        v->env = v->env_out = 0;
        last_amp[ch][idx] = 0;
    } else if (snd[ch].mono == 2u) {     /* LEG: the envelope goes on */
        v->stage = 2;
    }
    if (e == &ENG_DRUM && drum_lane(note) == DL_KICK)
        synth_duck_hit();
    prs_to[ch][idx] = 0;                 /* a new note starts with no pressure */
    prs_now[ch][idx] = 0;
    memcpy(t->p, snd[ch].p, sizeof t->p);
    e->note_on(t, v);
    if (sounding && !e->oneshot && !own_state(e)) {   /* a retrigger keeps the phases and the engine's keep slots */
        v->ph[0] = ph0;
        v->ph[1] = ph1;
        v->ph[2] = ph2;
        for (k = 0; k < 8u; k++)
            if (k != 2u && k != 3u && (e->keep >> k & 1u))
                v->s[k] = s[k];
    }
}

static void voice_release(uint32_t ch, uint32_t note)
{
    uint32_t k;
    if (ENGINES[run_eng[ch]]->oneshot)
        return;                          /* (a hit plays out) */
    for (k = 0; k < NVOICE; k++) {
        voice_t *v = &trk[ch].v[k];
        if (v->active && v->gate && v->note == note) {
            v->gate = 0;
            v->stage = 3;
        }
    }
}

static void voice_pressure(uint32_t ch, uint32_t note, uint32_t prs)
{
    uint32_t k;
    for (k = 0; k < NVOICE; k++)
        if (trk[ch].v[k].active && trk[ch].v[k].gate && trk[ch].v[k].note == note)
            prs_to[ch][k] = (uint8_t)prs;
}

static uint8_t mstk_n[NCH];
static void track_reset(uint32_t ch)
{
    mstk_n[ch] = 0;                      /* (the held notes: none, events) */
    memset(trk[ch].v, 0, sizeof trk[ch].v);
    memset(last_amp[ch], 0, sizeof last_amp[ch]);
    memset(&drw_t[ch], 0, sizeof drw_t[ch]);
    memset(drw_v[ch], 0, sizeof drw_v[ch]);
    run_eng[ch] = snd[ch].engine;
}

/* the ADSR once a block: Q15 out */
static int32_t env_tick(voice_t *v, const int16_t *p, const int32_t *h)   /* h: ATK, DEC, REL in tenths */
{
    int32_t sus = (int32_t)clamp(p[P_SUS], 0, 127) << 17;    /* Q24 */
    switch (v->stage) {
    case 1:
        v->env += tab10(atk_step, h[0]);
        if (v->env >= 1 << 24) {
            v->env = 1 << 24;
            v->stage = 2;
        }
        break;
    case 2:
        v->env -= ((v->env - sus) >> 9) * tab10(fall_k, h[1]) >> 6;   /* 32-bit: no 64-bit multiply */
        break;
    case 3:
        v->env -= (v->env >> 9) * tab10(fall_k, h[2]) >> 6;
        if (v->env < (1 << 24) / 2000) {
            v->env = 0;
            v->stage = 0;
            v->active = 0;
        }
        break;
    default:
        break;
    }
    return v->env >> 9;
}

/* ------------------------------------------------------------- render --- */
static int32_t gain_q12;                 /* the master, glided a block at a time */

/* the held notes (MONO, LEG, UNI): a channel's keys down, oldest first, with their velocities, so that letting go of
 * the note that sounds brings back one still held: the most recent (PRIO LAST, last-note priority), the lowest (LOW) or
 * the highest (HIGH). MONO retriggers it (its envelope again, from where it is), LEG goes on legato (no retrigger), both
 * with GLIDE; UNI (several notes, three voices each) plays again a held note whose voices a newer one took. A pedal
 * keeps its notes held (app.c sends their ends when it comes up); a channel's all-off, a new engine, silence clear it */
#define MSTK 12u
static uint8_t mstk[NCH][MSTK], mstk_vel[NCH][MSTK];   /* (150 bytes with mstk_n) */
static int mstk_on(uint32_t ch)          /* the channel keeps its held notes: MONO, LEG, UNI (not a kit) */
{
    return snd[ch].mono != 0u && !ENGINES[run_eng[ch]]->oneshot;
}
static void mstk_del(uint32_t ch, uint32_t note)
{
    uint32_t i, j = 0;
    for (i = 0; i < mstk_n[ch]; i++)
        if (mstk[ch][i] != note)
            mstk[ch][j] = mstk[ch][i], mstk_vel[ch][j] = mstk_vel[ch][i], j++;
    mstk_n[ch] = (uint8_t)j;
}
static void mstk_push(uint32_t ch, uint32_t note, uint32_t vel)
{
    mstk_del(ch, note);
    if (mstk_n[ch] == MSTK) {            /* (full: the oldest forgotten) */
        uint32_t i;
        for (i = 0; i + 1u < MSTK; i++)
            mstk[ch][i] = mstk[ch][i + 1u], mstk_vel[ch][i] = mstk_vel[ch][i + 1u];
        mstk_n[ch]--;
    }
    mstk[ch][mstk_n[ch]] = (uint8_t)note;
    mstk_vel[ch][mstk_n[ch]++] = (uint8_t)vel;
}
static int32_t mstk_pick(uint32_t ch)    /* the held note PRIO wants sounding, -1 none: its place in the stack */
{
    int32_t i, b = (int32_t)mstk_n[ch] - 1;
    if (b < 0)
        return -1;
    for (i = 0; i < (int32_t)mstk_n[ch]; i++)
        if ((snd[ch].prio == 1u && mstk[ch][i] < mstk[ch][b]) || (snd[ch].prio == 2u && mstk[ch][i] > mstk[ch][b]))
            b = i;
    return b;
}
static int32_t mono_now(uint32_t ch)     /* the note MONO / LEG sounds, held (its key down), -1 none */
{
    const voice_t *v = &trk[ch].v[0];
    return v->active && v->gate ? (int32_t)v->note : -1;
}
static int note_sounds(uint32_t ch, uint32_t note)   /* a voice of the note's, its key down */
{
    uint32_t k;
    for (k = 0; k < NVOICE; k++)
        if (trk[ch].v[k].active && trk[ch].v[k].gate && trk[ch].v[k].note == note)
            return 1;
    return 0;
}
static void note_start(uint32_t ch, uint32_t note, uint32_t vel)   /* a voice, or UNI's three */
{
    uint32_t k;
    voice_start(ch, note, vel);
    if (snd[ch].mono == 3u && !ENGINES[run_eng[ch]]->oneshot) {   /* UNI: two more, detuned around it */
        uint32_t j, a0 = vage;
        /* DTUNE: up to +-50 cents at 127, finely at the low end (its square); in 1/4096ths of a cycle's
         * step (vmod_t's fine: 2.37 a cent). The three a third quieter each (the stack as loud as one),
         * panned centre, left, right by SPRD */
        int32_t hd = hr_of(ch, &snd[ch], SP_DTUNE), d = hd * hd * 5 / 16129 + 2;   /* (0.1 cents; DTUNE
                                  * with its tenths: 1270 x 1270 x 5 / 16129 = 500) */
        for (k = 0; k < NVOICE; k++)
            if (trk[ch].v[k].age == a0)
                trk[ch].v[k].side = 64, vuni[ch][k] = 1;
        for (j = 0; j < 2u; j++) {
            voice_start(ch, note, vel);
            for (k = 0; k < NVOICE; k++)
                if (trk[ch].v[k].age == vage) {
                    trk[ch].v[k].fine = j ? d : -d;
                    trk[ch].v[k].side = (uint8_t)(j ? 128 : 0);
                    vuni[ch][k] = 1;
                }
        }
    }
}
static void note_on_ch(uint32_t ch, uint32_t note, uint32_t vel)
{
    int32_t b;
    if (!mstk_on(ch)) {
        note_start(ch, note, vel);
        return;
    }
    mstk_push(ch, note, vel);
    b = mstk_pick(ch);                   /* (LAST: this one; LOW, HIGH: this one if it is the lowest, the highest) */
    if (snd[ch].mono == 3u || mstk[ch][b] != mono_now(ch))
        note_start(ch, snd[ch].mono == 3u ? note : mstk[ch][b], snd[ch].mono == 3u ? vel : mstk_vel[ch][b]);
}
static void note_off_ch(uint32_t ch, uint32_t note)
{
    int32_t b, i;
    if (!mstk_on(ch)) {
        voice_release(ch, note);
        return;
    }
    mstk_del(ch, note);
    if (snd[ch].mono == 3u) {            /* UNI: its voices let go; a held note a newer one took the voices of, back */
        voice_release(ch, note);
        for (i = (int32_t)mstk_n[ch] - 1; i >= 0; i--)
            if (!note_sounds(ch, mstk[ch][i])) {
                note_start(ch, mstk[ch][i], mstk_vel[ch][i]);
                break;
            }
        return;
    }
    if (mono_now(ch) != (int32_t)note)   /* (a held note that was not sounding: only forgotten) */
        return;
    b = mstk_pick(ch);
    if (b < 0)
        voice_release(ch, note);
    else                                 /* the held one back: MONO retriggers, LEG legato, GLIDE to it either way */
        note_start(ch, mstk[ch][b], mstk_vel[ch][b]);
}

static void events(void)
{
    uint32_t ch, k;
    if (silence) {
        silence = 0;
        q_r = q_w;
        for (ch = 0; ch < NCH; ch++)
            track_reset(ch);
        return;
    }
    if (all_off) {
        all_off = 0;
        for (ch = 0; ch < NCH; ch++) {
            mstk_n[ch] = 0;
            for (k = 0; k < NVOICE; k++)
                if (trk[ch].v[k].active) {
                    trk[ch].v[k].gate = 0;
                    trk[ch].v[k].stage = 3;
                }
        }
    }
    while (q_r != q_w) {
        uint32_t r = q_r % QN;
        ch = q[r].ch;
        if (run_eng[ch] != snd[ch].engine)   /* another engine: its track from silence */
            track_reset(ch);
        if (q[r].on == 3u) {
            mstk_n[ch] = 0;
            for (k = 0; k < NVOICE; k++)
                if (trk[ch].v[k].active && !ENGINES[run_eng[ch]]->oneshot) {
                    trk[ch].v[k].gate = 0;
                    trk[ch].v[k].stage = 3;
                }
        } else if (q[r].on == 2u)
            voice_pressure(ch, q[r].note, q[r].vel);
        else if (q[r].on)
            note_on_ch(ch, q[r].note, q[r].vel);
        else
            note_off_ch(ch, q[r].note);
        q_r = q_r + 1u;
    }
}

/* the channel's filter: the trapezoidal SVF (dsp.c's), low-pass, high-pass or band-pass */
static int32_t flt_ic[NCH][2], flt_ic2[NCH][2];
static int32_t chside_c[2][CTL];         /* the channel's voices' side (L - R)/2 this block, SPRD's (channel_block),
                                          * each core's own */
static uint8_t chside_on_c[2];
static int32_t flt_is[NCH][2];           /* the channel filter's state for the side */
static int32_t flt_reso;                 /* the one-knob filters' resonance, 0..10 (MENU AUDIO FILTER RESO) */
/* the glides that keep a value's moves from being heard as steps (a knob's detent, a CC, a motion lane, a lock): the
 * channel filter's cutoff and resonance, the engine's cutoff and the pan follow their value at a quarter of the way a
 * block (~3 ms), in Q8 */
#define SM_NONE (-0x7FFFFFFF)
static int32_t sm_cut[NCH] = {SM_NONE, SM_NONE, SM_NONE, SM_NONE, SM_NONE, SM_NONE};
static int32_t sm_res[NCH], sm_ecut[NCH] = {SM_NONE, SM_NONE, SM_NONE, SM_NONE, SM_NONE, SM_NONE},
               sm_pan[NCH] = {SM_NONE, SM_NONE, SM_NONE, SM_NONE, SM_NONE, SM_NONE};
#ifdef PLAT_HOST
int synth_host_nosmooth;                 /* (tests/zipper_test.py: the steps as they were, to hear them against) */
#define NOSMOOTH synth_host_nosmooth
#else
#define NOSMOOTH 0
#endif
#ifdef PLAT_HOST
int32_t synth_host_dmax[NCH][3];         /* (tests/zipper_test.py: the largest move a block of the glided cutoff, the
                                          * engine's cutoff and the pan, Q8, since it was last read) */
#define DMAX(ch, k, d) (synth_host_dmax[ch][k] = (d) > synth_host_dmax[ch][k] ? (d) : synth_host_dmax[ch][k])
#else
#define DMAX(ch, k, d)
#endif
static int32_t glide_to(int32_t *sm, int32_t t)
{
    int32_t d = t - *sm;
    if (*sm == SM_NONE || NOSMOOTH)
        *sm = t;
    else
        *sm += d >= 4 || d <= -4 ? d / 4 : d;
    return *sm;
}
static int32_t glide_ch(uint32_t ch, uint32_t k, int32_t *sm, int32_t t)   /* glide_to, its move watched (host) */
{
    int32_t was = *sm, now = glide_to(sm, t);
    if (was != SM_NONE)
        DMAX(ch, k, now > was ? now - was : was - now);
    return now;
}
static void channel_filter(uint32_t ch, const sound_t *s, int32_t *buf, int32_t *st)   /* st: its state (2) */
{
    tsvf_t c;
    uint32_t i, mode = s->flt;
    int32_t k = 8192 - (sm_res[ch] * 7600 / 127 >> 8);
    int32_t r8 = sm_res[ch] >> 8, mk = (int32_t)(4096 * 16129 / (16129 + r8 * r8));   /* (RES's make-up: its peak
                                          * kept near the level it had, 1 / (1 + (RES / 127)^2): -6 dB at the top) */
    if (!mode)
        return;
    tsvf_coef_k(&c, sm_cut[ch], k);
    for (i = 0; i < CTL; i++) {
        int32_t in = buf[i] >> 1, *ic1 = &st[0], *ic2 = &st[1];
        int32_t v3 = in - *ic2;
        int32_t v1 = (c.a1 * *ic1 + c.a2 * v3) >> 13;
        int32_t v2 = *ic2 + ((c.a2 * *ic1 + c.a3 * v3) >> 13);
        *ic1 = clamp(2 * v1 - *ic1, -150000, 150000);
        *ic2 = clamp(2 * v2 - *ic2, -150000, 150000);
        buf[i] = mul_sh12((mode == 1u ? v2 : mode == 3u ? v1 : in - ((k * v1) >> 12) - v2) * 2, mk);   /* (out of
                                          * line: the CPU's 64-bit multiply beside loads) */
    }
}

/* ------------------------------------------------------------------ FM6 --- */
_Static_assert(sizeof(fm6_patch_t) == SYN_FM6_BYTES, "synth.h SYN_FM6_BYTES");
void *synth_fm6_own(uint32_t ch) { return &fm6_own[ch % NCH]; }
const void *synth_fm6_bank(uint32_t *n) { *n = fm6_bank_n; return fm6_bank; }
void synth_fm6_bank_load(const void *p, uint32_t n)
{
    fm6_bank_n = (uint8_t)(n > 32u ? 32u : n);
    memcpy(fm6_bank, p, fm6_bank_n * sizeof(fm6_patch_t));
}
/* the channel's own patch, a copy of the one it plays when that is another (so its pages edit OWN) */
static fm6_patch_t *fm6_edit(uint32_t ch)
{
    ch %= NCH;
    if (snd[ch].engine != E_FM6)
        return 0;
    if (snd[ch].p[P_E7] != 8) {
        fm6_own[ch] = *fm6_patch(ch, snd[ch].p[P_E7]);
        snd[ch].p[P_E7] = 8;
    }
    return &fm6_own[ch];
}
/* an operator's value (OPERATOR, OP ENV, OPERATOR 2): f the field (FM6_*), stage for the envelope's */
int32_t synth_fm6_op(uint32_t ch, uint32_t op, uint32_t f, uint32_t stage)
{
    const fm6_patch_t *p = fm6_patch(ch % NCH, snd[ch % NCH].p[P_E7]);
    const fm6_op_t *o = &p->op[op % 6u];
    switch (f) {
    case FM6_RATIO: return o->coarse;
    case FM6_FINE: return o->fine;
    case FM6_LEVEL: return o->level;
    case FM6_RATE: return o->r[stage & 3u];
    case FM6_ELEVEL: return o->l[stage & 3u];
    case FM6_MODE: return o->mode;
    case FM6_DTUN: return (int32_t)o->detune - 7;
    case FM6_VEL: return o->vel;
    default: return 0;
    }
}
void synth_fm6_op_turn(uint32_t ch, uint32_t op, uint32_t f, uint32_t stage, int32_t d)
{
    fm6_patch_t *p = fm6_edit(ch);
    fm6_op_t *o;
    if (!p)
        return;
    o = &p->op[op % 6u];
    switch (f) {
    case FM6_RATIO: o->coarse = (uint8_t)clamp(o->coarse + d, 0, 31); break;
    case FM6_FINE: o->fine = (uint8_t)clamp(o->fine + d, 0, 99); break;
    case FM6_LEVEL: o->level = (uint8_t)clamp(o->level + d, 0, 99); break;
    case FM6_RATE: o->r[stage & 3u] = (uint8_t)clamp(o->r[stage & 3u] + d, 0, 99); break;
    case FM6_ELEVEL: o->l[stage & 3u] = (uint8_t)clamp(o->l[stage & 3u] + d, 0, 99); break;
    case FM6_MODE: o->mode = (uint8_t)clamp(o->mode + d, 0, 1); break;
    case FM6_DTUN: o->detune = (uint8_t)clamp(o->detune + d, 0, 14); break;
    case FM6_VEL: o->vel = (uint8_t)clamp(o->vel + d, 0, 7); break;
    default: break;
    }
}
const char *synth_fm6_slot_name(int32_t slot, char *out)
{
    static const char *const F[8] = {"F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8"};
    if (slot < 8)
        return F[slot < 0 ? 0 : slot];
    if (slot == 8)
        return "OWN";
    out[0] = 'B';
    out[1] = (char)('0' + (slot - 8) / 10);
    out[2] = (char)('0' + (slot - 8) % 10);
    out[3] = 0;
    if (out[1] == '0') {
        out[1] = out[2];
        out[2] = 0;
    }
    return out;
}
/* a DX7 SysEx (the bytes between F0 and F7): one voice into the channel's OWN, or a bank of 32 into B1..B32; the
 * voices taken, 0 not a DX7 voice or bank */
uint32_t synth_fm6_sysex(uint32_t ch, const uint8_t *d, uint32_t n)
{
    uint32_t i;
    if (n < 6u || d[0] != 0x43u || (d[1] & 0xF0u) != 0u)
        return 0;
    if (d[2] == 0u && n >= 5u + 155u) {      /* one voice (VCED) */
        ch %= NCH;
        fm6_from_vced(&fm6_own[ch], d + 5);
        if (snd[ch].engine == E_FM6)
            snd[ch].p[P_E7] = 8;
        return 1;
    }
    if (d[2] == 9u && n >= 5u + 4096u) {     /* 32 voices (VMEM) */
        for (i = 0; i < 32u; i++)
            fm6_from_vmem(&fm6_bank[i], d + 5 + i * 128u);
        fm6_bank_n = 32;
        return 32;
    }
    return 0;
}

#include "fx.c"

/* the pitch offsets: the tuning (cents) and each channel's bend, in 1/16 semitones */
static int32_t tune16, bend16[NCH];
void synth_tune(int32_t cents) { tune16 = clamp(cents, -50, 50) * 16 / 100; }
void synth_bend(uint32_t ch, int32_t v, uint32_t range) { bend16[ch % NCH] = v * (int32_t)range * 16 / 8192; }

/* ENV 2, a voice each (as the volume's ADSR, from ENV 2's own times), and what the slots put on each target */
static int32_t e2v[NCH][NVOICE];         /* Q24 */
static uint8_t e2s[NCH][NVOICE];         /* 0 off, 1 attack, 2 decay / sustain, 3 release */
/* the sound's own pitch (PITCH page OCT, SEMI, FINE): in its spare extras ext[13..15] (only DRUM's lanes use ext[0..7]),
 * zero in a sound from before them */
static int32_t uni_gain(const sound_t *s)   /* a UNI voice's level, Q15 (factory_keys.h UNI_TRIM: half dB) */
{
    int32_t g = 10923 + (18919 - 10923) * (s->dtune > 48u ? 48 : (int32_t)s->dtune) / 48;
    int32_t t = s->engine < 14u ? UNI_TRIM[s->engine] : 0;
    return t ? (int32_t)((float)g * fm_exp2f((float)t * 0.5f / 6.0206f)) : g;
}
static int pitch_free(const sound_t *s) { return s->engine == E_DRUM || s->engine == E_SLICE; }   /* (a kit's pads, a
                                          * sample's slices: the keys pick them, their pitch is their TUNE) */
static int32_t sound_semis(const sound_t *s)
{
    return pitch_free(s) ? 0 : (int8_t)s->ext[EXT_OCT] * 12 + (int8_t)s->ext[EXT_SEMI];
}
static int32_t sound_fine(const sound_t *s)   /* (0.1 cents: FINE with its tenths) */
{
    return pitch_free(s) ? 0 : (int8_t)s->ext[EXT_FINE] * 10 + (int32_t)fine_nib(s, &smod[0], 11u);
}
static uint32_t e2age[NCH][NVOICE];
static uint32_t kage[NCH][NVOICE];       /* the note each voice's keyboard level is for (its age) */
static int16_t kgain[NCH][NVOICE];       /* and the level, Q15 (factory_keys.h FACTORY_KEYCUT, by the note) */
static int32_t key_gain(const sound_t *s, uint32_t note)   /* a factory sound's cut at this note, Q15 */
{
    const int8_t *c;
    int32_t x, i, h;
    if (s->engine >= 14u || s->preset >= 16u || s->engine == E_DRUM)
        return 32767;
    c = FACTORY_KEYCUT[s->engine][s->preset];
    x = (int32_t)note - 24;              /* C1 .. C6: 12 semitones a point */
    if (x <= 0)
        h = c[0] * 12;
    else if (x >= 60)
        h = c[5] * 12;
    else {
        i = x / 12;
        h = c[i] * (12 - x % 12) + c[i + 1] * (x % 12);
    }
    return h ? (int32_t)(32767.0f * fm_exp2f((float)h / 12.0f * 0.5f / 6.0206f)) : 32767;
}
static int32_t modq[NCH][MT_N];          /* the newest voice's sums (the screen; PAN and LFO depth, a channel's) */
int32_t synth_mod_now(uint32_t ch, uint32_t dst) { return dst < MT_N ? modq[ch % NCH][dst] : 0; }
#ifdef PLAT_HOST
float synth_lfo_spread(uint32_t ch, uint32_t which)   /* the host's tests: POLY, how far apart the sounding notes' LFOs are */
{
    float lo = 2.0f, hi = -2.0f;
    uint32_t k;
    for (k = 0; k < NVOICE; k++)
        if (trk[ch % NCH].v[k].active && trk[ch % NCH].v[k].stage) {
            float x = lfov[ch % NCH][k][which & 1u].out;
            lo = x < lo ? x : lo;
            hi = x > hi ? x : hi;
        }
    return hi > lo ? hi - lo : 0.0f;
}
#endif
#ifdef PLAT_HOST                        /* the host: where the render's time goes (expect prof: printed, then cleared) */
#include <time.h>
#include <stdio.h>
static uint64_t prof_ns[8];
static uint64_t prof_now(void)           /* (ISO C's clock(): the render's own unit has no POSIX clocks on Linux) */
{
    return (uint64_t)clock() * (1000000000u / CLOCKS_PER_SEC);
}
#define PROF_T(v) uint64_t v = prof_now()
#define PROF_ADD(i, v) (prof_ns[i] += prof_now() - (v))
static const char *const PROF_NAME[8] = {"FM6 voices", "other voices", "voice control+mods", "channel filter",
                                         "channel post (dst/insert/slicer)", "mix", "buses+master", "-"};
void synth_prof_dump(uint32_t real_ms)
{
    uint32_t i;
    for (i = 0; i < 7u; i++)
        printf("  prof %-34s %5.2f %% of real time\n", PROF_NAME[i], (double)prof_ns[i] / 1e4 / (double)real_ms);
    memset(prof_ns, 0, sizeof prof_ns);
}
#else
#define PROF_T(v)
#define PROF_ADD(i, v)
#endif
/* the render's profile, on the FM-1 as on the host (plat_ticks24: 24 a microsecond): where its time goes, by part,
 * summed over a second and then published, per mille of the second's real time (the companion's diagnostics, 0xF03B..,
 * tools/profile_device.py; SETTINGS SYSTEM 5): each engine's voices, the channels' filters, their post (drive, insert,
 * slicer), the channels' control (envelopes, LFOs, mods), the master (the effects, the output stage), the whole
 * synth render; and its slowest block */
extern uint32_t plat_ticks24(void);
enum { PRF_FILT = 14, PRF_POST, PRF_CHAN, PRF_MASTER, PRF_SYNTH, PRF_N };
enum { PRM_EVENTS, PRM_CHAN, PRM_MASTER, PRM_GAP, PRM_N };   /* (the most a render took in each, per mille of its time) */
static uint32_t prf_acc_c[2][PRF_N], prf_pub[PRF_N + 1 + 1 + PRM_N], prf_t0, prf_peak, prf_frames, prf_ev;
static uint32_t prm_blk_c[2][PRM_N], prm_max[PRM_N];
static uint32_t prf_mst[4], prf_mst_pub[4];
static uint32_t prf_wait, prf_wait_blk, prf_wait_max, prf_wait_pub[2];
static uint32_t wb_prev[PRF_N], wb_cur[20], wb_pub[20], wb_pm;   /* (the second's slowest render: each part's time in
                                          * it (the engines', the filter's, the post's, the channels', the master's,
                                          * per mille of the render's own time, both cores), its voices sounding, those
                                          * fading out, the notes it started, the most one core spent on channels) */   /* (the first core waiting on the second:
                                          * over the second, and the most in a render) */
static uint32_t prf_cc_c[2][2], prf_cc_pub[2];   /* (the channels: their set-up, their voices' loop; each core's) */
static uint32_t prf_su_c[2][4], prf_su_pub[4], su_seen[2];   /* (the set-up's parts: the track and the engine's block,
                                          * the slots, the LFOs' parameters, the MONO LFOs and routes) */   /* (the master's stages: delay+reverb, chorus, punch-ins+DUST+DJ, output) */   /* (each core's: the second's added at the block's end) */
#define prf_acc (prf_acc_c[0])
#define prm_blk (prm_blk_c[0])
#define PRF_T(v) uint32_t v = plat_ticks24()
#define PRF_ADD(i, v) (prf_acc_c[cr][i] += (plat_ticks24() - (v)) & 0xFFFFFFu)   /* (cr: the core in scope) */
static void bench_block(uint32_t pm);
__attribute__((noinline)) static void prf_block(uint32_t dt, uint32_t frames)   /* (out of line: its 64-bit products,
                                          * docs/CPU.md) a render's end: its time, and once a second the publish */
{
    uint32_t i, span, bt = frames * 24u * 10000u / 441u, parts = 0;   /* (bt: the render's own time, its frames') */
    for (i = 0; i < PRF_N; i++) {        /* (the second core's parts, in with the first's; its channels counted
                                          * as the slower of the two, as they ran side by side) */
        prf_acc_c[0][i] += prf_acc_c[1][i];
        prf_acc_c[1][i] = 0;
    }
    prm_blk_c[0][PRM_CHAN] = prm_blk_c[0][PRM_CHAN] > prm_blk_c[1][PRM_CHAN] ? prm_blk_c[0][PRM_CHAN] : prm_blk_c[1][PRM_CHAN];
    {
        uint32_t w = bt ? prf_wait_blk * 1000u / bt : 0u;
        prf_wait_max = w > prf_wait_max ? w : prf_wait_max;
        prf_wait += prf_wait_blk;
        prf_wait_blk = 0;
    }
    for (i = 0; i < PRM_N; i++)
        prm_blk_c[1][i] = 0;
    prf_acc[PRF_SYNTH] += dt;
    {                                    /* (this render's parts; kept if it is the second's slowest so far) */
        uint32_t pm = bt ? dt * 1000u / bt : 0u, k, ch, nv = 0, nf = 0;
        if (pm >= wb_pm) {
            wb_pm = pm;
            for (k = 0; k < 18u; k++)
                wb_cur[k] = bt ? (prf_acc[k] - wb_prev[k]) * 1000u / bt : 0u;
            for (ch = 0; ch < NCH; ch++)
                for (k = 0; k < NVOICE; k++)
                    if (trk[ch].v[k].active) {
                        nv += shed_q[ch][k] == 32767;
                        nf += shed_q[ch][k] != 32767;
                    }
            wb_cur[14] = nv;             /* (in place of FILTER, POST, which the channels' share holds: slots 14..15
                                          * are the voices; 16 CHANNELS, 17 MASTER; 18 the notes, 19 the most a core
                                          * spent on channels) */
            wb_cur[15] = nf;
            wb_cur[18] = wb_ons;
            wb_cur[19] = bt ? prm_blk_c[0][PRM_CHAN] * 1000u / bt : 0u;
        }
        wb_ons = 0;
        for (k = 0; k < PRF_N; k++)
            wb_prev[k] = prf_acc[k];
    }
    if (bt && dt * 1000u / bt > prf_peak)
        prf_peak = dt * 1000u / bt;
    bench_block(bt ? dt * 1000u / bt : 0u);
    for (i = 0; i < 14u; i++)            /* (the render less its measured parts: what preempted it, the rest) */
        parts += 0;
    prm_blk[PRM_GAP] = dt > prm_blk[PRM_EVENTS] + prm_blk[PRM_CHAN] + prm_blk[PRM_MASTER]
                     ? dt - prm_blk[PRM_EVENTS] - prm_blk[PRM_CHAN] - prm_blk[PRM_MASTER] : 0u;
    for (i = 0; i < PRM_N; i++) {
        uint32_t pm = bt ? prm_blk[i] * 1000u / bt : 0u;
        if (pm > prm_max[i])
            prm_max[i] = pm;
        prm_blk[i] = 0;
    }
    prf_frames += frames;
    (void)parts;
    if (prf_frames < 44100u)
        return;
    span = prf_frames * 80000u / 147u / 1000u;   /* (the second's real time in thousands of ticks: frames x 24e6 /
                                          * 44100, in 32 bits: no 64-bit multiply, docs/CPU.md) */
    for (i = 0; i < PRF_N; i++) {
        prf_pub[i] = span ? prf_acc[i] / span : 0u;
        prf_acc[i] = 0;
        wb_prev[i] = 0;
    }
    for (i = 0; i < 20u; i++)
        wb_pub[i] = wb_cur[i];
    wb_pm = 0;
    prf_pub[PRF_N] = prf_peak;
    prf_pub[PRF_N + 1] = span ? prf_ev / span : 0u;
    for (i = 0; i < 4u; i++) {
        prf_mst_pub[i] = span ? prf_mst[i] / span : 0u;
        prf_mst[i] = 0;
    }
    for (i = 0; i < 2u; i++) {
        prf_cc_pub[i] = span ? (prf_cc_c[0][i] + prf_cc_c[1][i]) / span : 0u;
        prf_cc_c[0][i] = prf_cc_c[1][i] = 0;
    }
    for (i = 0; i < 4u; i++) {
        prf_su_pub[i] = span ? (prf_su_c[0][i] + prf_su_c[1][i]) / span : 0u;
        prf_su_c[0][i] = prf_su_c[1][i] = 0;
    }
    su_seen[0] = su_seen[1] = 0;
    prf_wait_pub[0] = span ? prf_wait / span : 0u;
    prf_wait_pub[1] = prf_wait_max;
    prf_wait = prf_wait_max = 0;
    prf_ev = 0;
    for (i = 0; i < PRM_N; i++) {
        prf_pub[PRF_N + 2 + i] = prm_max[i];
        prm_max[i] = 0;
    }
    prf_peak = 0;
    prf_frames = 0;
    (void)prf_t0;
}
/* 0..13 engines, 14 filter, 15 post, 16 channels, 17 master, 18 synth, 19 its slowest render, 20 events (the notes,
 * the sequencer's), 21..24 the most a render spent in the events, the channels, the master, and outside them all */
/* the benchmark (SETTINGS SYSTEM 3, BENCH): 60 s of a loop's worth on every channel, heavy sounds, notes on top, the
 * output silent; the render's slowest block and the late ones counted (here), the notes and the sounds played from
 * the main loop (synth_bench_tick); the channels' own sounds back after */
static struct { uint8_t on, state; uint32_t t0, step, late, peak; } bn;
static sound_t bn_snd[NCH];             /* (the channels' own, while the benchmark runs) */
static synth_mod_t bn_m[NCH] PLAT_POOL;   /* (the pool: the RAM is full) */
static synth_mod2_t bn_m2[NCH] PLAT_POOL;
static void bench_block(uint32_t pm)     /* a render's time, per mille of its block (prf_block) */
{
    if (!bn.on)
        return;
    if (pm > bn.peak)
        bn.peak = pm;
    bn.late += pm > 900u;
}
uint32_t synth_prf(uint32_t i)
{
    return i < PRF_N + 2 + PRM_N ? prf_pub[i] : i >= 30u && i < 34u ? prf_mst_pub[i - 30u]
         : i >= 34u && i < 36u ? prf_cc_pub[i - 34u] : i >= 36u && i < 40u ? prf_su_pub[i - 36u]
         : i >= 40u && i < 42u ? prf_wait_pub[i - 40u] : i >= 42u && i < 62u ? wb_pub[i - 42u] : 0u;
}
static int32_t cutq[NCH];                /* the newest voice's cutoff modulation, << 8 (the graph view) */
int32_t synth_cut_mod(uint32_t ch) { return cutq[ch % NCH]; }

static int32_t env2_tick(uint32_t ch, uint32_t k, const voice_t *v, const synth_mod_t *mo, float cx)
/* (cx: 2^(CURVE / 32), the channel's, worked out once a block) */
{
    int32_t *e = &e2v[ch][k], sus = (int32_t)mo->e2[2] << 17;
    int32_t ha = hr_of(ch, &snd[ch], SP_E2_ATK), hd = hr_of(ch, &snd[ch], SP_E2_DEC), hr = hr_of(ch, &snd[ch], SP_E2_REL);
    if (v->age != e2age[ch][k]) {        /* a new note in this voice: from the start */
        e2age[ch][k] = v->age;
        e2s[ch][k] = 1;
        *e = 0;
    }
    int loop = smod2[ch].l1_mode >> 2 & 1u;   /* LOOP: attack, decay to nothing, again, while the key is held */
    if (loop)
        sus = 0;
    if (!v->gate && e2s[ch][k] && e2s[ch][k] < 3u)
        e2s[ch][k] = 3;
    switch (e2s[ch][k]) {
    case 1:
        *e += tab10(atk_step, ha);
        if (*e >= 1 << 24) {
            *e = 1 << 24;
            e2s[ch][k] = 2;
        }
        break;
    case 2:
        *e -= ((*e - sus) >> 9) * tab10(fall_k, hd) >> 6;
        if (loop && *e < (1 << 24) / 64)
            e2s[ch][k] = 1;
        break;
    case 3:
        *e -= (*e >> 9) * tab10(fall_k, hr) >> 6;
        if (*e < 0)
            *e = 0;
        break;
    default:
        break;
    }
    if (smod2[ch].e2_curve && *e > 0)    /* CURVE: + slower to rise, faster to fall; - the other way */
        return (int32_t)(32767.0f * fm_powf((float)(*e >> 9) / 32767.0f, cx));
    return *e >> 9;                      /* Q15 */
}

static void channel_block(uint32_t ch, int32_t *out, sound_t *s, uint32_t cr)   /* cr: the core that runs it */
{
    uint32_t tcb0 = plat_ticks24(), tcb1;   /* (the profile: the channel's set-up, then its voices' loop) */
    int32_t *chside = chside_c[cr];
    track_t *t = &trk[ch];
    const engine_t *e;
    uint32_t k;
    chmod_t cm;
    uint32_t newest_age = 0;
    int32_t fres = 0;
    int32_t sp_w = (int32_t)s->spread * 43 / 127;   /* SPRD: a voice's side share, a step of its place (64: 0.67) */
    int32_t eh[3] = {hr_of(ch, s, SP_ATK), hr_of(ch, s, SP_DEC), hr_of(ch, s, SP_REL)};   /* (with their tenths) */
    int32_t eoff = 0;                    /* the engine's cutoff's tenths and glide, on the voices' cutoff (Q8) */
    memset(chside, 0, sizeof chside_c[0]);
    chside_on_c[cr] = 0;
    if (run_eng[ch] != s->engine)        /* another engine: its track from silence */
        track_reset(ch);
    e = ENGINES[run_eng[ch]];
    memcpy(t->p, s->p, sizeof t->p);
    memcpy(t->ext, s->ext, sizeof t->ext);
    if (e->block)
        e->block(t);
    if (ecut_eng(run_eng[ch]) < SP_N) {
        uint32_t ei = ecut_eng(run_eng[ch]);
        eoff = glide_ch(ch, 1, &sm_ecut[ch], hr_of(ch, s, ei) * 256 / 10) - ((int32_t)s->p[ei] << 8);
    } else
        sm_ecut[ch] = SM_NONE;
    /* the LFOs: which are needed (LFO 1's routes, a slot on either, the wheel's vibrato), MONO ones once here, POLY
     * ones a voice each below; the slots' sums of the last block move their rates and depths */
    uint32_t nslots = 0, mw_slot = 0, need1, need2 = 0, wheel = mw[ch];
    uint8_t sl_src[SYN_SLOTS], sl_via[SYN_SLOTS], sl_dst[SYN_SLOTS];   /* (bytes: the render's stack) */
    int32_t sl_amt[SYN_SLOTS], g1, g2;
    lfopar_t p1, p2;
    float x1 = 0.0f, x2 = 0.0f, e1x, e2x;   /* e1x, e2x: the curves' exponents (once a block) */
    { uint32_t tq = plat_ticks24(); prf_su_c[cr][0] += (tq - tcb0) & 0xFFFFFFu; tcb0 = tq; }   /* (the set-up's parts) */
    for (k = 0; k < SYN_SLOTS; k++) {
        uint32_t sr, vi, ds;
        int32_t am;
        slot_of(ch, k, &sr, &vi, &ds, &am);
        if (!sr || !ds || !am)
            continue;
        sl_src[nslots] = (uint8_t)sr, sl_via[nslots] = (uint8_t)vi, sl_dst[nslots] = (uint8_t)ds;
        sl_amt[nslots] = (k >= 6u ? hr_of(ch, s, k == 6u ? SP_M7_AMT : SP_M8_AMT) : am * 10) * 258 / 10;   /* (amt / 127 as
                                          * Q15; MOD 7, 8 with their tenths) */
        nslots++;
        need2 |= sr == MS_LFO2;
        mw_slot |= sr == MS_MW || vi == MV_MW;
    }
    if (mw_slot)
        wheel = 0;                       /* (the wheel on a slot: no vibrato of its own) */
    need1 = hr_of(ch, s, SP_LFO_PIT) || hr_of(ch, s, SP_LFO_FLT) || hr_of(ch, s, SP_LFO_SHP) || s->lfo_amp || wheel;
    for (k = 0; k < nslots; k++)
        need1 |= sl_src[k] == MS_LFO;
    if (!nslots)
        memset(modq[ch], 0, sizeof modq[ch]);
    e1x = smod2[ch].env_curve ? fm_exp2f((float)smod2[ch].env_curve / 32.0f) : 1.0f;
    e2x = smod2[ch].e2_curve ? fm_exp2f((float)smod2[ch].e2_curve / 32.0f) : 1.0f;
    g1 = clamp(32768 + modq[ch][MT_LFO], 0, 65536);
    g2 = clamp(32768 + modq[ch][MT_LFO2], 0, 65536);
    { uint32_t tq = plat_ticks24(); prf_su_c[cr][1] += (tq - tcb0) & 0xFFFFFFu; tcb0 = tq; }
    lfo_params(ch, 0, s, modq[ch][MT_L1RATE], &p1);
    lfo_params(ch, 1, s, modq[ch][MT_L2RATE], &p2);
    { uint32_t tq = plat_ticks24(); prf_su_c[cr][2] += (tq - tcb0) & 0xFFFFFFu; tcb0 = tq; }
    {
        uint32_t nv = 0;
        for (k = 0; k < NVOICE; k++)
            nv += t->v[k].active;
        if (need1 && !p1.poly)           /* MONO: from the first note of a phrase */
            x1 = lfo_step(&lfo[ch][0], &p1, nv && !lfo[ch][0].had, ch);
        if (need2 && !p2.poly)
            x2 = lfo_step(&lfo[ch][1], &p2, nv && !lfo[ch][1].had, ch + 7u);
        lfo[ch][0].had = lfo[ch][1].had = (uint8_t)(nv != 0);
        lfo_routes(ch, s, need1 && !p1.poly ? x1 : 0.0f, g1, wheel, &cm);
        if (!p1.poly)
            lfo_show[ch][0] = x1, lfo_show_ph[ch][0] = lfo[ch][0].ph, lfo_show_run[ch][0] = lfo[ch][0].run,
            lfo_show_hz[ch][0] = lfo[ch][0].done ? 0.0f : p1.hz;
#ifdef PLAT_HOST
        if (!p1.poly) {
            float dd = x1 - host_lfo_last[ch];
            dd = dd < 0.0f ? -dd : dd;
            synth_host_lfo_dmax[ch] = dd > synth_host_lfo_dmax[ch] ? dd : synth_host_lfo_dmax[ch];
            host_lfo_last[ch] = x1;
        }
#endif
        if (!p2.poly)
            lfo_show[ch][1] = x2, lfo_show_ph[ch][1] = lfo[ch][1].ph, lfo_show_run[ch][1] = lfo[ch][1].run,
            lfo_show_hz[ch][1] = lfo[ch][1].done ? 0.0f : p2.hz;
        cm.lfo2_q15 = (int32_t)(x2 * (float)g2 / 32768.0f * 32767.0f);
    }
    tcb1 = plat_ticks24();
    prf_su_c[cr][3] += (tcb1 - tcb0) & 0xFFFFFFu;   /* (the MONO LFOs, their routes) */
    vmod_t mv[NVOICE];                   /* (each voice's, worked out before any renders) */
    uint32_t go = 0;
    prf_cc_c[cr][0] += prf_su_c[cr][0] + prf_su_c[cr][1] + prf_su_c[cr][2] + prf_su_c[cr][3] - su_seen[cr];
    su_seen[cr] = prf_su_c[cr][0] + prf_su_c[cr][1] + prf_su_c[cr][2] + prf_su_c[cr][3];
    for (k = 0; k < NVOICE; k++) {
        voice_t *v = &t->v[k];
        vmod_t m;
        int32_t a, pr, md[MT_N];
        uint32_t base;
        if (!v->active)
            continue;
        a = env_tick(v, t->p, eh);
        if (smod2[ch].env_curve && v->stage == 1u && a > 0)   /* the attack's CURVE: + slow then fast, - fast first */
            a = (int32_t)(32767.0f * fm_powf((float)a / 32767.0f, e1x));
        if (e->amp)
            a = e->amp(t, v, a);
        if (!v->active)
            continue;
        a = (a * vel_gain[v->vel & 127u]) >> 15;
        if (vuni[ch][k])                 /* (three as loud as one: close in pitch they add in step, a third each;
                                          * apart, 1/sqrt 3; between, by DTUNE; and each engine's own say,
                                          * UNI_TRIM: how its voices add, measured) */
            a = (a * uni_gain(s)) >> 15;
        if (v->age + 1u != kage[ch][k]) {   /* (a new note: its keyboard level, once; kage: its age + 1, 0 none) */
            kage[ch][k] = v->age + 1u;
            kgain[ch][k] = (int16_t)key_gain(s, v->note);
        }
        a = (a * kgain[ch][k]) >> 15;
        if (shed_q[ch][k] < 32767) {     /* shed (the pool, the budget): faded out over 16 blocks (~12 ms; over four it
                                          * was a click on a ringing tail) */
            a = (a * shed_q[ch][k]) >> 15;
            shed_q[ch][k] = shed_q[ch][k] > 5462 ? (int16_t)(shed_q[ch][k] - 5462) : 0;   /* (~4.4 ms: long enough
                                          * not to click, short enough that the old voice and the new one it makes room for
                                          * do not both run for long: measured, that overlap was the note steps' peaks) */
            if (!shed_q[ch][k]) {
                v->active = 0;
                v->stage = 0;
                shed_q[ch][k] = 32767;
                continue;
            }
        }
        /* pressure: glided (~20 ms), then louder (up to +50 %, +25 % with BOTH) and / or brighter */
        prs_now[ch][k] += (((int32_t)prs_to[ch][k] << 8) - prs_now[ch][k]) >> 3;
        pr = prs_now[ch][k] >> 8;        /* 0..127 */
        if (prs_mode == PRS_VOLUME || prs_mode == PRS_BOTH)
            a += (a * pr * (prs_mode == PRS_BOTH ? 1 : 2)) >> 9;
        a = a > 32767 ? 32767 : a;
        if (p1.poly || p2.poly) {        /* POLY LFOs: this voice's own, from its note */
            lfost_t *l = lfov[ch][k];
            int fresh = (uint16_t)v->age != l[0].age;
            l[0].age = l[1].age = (uint16_t)v->age;
            if (need1 && p1.poly) {
                chmod_t vc;
                float xv = lfo_step(&l[0], &p1, fresh, ch * 8u + k);
                if (v->age >= newest_age)
                    lfo_show[ch][0] = xv, lfo_show_ph[ch][0] = l[0].ph, lfo_show_run[ch][0] = l[0].run,
                    lfo_show_hz[ch][0] = l[0].done ? 0.0f : p1.hz;
                lfo_routes(ch, s, xv, g1, wheel, &vc);
                cm.pit16 = vc.pit16, cm.cut = vc.cut, cm.shp = vc.shp, cm.amp_q15 = vc.amp_q15, cm.lfo_q15 = vc.lfo_q15;
            }
            if (need2 && p2.poly) {
                float xv = lfo_step(&l[1], &p2, fresh, ch * 8u + k + 5u);
                if (v->age >= newest_age)
                    lfo_show[ch][1] = xv, lfo_show_ph[ch][1] = l[1].ph, lfo_show_run[ch][1] = l[1].run,
                    lfo_show_hz[ch][1] = l[1].done ? 0.0f : p2.hz;
                cm.lfo2_q15 = (int32_t)(xv * (float)g2 / 32768.0f * 32767.0f);
            }
        }
        a = (a * cm.amp_q15) >> 15;      /* LFO -> AMP */
        {                                /* the slots: each source times its amount (times its VIA), summed on its target */
            const synth_mod_t *mo = &smod[ch];
            int32_t src[MS_N], via[MV_N], j;
            src[MS_OFF] = 0;
            src[MS_ENV] = v->env >> 9;
            src[MS_ENV2] = env2_tick(ch, k, v, mo, e2x);
            src[MS_LFO] = cm.lfo_q15;
            src[MS_VEL] = (int32_t)(v->vel & 127u) * 258;
            src[MS_PRS] = pr * 258;
            src[MS_RND] = v->mrnd;
            src[MS_LFO2] = cm.lfo2_q15;
            src[MS_MW] = (int32_t)mw[ch] * 258;
            src[MS_KEY] = clamp(((int32_t)v->note - 60) * 512, -32768, 32767);
            via[MV_OFF] = 127;
            via[MV_VEL] = v->vel & 127u;
            via[MV_PRS] = pr;
            via[MV_MW] = mw[ch];
            memset(md, 0, sizeof md);
            for (j = 0; j < (int32_t)nslots; j++)
                md[sl_dst[j]] += (src[sl_src[j]] * sl_amt[j] >> 15) * via[sl_via[j]];
            if (md[MT_AMP]) {
                int32_t g = 32768 + (md[MT_AMP] >> 6);
                a = (a * (g < 0 ? 0 : g > 65536 ? 65536 : g)) >> 15;
                a = a > 32767 ? 32767 : a;
            }
            if (v->age >= newest_age) {  /* (the newest voice's, for the channel and the screen) */
                newest_age = v->age;
                for (j = 0; j < MT_N; j++)
                    modq[ch][j] = clamp(md[j] >> 6, -32768, 32767);
            }
        }
        v->env_out = a;
        if (v->pitch_cur != v->pitch16) {   /* GLD: towards the note, a share a block */
            int32_t k16 = 32768 / (1 + s->glide * s->glide / 24);
            int32_t d = ((v->pitch16 - v->pitch_cur) * k16) >> 15;
            v->pitch_cur += d ? d : (v->pitch16 > v->pitch_cur ? 1 : -1);
        }
        {
            int32_t fdc = v->fine + sound_fine(s);   /* (FINE and UNI's detune, 0.1 cents: the sixteenths of a semitone
                                          * in the pitch, for every engine; what is left below, in the step) */
            int32_t f16 = fdc * 16 / 1000;
            fres = (fdc - f16 * 1000 / 16) * 237 / 1000;
            int32_t p16 = v->pitch_cur + tune16 + bend16[ch] + cm.pit16 + sound_semis(s) * 16 + f16 + ((s->penv * (v->env >> 9)) >> 15) * 384 / 63
                          + (((md[MT_PIT] >> 6) * 384 / 63) >> 9) + (((md[MT_FINE] >> 6) * 16 / 63) >> 9);
            base = pitch_inc((uint32_t)clamp(p16, 0, 2047));
            memset(&m, 0, sizeof m);
            m.pitch16 = p16;
        }
        m.inc = base;
        if (fres)                        /* (FINE's and UNI's part below a sixteenth: the step a hair up or down,
                                          * 1/4096ths; vmod_t's own fine left 0, so no engine adds it twice) */
            m.inc = (uint32_t)((int32_t)base + (int32_t)(base >> 12) * fres);
        m.amp0 = last_amp[ch][k];
        m.amp1 = a;
        m.envq15 = v->env >> 9;
        m.cutoff = (s->fenv * (v->env >> 9)) >> 7;   /* ENV -> FILTER: 63 opens it ~63 << 8 at the envelope's top */
        if (prs_mode == PRS_FILTER || prs_mode == PRS_BOTH)
            m.cutoff += pr * 97;         /* full pressure: the cutoff ~48 steps up */
        m.cutoff += cm.cut + (md[MT_CUT] >> 7) + eoff;
        m.shape = (64 << 8) + cm.shp + ((s->senv * (v->env >> 9)) >> 7) + (md[MT_SHP] >> 7);
        if (v->age >= newest_age)
            cutq[ch] = m.cutoff;
        last_amp[ch][k] = a;
        mv[k] = m;                       /* (rendered below, after every voice's control: the control code once, then
                                          * the engine's, each kept in the cache) */
        go |= 1u << k;
    }
    for (k = 0; k < NVOICE; k++) {
        voice_t *v = &t->v[k];
        if (!(go >> k & 1u))
            continue;
        {
            PROF_T(pr0);
            PRF_T(rr0);
            if (sp_w && v->side != 64u) {   /* SPRD: the voice on its own, then into the middle and the side */
                int32_t vb[CTL];         /* (on the stack: each core its own) */
                int32_t pq = ((int32_t)v->side - 64) * sp_w;   /* (Q13: +-0.67 at full width) */
                uint32_t i;
                memset(vb, 0, sizeof vb);
                e->render(t, v, vb, CTL, &mv[k]);
                for (i = 0; i < CTL; i++) {
                    out[i] += vb[i];
                    chside[i] += (vb[i] >> 4) * pq >> 9;
                }
                chside_on_c[cr] = 1;
            } else
                e->render(t, v, out, CTL, &mv[k]);
            PROF_ADD(run_eng[ch] == 1u ? 0 : 1, pr0);
            PRF_ADD(run_eng[ch] % 14u, rr0);
            (void)0;
        }
    }
    prf_cc_c[cr][1] += (plat_ticks24() - tcb1) & 0xFFFFFFu;   /* (the voices' loop: their control and their engines) */
    {
        PROF_T(pf0);
        PRF_T(rf0);
        if (sm_cut[ch] == SM_NONE)
            sm_res[ch] = hr_of(ch, s, SP_RES) * 256 / 10;
        glide_ch(ch, 0, &sm_cut[ch], hr_of(ch, s, SP_CUT) * 256 / 10);
        sm_res[ch] += (hr_of(ch, s, SP_RES) * 256 / 10 - sm_res[ch]) / (NOSMOOTH ? 1 : 4);
        channel_filter(ch, s, out, flt_ic[ch]);
        if (chside_on_c[cr])
            channel_filter(ch, s, chside, flt_is[ch]);   /* (the side through the same filter: its own state) */
        PROF_ADD(3, pf0);
        PRF_ADD(PRF_FILT, rf0);
    }
    {
        PROF_T(pp0);
        PRF_T(rp0);
        if (chside_on_c[cr] && (s->dst || (s->ins && s->ins_mix) || s->slc)) {   /* (the drive, the insert, the slicer act
                                          * on the middle: the side follows its level through them) */
            uint32_t i;
            float e0 = 1.0f, e1 = 1.0f, g;
            for (i = 0; i < CTL; i++)
                e0 += (float)out[i] * (float)out[i];
            channel_post(ch, s, out, cr);
            for (i = 0; i < CTL; i++)
                e1 += (float)out[i] * (float)out[i];
            g = fm_minf(4.0f, fm_sqrtf(e1 / e0));
            for (i = 0; i < CTL; i++)
                chside[i] = (int32_t)((float)chside[i] * g);
        } else
            channel_post(ch, s, out, cr);
        PROF_ADD(4, pp0);
        PRF_ADD(PRF_POST, rp0);
    }
}

static int32_t level_q8(uint32_t l) { return (int32_t)(l * l * 256u / 10000u); }   /* 100: 1.0, 127: ~1.6 */

static volatile uint32_t quiet_blocks, all_blocks;   /* the render's blocks, and those it found silent (the tests) */
static volatile uint32_t silent_run;     /* the whole renders in a row found silent: no voice, the effects' tails gone */
uint32_t synth_silent_blocks(void) { return silent_run; }
uint32_t synth_quiet_pct(void)           /* of the blocks since the last call, the silent ones, % */
{
    uint32_t a = all_blocks, q = quiet_blocks;
    all_blocks = quiet_blocks = 0;
    return a ? q * 100u / a : 0u;
}
/* sw_gain's state: each channel's fade in (0..1) after a sound change; the level guard is the output's (fx.c
 * out_switched: one measure of the whole mix, not one a channel, sample by sample) */
static float sw_fade[NCH] = {1, 1, 1, 1, 1, 1};
#ifdef PLAT_HOST
float synth_host_sw(uint32_t ch, int k) { return k == 0 ? 1.0f : k == 4 ? 0.0f : 0.0f * (float)ch; }
#endif
#define SW_FADE_STEP (1.0f / 55.0f)      /* (a block 0.73 ms: ~40 ms) */
#ifdef PLAT_HOST
int synth_host_swguard_off;              /* (the level tests: each sound measured as it is, not against the one before) */
#define SW_OFF synth_host_swguard_off
#else
#define SW_OFF 0
#endif
/* a chord's level: the notes held at once (UNI's three voices a note counted as one) take the channel down a little,
 * n^-0.3 (three notes -2.9 dB, six -4.7 dB), glided over ~20 ms, so a chord is not much louder than the notes it is
 * made of (heard: a held chord stacks up to 9 LU over its notes) */
static float poly_g[NCH] = {1, 1, 1, 1, 1, 1};
static float poly_gain(uint32_t ch)
{
    static const float G[7] = {1.0f, 1.0f, 0.812f, 0.719f, 0.660f, 0.617f, 0.584f};
    uint32_t k, j, n = 0;
    for (k = 0; k < NVOICE; k++) {
        const voice_t *v = &trk[ch].v[k];
        int dup = 0;
        if (!v->active || !v->gate)
            continue;
        for (j = 0; j < k; j++)
            dup |= trk[ch].v[j].active && trk[ch].v[j].gate && trk[ch].v[j].note == v->note;
        n += !dup;
    }
    poly_g[ch] += (G[n < 7u ? n : 6u] - poly_g[ch]) * 0.04f;
    return poly_g[ch];
}
static uint8_t sw_pend;                  /* (a sound changed: the output's guard told before the master's next pass) */
static void sw_switch(uint32_t ch)        /* a new sound on ch (before a pass's channels, the first core): its fade from
                                          * 0; the output's guard told once the master has finished the pass before
                                          * (sw_guard), so it guards the first audio of the new sound, as before */
{
    sw_new[ch] = 0;
    sw_fade[ch] = 0.0f;
    sw_pend = 1;
}
static void sw_guard(void)
{
    if (!sw_pend)
        return;
    sw_pend = 0;
    out_switched();                      /* (the output's guard: fx.c) */
    og_off = (uint8_t)SW_OFF;
}
static float sw_gain(uint32_t ch)        /* the block's: a new sound faded in */
{
    if (sw_fade[ch] < 1.0f)
        sw_fade[ch] = fm_minf(1.0f, sw_fade[ch] + SW_FADE_STEP);
    return sw_fade[ch];
}
uint32_t synth_ticks(void)               /* the clock the LFO picture's timing is on: 24 a microsecond (the host: its
                                          * simulated time, so a test's time is the render's) */
{
#ifdef PLAT_HOST
    extern uint32_t plat_ms(void);
    return plat_ms() * 24000u;
#else
    extern uint32_t plat_ticks24(void);
    return plat_ticks24();
#endif
}
static volatile uint32_t snap_tk, snap_t0, snap_render_tk, snap_n = 256;
uint32_t synth_audio_latency_us(void)    /* from the end of a render to when its last sample is heard: the I2S's other
                                          * half playing first (two halves of the render's block, its own time out of
                                          * it), the codec's half millisecond; the host: none (its render is its time) */
{
#ifdef PLAT_HOST
    return 0;
#else
    uint32_t two = 2000000u / FS * snap_n, r = snap_render_tk / 24u;
    return (two > r ? two - r : 0u) + 500u;
#endif
}
/* an LFO's phase and its time since its start as they will be heard ahead_us from now: its last values in the render,
 * moved on by its rate for the time since then, less the time its sound takes to be heard (the render takes them a
 * block at a time, 5.8 ms; the picture wants them for the moment its frame is seen) */
float synth_lfo_phase_at(uint32_t ch, uint32_t which, int32_t ahead_us, float *since)
{
    float dt, ph;
    ch %= NCH;
    which &= 1u;
    dt = ((float)(synth_ticks() - snap_tk) / 24.0f + (float)ahead_us - (float)synth_audio_latency_us()) * 1e-6f;
    if (since)
        *since = fm_maxf(0.0f, (float)lfo_show_run[ch][which] * ((float)CTL / (float)FS) + dt);
    ph = lfo_show_ph[ch][which] + lfo_show_hz[ch][which] * dt;
    ph -= (float)(int32_t)ph;
    return ph < 0.0f ? ph + 1.0f : ph;
}
/* the channels of a render, one core's share (mask: the channels, cr: the core): each through the render's control
 * blocks in a row (its code kept in the cache), into that core's own mix and sends; the first core adds the second's
 * after (the same integer sums, so the same sound whichever core rendered a channel) */
#define SB 4u                            /* (control blocks a channel renders in a row: four, a render in two passes; the
                                          * FM-1's flash cache refills a channel's code once a pass, measured its main
                                          * cost) */
static int32_t mixl_c[4][SB * CTL], mixr_c[4][SB * CTL], sdl_c[4][SB * CTL], srv_c[4][SB * CTL], scho_c[4][SB * CTL];
                                         /* (four sets: a pass's two cores', and the pass before's, which the master
                                          * reads meanwhile) */
static int32_t chb_c[2][CTL];
static sound_t live_c[2];
static uint8_t mixed_c[4][SB];
static uint32_t rc_nsb, rc_set;          /* (the pass's: set by the first core before a job, read by both) */
static float rc_dk[SB], rc_tpf0, rc_tps;
static uint32_t ch_tk[NCH], ch_tk_nv[NCH], mst_tk;   /* (each channel's time its last pass, ticks, with its voices
                                          * then; the master's last pass: the cores' shares weighed by them) */
static void render_chans(uint32_t mask, uint32_t cr)
{
    uint32_t ch, sb, i, tk0 = plat_ticks24();
    for (ch = 0; ch < NCH; ch++) {
        if (!(mask >> ch & 1u))
            continue;
        for (sb = 0; sb < rc_nsb; sb++) {   /* (a channel through the control blocks, then the next: its code
                                          * stays in the cache, measured on the FM-1 the main cost) */
            int32_t *mixl = mixl_c[rc_set + cr] + sb * CTL, *mixr = mixr_c[rc_set + cr] + sb * CTL;
            int32_t *sdl = sdl_c[rc_set + cr] + sb * CTL, *srv = srv_c[rc_set + cr] + sb * CTL;
            int32_t *scho = scho_c[rc_set + cr] + sb * CTL, *chb = chb_c[cr];
            sound_t *lv = &live_c[cr];
            tpf_core[cr] = rc_tpf0 + rc_tps * (float)(sb * CTL);   /* (the slicer's place, as the master will be) */
            ch_epoch[ch]++;
            int32_t c0 = ch_gain[ch], c1 = synth_audible(ch) ? level_q8(level[ch]) * sound_trim_q8(ch) >> 8 : 0, pk = 0;
            int32_t gl, gr, ds, rs, cs, dg;
            uint32_t id, k, nv = 0;
            for (k = 0; k < NVOICE; k++)
                nv |= trk[ch].v[k].active;
            if (nv || run_eng[ch] != snd[ch].engine)
                ch_quiet[ch] = 0;
            else if (ch_quiet[ch] < 2000u)
                ch_quiet[ch]++;
            c1 = (int32_t)((float)c1 * sw_gain(ch) * (ch_quiet[ch] ? poly_g[ch] : poly_gain(ch)));   /* (a channel
                                          * with no voice: its chord gain as it was, not counted again) */
            dg = (int32_t)(duck_gain_v(ch, rc_dk[sb]) * 256.0f);
            if (ch_quiet[ch] > 160u) {   /* nothing sounding for ~0.12 s (its effects' tails gone): not rendered */
                ch_gain[ch] = (c1 * dg) >> 8;
                lfo[ch][0].had = lfo[ch][1].had = 0;   /* (so its next note starts a MONO LFO's phrase afresh) */
                continue;
            }
            *lv = snd[ch];
            if (ovr_any[ch]) {           /* the locks (none set: not looked through, a block of 134 each channel) */
                uint32_t nl = 0;
                for (id = 0; id < SP_N; id++)
                    if (ovr[ch][id] != OVR_NONE) {
                        sp_put(lv, id, ovr[ch][id]);
                        nl++;
                    }
                ovr_any[ch] = (uint8_t)(nl != 0);
            }
            {                            /* the slots on the channel's own (the newest voice's sums, the last block's) */
                const int32_t *q = modq[ch];
                uint32_t j;
                if (q[MT_RES])
                    lv->res = (uint8_t)clamp((int32_t)lv->res + q[MT_RES] * 127 / 32768, 0, 127);
                if (q[MT_DRIVE])
                    lv->dst = (uint8_t)clamp((int32_t)lv->dst + q[MT_DRIVE] * 127 / 32768, 0, 127);
                if (q[MT_DLY])
                    lv->dly = (uint8_t)clamp((int32_t)lv->dly + q[MT_DLY] * 127 / 32768, 0, 127);
                if (q[MT_REV])
                    lv->rev = (uint8_t)clamp((int32_t)lv->rev + q[MT_REV] * 127 / 32768, 0, 127);
                if (q[MT_GLIDE])
                    lv->glide = (uint8_t)clamp((int32_t)lv->glide + q[MT_GLIDE] * 127 / 32768, 0, 127);
                for (j = 0; j < 8u; j++)     /* EDIT 1, 2: across the parameter's range */
                    if (q[MT_E1 + j]) {
                        const param_desc_t *d = desc_of(ch, SP_E0 + j);
                        lv->p[SP_E0 + j] = (int16_t)clamp((int32_t)lv->p[SP_E0 + j]
                                                           + q[MT_E1 + j] * (d->max - d->min) / 32768, d->min, d->max);
                    }
            }
            memset(chb, 0, sizeof chb_c[0]);
            {
                PROF_T(pc0);
                PRF_T(rc0);
                channel_block(ch, chb, lv, cr);
                {
                    uint32_t d = (plat_ticks24() - rc0) & 0xFFFFFFu;
                    prf_acc_c[cr][PRF_CHAN] += d;
                    prm_blk_c[cr][PRM_CHAN] += d;
                }
                PROF_ADD(2, pc0);        /* (the whole: the parts are taken off it in synth_prof_dump's reading) */
            }

            for (i = 0; i < CTL; i++) {
                int32_t a = chb[i] < 0 ? -chb[i] : chb[i];
                pk = a > pk ? a : pk;
            }
            if (pk > ch_peak[ch])
                ch_peak[ch] = pk;
            if (ch == scope_ch)              /* the graph view's scope: every second sample of the channel shown */
                for (i = 0; i < CTL; i += 2u)
                    scope_buf[scope_w++ % SCOPE_N] = (int16_t)clamp(chb[i] >> 1, -32767, 32767);
            c1 = (c1 * dg) >> 8;
            ch_gain[ch] = c1;
            if ((!c0 && !c1) || !pk)         /* (silent this block: nothing to mix) */
                continue;
            mixed_c[rc_set + cr][sb] = 1;
            if (modq[ch][MT_PAN])            /* a slot on PAN (the newest voice's) */
                lv->pan = (int8_t)clamp(lv->pan + (modq[ch][MT_PAN] >> 9), -64, 63);
            {                            /* the balance: the far side falls (the pan glided, Q8) */
                int32_t pq = glide_ch(ch, 2, &sm_pan[ch], lv->pan * 256);
                gl = pq > 0 ? (63 * 256 - pq) * 260 >> 14 : 256;
                gr = pq < 0 ? (64 * 256 + pq) * 256 >> 14 : 256;
            }
            ds = throw_echo ? 127 : lv->dly;   /* the throws: every channel's send full while held */
            rs = throw_rev ? 127 : lv->rev;
            cs = lv->cho;
            {                            /* (the block's peak times its larger gain under 2^30: the product fits 32
                                          * bits and is under the hold, so no 64-bit call a sample; one divide a block) */
            int32_t gm = c0 > c1 ? c0 : c1;
            if (!chside_on_c[cr] && gm > 0 && pk < (int32_t)(0x3FFFFFFFu / (uint32_t)gm)) {
                for (i = 0; i < CTL; i++) {
                    int32_t g = c0 + (((c1 - c0) * (int32_t)i) >> CTL_LOG2);
                    int32_t x = chb[i] * g >> 8;
                    mixl[i] += (x * gl) >> 8;
                    mixr[i] += (x * gr) >> 8;
                    sdl[i] += (x * ds) >> 7;
                    srv[i] += (x * rs) >> 7;
                    scho[i] += (x * cs) >> 7;
                }
                goto mixed_in;
            }
            }
            for (i = 0; i < CTL; i++) {
                int32_t g = c0 + (((c1 - c0) * (int32_t)i) >> CTL_LOG2);   /* (32 bits: the gains are under 2^20) */
                int32_t x = mul_sh8_sat22(chb[i], g);   /* x level (Q8), held to +-2^22 (a big trim; 36 dB
                                          * over full scale), so the rest of the mix stays in 32 bits */
                mixl[i] += (x * gl) >> 8;
                mixr[i] += (x * gr) >> 8;
                if (chside_on_c[cr]) {         /* (SPRD: the voices' side, left up and right down) */
                    int32_t xs = mul_sh8_sat22(chside_c[cr][i], g);
                    mixl[i] += xs;
                    mixr[i] -= xs;
                }
                sdl[i] += (x * ds) >> 7;
                srv[i] += (x * rs) >> 7;
                scho[i] += (x * cs) >> 7;
            }
        mixed_in:;
        }
        {                                /* (its time, for the next pass's shares) */
            uint32_t t = plat_ticks24(), k, nv = 0;
            for (k = 0; k < NVOICE; k++)
                nv += trk[ch].v[k].active;
            ch_tk[ch] = (t - tk0) & 0xFFFFFFu;
            ch_tk_nv[ch] = nv;
            tk0 = t;
        }
    }
}
/* the pass's channels as a queue both cores take from, the heaviest first, until it is empty: whichever core is
 * free takes the next, so a pass whose notes start (their attack, every operator at work: costlier than any
 * measure before them) is shared evenly as it runs. PHASE's channels are one item (its engine keeps one scratch).
 * The queue's index under a two-core lock (Peterson's: each core's flag, whose turn; a barrier between a write and
 * the read after it, plat_cpu2_sync) */
static uint8_t wq_item[NCH];
static volatile uint32_t wq_flag[2], wq_turn, wq_next, wq_n;
static uint32_t wq_take(uint32_t cr)     /* the next item (wq_n: none left) */
{
    uint32_t o = cr ^ 1u, i;
#if FM1B_CPU2
    wq_flag[cr] = 1u;
    plat_cpu2_sync();
    wq_turn = o;
    plat_cpu2_sync();
    while (wq_flag[o] && wq_turn == o && (cr || plat_cpu2_busy()))   /* (the first core never waits on a second
                                          * that has stopped) */
        plat_cpu2_sync();
#endif
    i = wq_next;
    if (i < wq_n)
        wq_next = i + 1u;
#if FM1B_CPU2
    plat_cpu2_sync();
    wq_flag[cr] = 0;
    plat_cpu2_sync();
#endif
    (void)o;
    return i;
}
static void wq_run(uint32_t cr)          /* this core's share: items until none is left */
{
    uint32_t i;
    while ((i = wq_take(cr)) < wq_n)
        render_chans(wq_item[i], cr);
}
#if FM1B_CPU2
static void render_job(uint32_t arg) { (void)arg; wq_run(1u); }   /* (the second core's job) */
#endif

void synth_render(int32_t *lr, uint32_t n, uint32_t master_q12)
{
    snap_t0 = synth_ticks();
    render_epoch++;                      /* (the channels' once-a-render values: fx.c lfo_params) */
    PRF_T(rs0);
    og_floor = 0.01468f * ((float)master_q12 / 1024.0f) * ((float)master_q12 / 1024.0f);   /* (the switch guard's
                                          * floor: -19 LUFS at MASTER half way, the gain 1024, where the sounds are matched) */
    uint32_t q0 = quiet_blocks, a0 = all_blocks;
    uint32_t done = 0, i, ch, dly_d = dly_samples(), mixed;
    int32_t dfb = fxv[FX_DFB] * 235, dtone = 3000 + fxv[FX_DTONE] * 232, dlvl = fxv[FX_DLVL];
    int32_t rfb = 23000 + fxv[FX_RSIZE] * 70, rdamp = fxv[FX_RDAMP] * 200, rlvl = fxv[FX_RLVL];
    float tick_per_smp = 96.0f / beat_samples(), echo_w = punch_mix[14], freeze_w = punch_mix[23];
    flt_reso = clamp(mst[MST_RESO], 0, 10);
    if (echo_w > 0.0f) {                 /* the echo punch-in: the delay at a dotted eighth, more repeats */
        dly_d = (uint32_t)fm_minf(beat_samples() * 0.75f, 2.0f * (float)DLY_N - 4.0f);
        dfb = (int32_t)fm_maxf((float)dfb, 20000.0f * echo_w);
        dlvl = (int32_t)fm_maxf((float)dlvl, 90.0f * echo_w);
    }
    if (freeze_w > 0.0f)                 /* FREEZE: the reverb holds */
        rfb = (int32_t)((float)rfb * (1.0f - freeze_w) + 32600.0f * freeze_w);
    {
        PRF_T(re0);
        events();
        re0 = (plat_ticks24() - re0) & 0xFFFFFFu;
        prf_ev += re0;
        prm_blk[PRM_EVENTS] += re0;
    }
    {
    uint32_t mdone = 0, pnsb = 0, pset = 0, set = 2u;   /* (the master runs a pass behind the channels: the
                                          * channels of a pass on both cores while the first core also runs the master
                                          * over the pass before, so neither core waits on the master alone) */
    float pdk[SB], dke = duck_env, tpf_next = tp_frac;
    while (mdone < n) {
        uint32_t nsb = done < n ? (n - done + CTL - 1u) / CTL : 0u, sb, m0 = 0, m1 = 0, two = 0;
        float dk[SB];
        if (nsb > SB)
            nsb = SB;
        if (nsb) {                       /* the pass's channels: their sets cleared, the cores' shares weighed */
            uint32_t w0 = 0, w1 = 0, k, pl = n - done < nsb * CTL ? n - done : nsb * CTL;
            set ^= 2u;
            memset(mixl_c[set], 0, sizeof mixl_c[0]);
            memset(mixr_c[set], 0, sizeof mixr_c[0]);
            memset(sdl_c[set], 0, sizeof sdl_c[0]);
            memset(srv_c[set], 0, sizeof srv_c[0]);
            memset(scho_c[set], 0, sizeof scho_c[0]);
            memset(mixed_c[set], 0, sizeof mixed_c[0]);
            memset(mixed_c[set + 1u], 0, sizeof mixed_c[0]);
            for (sb = 0; sb < nsb; sb++) {   /* (each control block's DUCK, as it falls) */
                dke *= fm_expf(-(float)CTL / (beat_samples() * 0.5f) * 4.0f);   /* gone in an eighth */
                dk[sb] = dke;
            }
            rc_nsb = nsb;
            rc_set = set;
            rc_tpf0 = tpf_next;          /* (the slicer's place: where the master will be at this pass) */
            rc_tps = tick_per_smp;
            tpf_next += tick_per_smp * (float)pl;
            for (sb = 0; sb < nsb; sb++)
                rc_dk[sb] = dk[sb];
            for (ch = 0; ch < NCH; ch++)
                if (sw_new[ch])          /* (a sound changed: its fade from 0, on the first core) */
                    sw_switch(ch);
            {                            /* the queue: each channel weighed by its own last time (its voices the
                                          * same), else its voices' measured cost; the heaviest first */
                uint32_t wch[NCH], left = 0, ph = 0, pw = 0, ni = 0;
                for (ch = 0; ch < NCH; ch++) {
                    uint32_t nv = 0, est = 1u;
                    for (k = 0; k < NVOICE; k++)
                        if (trk[ch].v[k].active)
                            nv++, est += eng_cost(ch);
                    est = est * nsb * 17u;   /* (0.1 % of a control block: ~17 ticks) */
                    wch[ch] = nv && nv == ch_tk_nv[ch] && ch_tk[ch] ? ch_tk[ch] : est;
                    if (run_eng[ch] == E_PHASE)
                        ph |= 1u << ch, pw += wch[ch];
                    else
                        left |= 1u << ch;
                }
                while (left || ph) {
                    uint32_t bc = 0, bw = 0;
                    for (ch = 0; ch < NCH; ch++)
                        if ((left >> ch & 1u) && wch[ch] >= bw)
                            bw = wch[ch], bc = ch;
                    if (ph && (pw >= bw || !left)) {   /* (PHASE's, as one item) */
                        wq_item[ni++] = (uint8_t)ph;
                        ph = 0;
                    } else {
                        wq_item[ni++] = (uint8_t)(1u << bc);
                        left &= ~(1u << bc);
                    }
                }
                wq_n = ni;
                wq_next = 0;
                wq_flag[0] = wq_flag[1] = 0;
                m1 = ni > 1u;            /* (a second core is worth handing it at all) */
                (void)w0, (void)w1, (void)m0;
            }
#if FM1B_CPU2
            if (m1 && plat_cpu2_on()) {
                memset(mixl_c[set + 1u], 0, sizeof mixl_c[0]);
                memset(mixr_c[set + 1u], 0, sizeof mixr_c[0]);
                memset(sdl_c[set + 1u], 0, sizeof sdl_c[0]);
                memset(srv_c[set + 1u], 0, sizeof srv_c[0]);
                memset(scho_c[set + 1u], 0, sizeof scho_c[0]);
                plat_cpu2_sync();
                two = (uint32_t)plat_cpu2_run(render_job, 0u);
            }
#endif
        }
        if (pnsb) {                      /* the master over the pass before (its mix the first core's set) */
        uint32_t mt0 = plat_ticks24();
        for (sb = 0; sb < pnsb; sb++) {   /* the master, a control block at a time, as before */
        uint32_t len = n - mdone < CTL ? n - mdone : CTL;
        int32_t g0 = gain_q12, g1 = (int32_t)master_q12;
        int32_t *mixl = mixl_c[pset] + sb * CTL, *mixr = mixr_c[pset] + sb * CTL, *sdl = sdl_c[pset] + sb * CTL;
        int32_t *srv = srv_c[pset] + sb * CTL, *scho = scho_c[pset] + sb * CTL;
        duck_env = pdk[sb];
        mixed = mixed_c[pset][sb];
        all_blocks++;
        if (!mixed && fx_quiet >= 2u * DLY_N + 64u && !cho_hold && !click_n && !punch_busy() && !mst[MST_TSRC]
            && !mst[MST_DUST] && !mst[MST_FILT] && dj_cur > -0.02f && dj_cur < 0.02f
            && fm_fabsf(dcb[1]) < 2e-5f && fm_fabsf(dcb[3]) < 2e-5f) {   /* (and the DC blocker's own tail gone:
                                          * the output stepping from it to 0 was a click, a decaying pluck's) */
            for (i = 0; i < len; i++)    /* all quiet: the block silent at once (the punch-ins' ring kept in time) */
                lr[2 * (mdone + i)] = lr[2 * (mdone + i) + 1] = 0;
            punch_idle(len);
            memset(dcb, 0, sizeof dcb);  /* (its tail under 2e-5: gone, not left to turn denormal) */
            quiet_blocks++;
            tp_frac += tick_per_smp * (float)len;
            gain_q12 = g1;
            mdone += len;
            continue;
        }
        PROF_T(pb0);
        PRF_T(rb0);
        {                                /* the master in stages over the block (each stage a tight loop, in the
                                          * order a sample went through them; each stage's state its own, so the same
                                          * samples), each timed for the profile */
            float fl[CTL], fr[CTL];
            int32_t fxb[CTL];
            uint32_t ts = plat_ticks24(), t2;
            for (i = 0; i < len; i++) {  /* the delay and the reverb (their sends), the click */
                int32_t fx, dl = sdl[i], rv = srv[i];
                if (echo_w > 0.0f)
                    dl += (int32_t)((float)(mixl[i] + mixr[i]) * 0.5f * echo_w);
                if (freeze_w > 0.0f && pr_ac - punch_t0[23] < (uint32_t)(FS / 10u))
                    rv += (int32_t)((float)(mixl[i] + mixr[i]) * 0.5f * freeze_w);
                if (dl || rv || fx_quiet < 2u * DLY_N + 64u)
                    fx = fx_tick(dl, rv, dly_d, dfb, dtone, dlvl, rfb, rdamp, rlvl);
                else                     /* (their lines silent, nothing coming in: skipped) */
                    fx = 0;
                if (click_n) {
                    click_ph += click_inc;
                    fx += sine_i(click_ph) * (int32_t)click_n / (int32_t)(FS / 40u) >> 2;
                    click_n--;
                }
                fl[i] = (float)(mixl[i] + fx) / 65536.0f;
                fr[i] = (float)(mixr[i] + fx) / 65536.0f;
            }
            t2 = plat_ticks24(); prf_mst[0] += (t2 - ts) & 0xFFFFFFu; ts = t2;
            for (i = 0; i < len; i++) {  /* the chorus: while something is sent, and its buffer's length after */
                if (scho[i])
                    cho_hold = CHO_N;
                if (cho_hold) {
                    cho_hold--;
                    chorus_tick((float)scho[i] / 65536.0f, &fl[i], &fr[i]);
                }
            }
            if (mst[MST_TSRC])
                for (i = 0; i < len; i++) {
                    float tx = texture_tick();
                    fl[i] += tx;
                    fr[i] += tx;
                }
            t2 = plat_ticks24(); prf_mst[1] += (t2 - ts) & 0xFFFFFFu; ts = t2;
            if (mst[MST_DUST] > 0 || punch_mask || punch_on || mst[MST_FILT] || !(dj_cur > -0.02f && dj_cur < 0.02f))
                for (i = 0; i < len; i++) {   /* DUST, the punch-ins (their ring), the DJ filter */
                    dust_tick(&fl[i], &fr[i]);
                    punch_tick(&fl[i], &fr[i]);
                    dj_tick(&fl[i], &fr[i]);
                    tp_frac += tick_per_smp;
                }
            else                         /* (none of them on: only the punch-ins' ring, kept as punch_tick keeps it) */
                for (i = 0; i < len; i++) {
                    if (!(pr_half ^= 1u)) {
                        pr_buf[pr_w] = (int16_t)fm_clampf((fl[i] + fr[i]) * 0.5f * 16384.0f, -32767.0f, 32767.0f);
                        pr_w = pr_w + 1u >= PR_N ? 0u : pr_w + 1u;
                    }
                    pr_ac++;
                    tp_frac += tick_per_smp;
                }
            t2 = plat_ticks24(); prf_mst[2] += (t2 - ts) & 0xFFFFFFu; ts = t2;
            for (i = 0; i < len; i++) {  /* MASTER's gain, the DC blocker, LOWCUT, the limiter, the soft knee */
                int32_t g = g0 + (((g1 - g0) * (int32_t)i) >> CTL_LOG2);
                float l = fl[i], r = fr[i], lg, gb = out_gb0 + (out_gb - out_gb0) * (float)i * (1.0f / (float)CTL);
                l *= (float)g * (OUT_LEVEL / 4096.0f);
                r *= (float)g * (OUT_LEVEL / 4096.0f);
                {                        /* the output's DC blocker (~5 Hz): an engine's or an effect's offset never
                                          * reaches the speaker or eats the headroom (y = x - x1 + R y1) */
                    float yl = l - dcb[0] + 0.99929f * dcb[1], yr = r - dcb[2] + 0.99929f * dcb[3];
                    dcb[0] = l;
                    dcb[1] = yl;
                    dcb[2] = r;
                    dcb[3] = yr;
                    l = yl;
                    r = yr;
                }
                if (lowcut_on) {         /* LOWCUT: the speaker's lows (it cannot play them), a 2-pole high-pass ~150 Hz */
                    lc[0] += (l - lc[0]) * 0.0211f;
                    lc[1] += (lc[0] - lc[1]) * 0.0211f;
                    lc[2] += (r - lc[2]) * 0.0211f;
                    lc[3] += (lc[2] - lc[3]) * 0.0211f;
                    l -= lc[1];
                    r -= lc[3];
                }
                lg = limit_tick(l, r, gb);
                /* a voice peaks near 24000 (VOICE_FS): at full MASTER about -9 dBFS; the limiter keeps the sum below
                 * full scale, the soft knee takes what it lets through */
                lr[2 * (mdone + i)] = clamp(soft_knee((int32_t)(l * lg * 8388607.0f), 7000000), -8388607, 8388607);
                lr[2 * (mdone + i) + 1] = clamp(soft_knee((int32_t)(r * lg * 8388607.0f), 7000000), -8388607, 8388607);
            }
            t2 = plat_ticks24(); prf_mst[3] += (t2 - ts) & 0xFFFFFFu;
        }
        out_block(len);
        PROF_ADD(6, pb0);
        {
            uint32_t d = (plat_ticks24() - rb0) & 0xFFFFFFu;
            prf_acc[PRF_MASTER] += d;
            prm_blk[PRM_MASTER] += d;
        }
        gain_q12 = g1;
        mdone += len;
        }
        mst_tk = (plat_ticks24() - mt0) & 0xFFFFFFu;
        }
        sw_guard();                      /* (a sound changed this pass: the guard from its first audio on) */
        if (nsb) {
            wq_run(0u);
#if FM1B_CPU2
            if (two) {
                PRF_T(wt0);
                {
                    uint32_t j;
                    if (plat_cpu2_wait() != 0) {   /* (given up: what is left of the queue here; one core from now
                                          * on; what it finished is in its set) */
                        wq_flag[1] = 0;
                        wq_run(0u);
                    }
                    plat_cpu2_sync();
                    for (j = 0; j < nsb * CTL; j++) {   /* (the second core's mix and sends, in) */
                        mixl_c[set][j] += mixl_c[set + 1u][j];
                        mixr_c[set][j] += mixr_c[set + 1u][j];
                        sdl_c[set][j] += sdl_c[set + 1u][j];
                        srv_c[set][j] += srv_c[set + 1u][j];
                        scho_c[set][j] += scho_c[set + 1u][j];
                    }
                    for (j = 0; j < nsb; j++)
                        mixed_c[set][j] |= mixed_c[set + 1u][j];
                }
                prf_wait_blk += (plat_ticks24() - wt0) & 0xFFFFFFu;
            }
#endif
            pset = set;
            pnsb = nsb;
            for (sb = 0; sb < nsb; sb++)
                pdk[sb] = dk[sb];
            done += n - done < nsb * CTL ? n - done : nsb * CTL;
        } else
            pnsb = 0;
    }
    duck_env = dke;
    }
    {                                    /* (the whole render silent: the saves wait for a run of them, app.c) */
        uint32_t q = quiet_blocks - q0, al = all_blocks - a0;
        silent_run = al && q == al ? silent_run + 1u : 0u;
    }
    {                                    /* (when the LFOs' values were last taken, and how long the render took: the
                                          * picture's dot, synth_lfo_phase_at) */
        uint32_t t = synth_ticks();
        snap_render_tk = t - snap_t0;
        prf_block((plat_ticks24() - rs0) & 0xFFFFFFu, n);
        if (bn.on)                       /* (the benchmark: nothing heard) */
            memset(lr, 0, 2u * n * sizeof lr[0]);
        snap_tk = t;
        snap_n = n;
    }
}

void synth_init(void)
{
    uint32_t ch;
    times_init();
    synth_vel_sens(0);
    {
        uint32_t c, k;
        for (c = 0; c < NPART; c++)
            for (k = 0; k < NVOICE; k++)
                shed_q[c][k] = 32767;
    }
    for (ch = 0; ch < NCH; ch++) {
        synth_default_mod(&smod[ch]);
        synth_set_sound(ch, 0);
        track_reset(ch);
        synth_unlock(ch);
        level[ch] = 100;
        ch_gain[ch] = level_q8(100);
    }
    q_r = q_w;
    all_off = 0;
}

/* the benchmark's notes (the main loop, ~60 times a second): an eighth-note grid; FM6 TINE EP four-note chords and
 * SUPERSAW three-note chords a half note, PHYS HARP an arpeggio, GRAIN CLOUD PAD two notes a bar, ANALOG a lead line,
 * the DRUM kit's kick, snare and hats: every channel busy, as a loop with a part played over it */
#define BENCH_MS 60000u
static void bench_sound(uint32_t ch, uint32_t engine, uint32_t preset)
{
    sound_t x;
    sound_from_preset(&x, engine, preset);
    factory_mod(ch, &x);
    sound_put(ch, &x);
}
void synth_bench_start(void)
{
    uint32_t ch;
    if (bn.on)
        return;
    for (ch = 0; ch < NCH; ch++) {
        bn_snd[ch] = snd[ch];
        bn_m[ch] = smod[ch];
        bn_m2[ch] = smod2[ch];
    }
    synth_all_off();
    bench_sound(0, E_FM6, 0);            /* TINE EP */
    bench_sound(1, E_SUPER, 0);          /* SUPERSAW */
    bench_sound(2, E_PHYS, 8);           /* HARP */
    bench_sound(3, E_GRAIN, 0);          /* CLOUD PAD */
    bench_sound(4, E_ANALOG, 0);         /* SAW LEAD */
    bench_sound(5, E_DRUM, 0);           /* the kit */
    bn.late = bn.peak = bn.step = 0;
    bn.t0 = 0;
    bn.state = 1;
    bn.on = 1;
}
static void bench_notes(uint32_t k, int on)   /* step k's notes on (or the last step's off) */
{
    static const uint8_t EP[4][4] = {{60, 64, 67, 71}, {57, 60, 64, 67}, {62, 65, 69, 72}, {55, 59, 62, 65}};
    static const uint8_t ARP[8] = {48, 55, 60, 64, 67, 64, 60, 55};
    static const uint8_t LEAD[8] = {72, 74, 76, 79, 76, 74, 72, 67};
    uint32_t i, c = (k / 4u) % 4u;
    void (*f)(uint32_t, uint32_t, uint32_t) = on ? synth_note_on : 0;
    if (k % 4u == 0u)
        for (i = 0; i < 4u; i++)
            on ? synth_note_on(0, EP[c][i], 96) : synth_note_off(0, EP[(k / 4u + 3u) % 4u][i]);
    if (k % 4u == 2u)
        for (i = 0; i < 3u; i++)
            on ? synth_note_on(1, EP[c][i] - 12u, 90) : synth_note_off(1, EP[(k / 4u + 3u) % 4u][i] - 12u);
    on ? synth_note_on(2, ARP[k % 8u], 100) : synth_note_off(2, ARP[(k + 7u) % 8u]);
    if (k % 8u == 0u)
        for (i = 0; i < 2u; i++)
            on ? synth_note_on(3, EP[c][i] + 12u, 80) : synth_note_off(3, EP[(k / 4u + 3u) % 4u][i] + 12u);
    if (k % 2u == 0u)
        on ? synth_note_on(4, LEAD[(k / 2u) % 8u], 100) : synth_note_off(4, LEAD[(k / 2u + 7u) % 8u]);
    if (on) {
        synth_note_on(5, 42, 90);        /* (the hats, each step; the kick and the snare on the beats) */
        if (k % 4u == 0u)
            synth_note_on(5, 36, 120);
        if (k % 4u == 2u)
            synth_note_on(5, 38, 110);
    }
    (void)f;
}
void synth_bench_tick(uint32_t now)      /* (the main loop) */
{
    uint32_t k, ch;
    if (!bn.on)
        return;
    if (!bn.t0)
        bn.t0 = now ? now : 1u;          /* (not now | 1: an even now made now - t0 wrap, the run over at once) */
    if ((int32_t)(now - bn.t0) < 0)
        now = bn.t0;
    k = (now - bn.t0) / 125u;             /* (an eighth note at 120 BPM) */
    while (bn.step <= k && now - bn.t0 < BENCH_MS) {
        if (bn.step)
            bench_notes(bn.step, 0);      /* (the notes that end here: the step's own lengths, roughly) */
        bench_notes(bn.step, 1);
        bn.step++;
    }
    if (now - bn.t0 < BENCH_MS)
        return;
    synth_all_off();
    for (ch = 0; ch < NCH; ch++) {
        smod[ch] = bn_m[ch];
        smod2[ch] = bn_m2[ch];
        sound_put(ch, &bn_snd[ch]);
    }
    bn.state = bn.late == 0u && bn.peak < 850u ? 2u : 3u;   /* PASS: no late block, the slowest under 85 % */
    bn.on = 0;
}
/* 0 never run, 1 running, 2 PASS, 3 FAIL; its slowest block (per mille), late blocks, seconds run */
uint32_t synth_bench(uint32_t i)
{
    return i == 0u ? bn.state : i == 1u ? bn.peak : i == 2u ? bn.late
         : bn.on && bn.t0 && (int32_t)(plat_ms() - bn.t0) > 0 ? (plat_ms() - bn.t0) / 1000u
         : bn.state >= 2u ? BENCH_MS / 1000u : 0u;
}
