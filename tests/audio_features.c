/* SPDX-License-Identifier: MPL-2.0
 * Copyright (C) 2026 nullwave contributors */
/* A WAV's features, frame by frame, for tests/audible_test.py: what a control does to the sound, measured. 16-bit
 * stereo WAVs from the host simulator (44.1 kHz), mixed to mono, in frames of 1024 samples (23 ms):
 *   the level (dB), eight bands' levels (dB, Goertzel at 100 Hz .. 8 kHz, log spaced), the pitch (a MIDI note, from
 *   the normalised autocorrelation; 0 unvoiced), the left-right difference (dB under the level: the stereo width).
 * Usage: audio_features A.wav [B.wav ...]  -> one line a frame: "file frame level b0..b7 pitch side"
 *        audio_features --loud T0 STEP LEN COUNT A.wav  -> COUNT loudness readings (LUFS-like: ITU-R BS.1770's K-weighting,
 *        the mean square over LEN seconds from T0, T0 + STEP, ..), one a line: how loud each note is to the ear */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define FS 44100.0
#define N 1024
#define NB 8

static double db(double p) { return p > 1e-12 ? 10.0 * log10(p) : -120.0; }

static int16_t *load(const char *path, long *frames)
{
    FILE *f = fopen(path, "rb");
    unsigned char h[12], ck[8];
    int16_t *d = 0;
    if (!f)
        return 0;
    if (fread(h, 1, 12, f) != 12 || memcmp(h, "RIFF", 4) || memcmp(h + 8, "WAVE", 4)) {
        fclose(f);
        return 0;
    }
    while (fread(ck, 1, 8, f) == 8) {
        long n = ck[4] | ck[5] << 8 | ck[6] << 16 | (long)ck[7] << 24;
        if (!memcmp(ck, "data", 4)) {
            d = (int16_t *)malloc((size_t)n);
            *frames = (long)(fread(d, 1, (size_t)n, f) / 4);
            break;
        }
        fseek(f, n + (n & 1), SEEK_CUR);
    }
    fclose(f);
    return d;
}

/* ITU-R BS.1770 K-weighting at fs (the high shelf, then the high-pass; pyloudnorm's design): a mono signal, in place */
static void kweight(double *x, long n, double fs)
{
    double b[2][3], a[2][3], z[2][2] = {{0, 0}, {0, 0}};
    {                                    /* the shelf: +4 dB above ~1.5 kHz */
        double G = 3.99984385397, Q = 0.7071752369554193, fc = 1681.974450955533;
        double K = tan(M_PI * fc / fs), Vh = pow(10.0, G / 20.0), Vb = pow(Vh, 0.4996667741545416);
        double a0 = 1.0 + K / Q + K * K;
        b[0][0] = (Vh + Vb * K / Q + K * K) / a0;
        b[0][1] = 2.0 * (K * K - Vh) / a0;
        b[0][2] = (Vh - Vb * K / Q + K * K) / a0;
        a[0][0] = 1.0;
        a[0][1] = 2.0 * (K * K - 1.0) / a0;
        a[0][2] = (1.0 - K / Q + K * K) / a0;
    }
    {                                    /* the high-pass: ~38 Hz */
        double Q = 0.5003270373253953, fc = 38.13547087613982, K = tan(M_PI * fc / fs);
        double a0 = 1.0 + K / Q + K * K;
        b[1][0] = 1.0;
        b[1][1] = -2.0;
        b[1][2] = 1.0;
        a[1][0] = 1.0;
        a[1][1] = 2.0 * (K * K - 1.0) / a0;
        a[1][2] = (1.0 - K / Q + K * K) / a0;
    }
    for (int f = 0; f < 2; f++)
        for (long i = 0; i < n; i++) {   /* (transposed direct form II) */
            double y = b[f][0] * x[i] + z[f][0];
            z[f][0] = b[f][1] * x[i] - a[f][1] * y + z[f][1];
            z[f][1] = b[f][2] * x[i] - a[f][2] * y;
            x[i] = y;
        }
}

static int loud(int argc, char **argv)
{
    double t0 = atof(argv[2]), step = atof(argv[3]), len = atof(argv[4]);
    int count = atoi(argv[5]), k;
    long n = 0, i;
    int16_t *d = load(argv[6], &n);
    double *l, *r;
    if (!d)
        return 1;
    l = (double *)malloc(sizeof(double) * (size_t)n);
    r = (double *)malloc(sizeof(double) * (size_t)n);
    for (i = 0; i < n; i++) {
        l[i] = d[2 * i] / 32768.0;
        r[i] = d[2 * i + 1] / 32768.0;
    }
    kweight(l, n, FS);
    kweight(r, n, FS);
    for (k = 0; k < count; k++) {
        long s0 = (long)((t0 + k * step) * FS), s1 = s0 + (long)(len * FS);
        double acc = 0.0;
        if (s1 > n)
            s1 = n;
        for (i = s0; i < s1; i++)
            acc += l[i] * l[i] + r[i] * r[i];
        printf("%.2f\n", s1 > s0 ? -0.691 + 10.0 * log10(acc / (double)(s1 - s0) + 1e-20) : -120.0);
    }
    free(l);
    free(r);
    free(d);
    return 0;
}

int main(int argc, char **argv)
{
    static const double BF[NB] = {100, 200, 400, 800, 1600, 3200, 5000, 8000};
    static double m[N], s[N];
    int a;
    if (argc == 7 && !strcmp(argv[1], "--loud"))
        return loud(argc, argv);
    for (a = 1; a < argc; a++) {
        long n = 0, fr, i;
        int16_t *d = load(argv[a], &n);
        if (!d) {
            fprintf(stderr, "audio_features: %s: not a 16-bit WAV\n", argv[a]);
            return 1;
        }
        for (fr = 0; (fr + 1) * N <= n; fr++) {
            double pw = 0.0, ps = 0.0, bands[NB], pitch = 0.0;
            int b, lag, best = 0;
            double r0 = 0.0, bestr = 0.0;
            for (i = 0; i < N; i++) {
                double l = d[2 * (fr * N + i)] / 32768.0, r = d[2 * (fr * N + i) + 1] / 32768.0;
                m[i] = (l + r) * 0.5;
                s[i] = (l - r) * 0.5;
                pw += m[i] * m[i];
                ps += s[i] * s[i];
            }
            for (b = 0; b < NB; b++) {   /* Goertzel, Hann window */
                double w = 2.0 * M_PI * BF[b] / FS, c = 2.0 * cos(w), q1 = 0.0, q2 = 0.0;
                for (i = 0; i < N; i++) {
                    double x = m[i] * (0.5 - 0.5 * cos(2.0 * M_PI * i / (N - 1))), q0 = c * q1 - q2 + x;
                    q2 = q1;
                    q1 = q0;
                }
                bands[b] = db((q1 * q1 + q2 * q2 - c * q1 * q2) / (N * N / 4.0));
            }
            for (i = 0; i < N / 2; i++)
                r0 += m[i] * m[i];
            if (r0 > 1e-7) {             /* pitch: lags 40 Hz .. 1.1 kHz, the first strong peak */
                for (lag = (int)(FS / 1100.0); lag < N / 2 && lag < (int)(FS / 40.0); lag++) {
                    double r = 0.0, e = 0.0;
                    for (i = 0; i < N / 2; i++) {
                        r += m[i] * m[i + lag];
                        e += m[i + lag] * m[i + lag];
                    }
                    r /= sqrt(r0 * e + 1e-20);
                    if (r > bestr) {
                        bestr = r;
                        best = lag;
                    }
                }
                if (bestr > 0.8 && best)
                    pitch = 69.0 + 12.0 * log2(FS / best / 440.0);
            }
            printf("%s %ld %.2f", argv[a], fr, db(pw / N));
            for (b = 0; b < NB; b++)
                printf(" %.2f", bands[b]);
            printf(" %.2f %.2f\n", pitch, db(ps / N) - db(pw / N));
        }
        free(d);
    }
    return 0;
}
