/* Cross-layer security study (security_interactions/): dudect harness that ALSO records the timing
 * distribution, so that effect size, variability and statistical detectability can be separated.
 *
 * Derived from ../../src/dudect_gcm.c (left unchanged). The measured operation is the same verbatim
 * gcm() routine of src/aes_bench.c (AES-128-GCM, 64 B message, fresh EVP context per call); the same
 * dudect.h measurement loop (mfence+rdtsc between consecutive calls, first 100k batch discarded,
 * 100 cropping percentiles fixed from that batch, second-order test). Additions, all passive:
 *   - fixed budget, never stops early (matched budgets across conditions);
 *   - per-chunk, per-class histograms of the exact samples dudect pushes to its t-tests
 *     (1-tick bins 0..HMAX-1, plus overflow count/sum/sumsq), written to OUT.hist;
 *   - t-statistic trajectory at every chunk, all 102 final t values, the 100 cropping thresholds,
 *     own-CPU frequency reading and rusage, written to OUT.json.
 * Tests (secret = varied input; all inputs synthetic):
 *   key  : fixed vs random key (plaintext/IV fixed)             [as in Exp 2]
 *   pt   : fixed vs random plaintext (key/IV fixed)             [as in Exp 2]
 *   null : classes prepared as in pt, computation ignores class data (negative control) [as in Exp 2]
 *   ptz  : all-zero fixed plaintext vs random plaintext         [mechanism probe]
 *   cal  : pt test + K dependent IMULs executed for class 1 only (positive control with a small,
 *          fixed, few-cycle class difference; K = PARAM, default 1)
 *   blk  : BLOCKED design: the class is constant within each 100k batch (batch classes random,
 *          seeded); class 0 = all-zero key and plaintext, class 1 = fresh random key and plaintext
 *          per call. Sensitive to slow, state-based effects (e.g. frequency) that dudect's per-call
 *          interleaving averages out. Analysed on batch means; dudect's own t is meaningless here.
 *   memcpy: harness-only control (requested by agent proposed_s2): gcm() replaced by a 64 B memcpy of the
 *          class data into a stack buffer plus a fixed, data-independent loop of ~3,000 cycles (1,000
 *          dependent IMULs); same input preparation, classes and measurement as pt
 * v2 (this file): copy of dudect_gcm_hist.c (which produced the main campaign, unchanged) + the memcpy test +
 * compile-time MSG/BATCH/CHUNK_B for the 16 KiB production record size (requested by agent proposed_s1).
 * For MSG > 64 the random-class plaintexts are 16 KiB windows at random 64 B-aligned offsets of a 64 MiB
 * pool of /dev/urandom bytes (regenerating 160 MB of urandom per batch would dominate the run time).
 * PARAM "uniform" (v2 only, H11 test): both classes are written by the same user-space stores in ONE
 *   interleaved pass (class bit and random bytes from a user-space splitmix stream seeded from /dev/urandom;
 *   class 0 = memcpy of the fixed input). The default preparation (as in dudect and Exp 2) writes the random
 *   class first with a bulk read() from /dev/urandom and then overwrites class-0 slots with memcpy, calling
 *   read() once per measurement for the class bit, so the two classes can differ in cache state.
 * usage: dudect_gcm_hist TEST BUDGET SEED OUTPREFIX [PARAM]
 * build: gcc -O2 -I ../third_party/dudect/src -o build/dudect_gcm_hist src/dudect_gcm_hist.c -lcrypto -lm */
#define _GNU_SOURCE
#include <openssl/evp.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <time.h>

#define DUDECT_IMPLEMENTATION
#include "dudect.h"

#ifndef MSG
#define MSG 64
#endif
#ifndef BATCH
#define BATCH 100000
#endif
#ifndef CHUNK_B
#define CHUNK_B 10
#endif
#define POOL (64u << 20)
static unsigned char *pool;
static uint64_t prng;
static int PREP_UNIFORM;
#define HMAX 32768
static unsigned char fixed_key[16], fixed_pt[MSG], pub_iv[12], pub_pt[MSG], zero[MSG];
static int TEST; /* 0 key, 1 pt, 3 null, 4 ptz, 5 cal, 6 blk, 7 memcpy */
static unsigned K_CAL = 1;
static uint8_t *BASE;
static uint8_t *CLS;
static size_t CHUNK_BYTES;
static int BATCH_CLASS;
static volatile uint64_t SINK;

/* ---- verbatim from src/aes_bench.c ---- */
static int hex(const char *s, unsigned char *o) {
    int n = 0;
    for (; s[0] && s[1]; s += 2) sscanf(s, "%2hhx", &o[n++]);
    return n;
}

static int gcm(const unsigned char *k, const unsigned char *iv, int ivl, const unsigned char *in, int n,
               unsigned char *out, unsigned char *tag) {
    EVP_CIPHER_CTX *c = EVP_CIPHER_CTX_new();
    int l, ok = c && EVP_EncryptInit_ex(c, EVP_aes_128_gcm(), NULL, NULL, NULL) &&
                EVP_CIPHER_CTX_ctrl(c, EVP_CTRL_GCM_SET_IVLEN, ivl, NULL) &&
                EVP_EncryptInit_ex(c, NULL, NULL, k, iv) && EVP_EncryptUpdate(c, out, &l, in, n) &&
                EVP_EncryptFinal_ex(c, out + l, &l) && EVP_CIPHER_CTX_ctrl(c, EVP_CTRL_GCM_GET_TAG, 16, tag);
    EVP_CIPHER_CTX_free(c);
    return ok;
}
/* ---- end verbatim ---- */

static int kat(void) {
    unsigned char k[16], iv[12], p[64], c[64], t[16], ec[64], et[16];
    hex("feffe9928665731c6d6a8f9467308308", k);
    hex("cafebabefacedbaddecaf888", iv);
    hex("d9313225f88406e5a55909c5aff5269a86a7a9531534f7da2e4c303d8a318a72"
        "1c3c0c95956809532fcf0e2449a6b525b16aedf5aa0de657ba637b391aafd255", p);
    hex("42831ec2217774244b7221b784d0d49ce3aa212f2c02a4e035c17e2329aca12e"
        "21d514b25466931c7d8f6a5aac84aa051ba30b396a0aac973d58e091473f5985", ec);
    hex("4d5c2af327cd64a62cf35abd2ba6fab4", et);
    return gcm(k, iv, 12, p, 64, c, t) && !memcmp(c, ec, 64) && !memcmp(t, et, 16);
}

static uint64_t splitmix(uint64_t *s) {
    uint64_t z = (*s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

static void fill(unsigned char *b, size_t n, uint64_t *s) {
    for (size_t i = 0; i < n; i++) b[i] = (unsigned char)splitmix(s);
}

uint8_t do_one_computation(uint8_t *data) {
    unsigned char out[MSG + 16], tag[16];
    if (TEST == 0)
        gcm(data, pub_iv, 12, pub_pt, MSG, out, tag);
    else if (TEST == 3)
        gcm(fixed_key, pub_iv, 12, pub_pt, MSG, out, tag);
    else if (TEST == 6)
        gcm(data, pub_iv, 12, data + 16, MSG, out, tag);
    else if (TEST == 7) {
        memcpy(out, data, MSG);
        __asm__ volatile("" : : "r"(out) : "memory");
        uint64_t x = out[0] | 1;
        for (unsigned i = 0; i < 1000; i++) __asm__ volatile("imul $3, %0, %0" : "+r"(x));
        tag[0] = (unsigned char)x;
    } else
        gcm(fixed_key, pub_iv, 12, data, MSG, out, tag);
    if (TEST == 5 && CLS[(size_t)(data - BASE) / CHUNK_BYTES]) { /* positive control, class 1 only */
        uint64_t x = SINK | 1;
        for (unsigned i = 0; i < K_CAL; i++) __asm__ volatile("imul $3, %0, %0" : "+r"(x));
        SINK = x;
    }
    return tag[0] ^ out[0];
}

void prepare_inputs(dudect_config_t *c, uint8_t *input_data, uint8_t *classes) {
    BASE = input_data; CLS = classes; CHUNK_BYTES = c->chunk_size;
    if (PREP_UNIFORM && TEST != 6) {
        const unsigned char *src = TEST == 0 ? fixed_key : TEST == 4 ? zero : fixed_pt;
        for (size_t i = 0; i < c->number_measurements; i++) {
            uint8_t *d = input_data + i * c->chunk_size;
            classes[i] = (uint8_t)(splitmix(&prng) & 1);
#ifdef USTORE /* amendment 4: both classes written by the same scalar store loop, one splitmix draw per word */
            for (size_t k = 0; k < c->chunk_size; k += 8) {
                uint64_t r = splitmix(&prng);
                if (classes[i] == 0) memcpy(&r, src + k, 8);
                memcpy(d + k, &r, 8);
            }
#else
            if (classes[i] == 0) memcpy(d, src, c->chunk_size);
            else for (size_t k = 0; k < c->chunk_size; k += 8) { uint64_t r = splitmix(&prng); memcpy(d + k, &r, 8); }
#endif
        }
        return;
    }
    if (pool) /* MSG > 64: random-class data = windows of the urandom pool at random aligned offsets */
        for (size_t i = 0; i < c->number_measurements; i++)
            memcpy(input_data + i * c->chunk_size, pool + 64 * (splitmix(&prng) % ((POOL - c->chunk_size) / 64)), c->chunk_size);
    else
        randombytes(input_data, c->number_measurements * c->chunk_size);
    for (size_t i = 0; i < c->number_measurements; i++) {
        classes[i] = TEST == 6 ? (uint8_t)BATCH_CLASS : randombit();
        if (classes[i] == 0) {
            const unsigned char *src = TEST == 0 ? fixed_key : TEST == 4 || TEST == 6 ? zero : fixed_pt;
            memcpy(input_data + i * c->chunk_size, src, c->chunk_size);
        }
    }
}

static double tsafe(ttest_ctx_t *t) { /* 0 when a class is empty (blocked design) */
    if (t->n[0] < 2 || t->n[1] < 2) return 0.0;
    double v = t_compute(t);
    return isfinite(v) ? v : 0.0;
}

static long own_freq_khz(void) {
    char p[96];
    long f = -1;
    snprintf(p, sizeof p, "/sys/devices/system/cpu/cpu%d/cpufreq/scaling_cur_freq", sched_getcpu());
    FILE *fp = fopen(p, "r");
    if (fp) { if (fscanf(fp, "%ld", &f) != 1) f = -1; fclose(fp); }
    return f;
}

int main(int argc, char **argv) {
    if (!kat()) { puts("kat=fail"); return 1; }
    printf("kat=pass\n");
    if (argc < 5) { fprintf(stderr, "usage: %s TEST BUDGET SEED OUTPREFIX [PARAM]\n", argv[0]); return 2; }
    const char *names[] = {"key", "pt", "", "null", "ptz", "cal", "blk", "memcpy"};
    TEST = -1;
    for (int i = 0; i < 8; i++) if (*names[i] && !strcmp(argv[1], names[i])) TEST = i;
    if (TEST < 0) return 2;
    if (argc > 5 && !strcmp(argv[5], "uniform")) PREP_UNIFORM = 1;
    else if (argc > 5) K_CAL = (unsigned)atoi(argv[5]);
    double budget = atof(argv[2]);
    uint64_t seed = strtoull(argv[3], 0, 10), s = seed;
    fill(fixed_key, 16, &s); fill(fixed_pt, MSG, &s); fill(pub_iv, 12, &s); fill(pub_pt, MSG, &s);
    uint64_t bs = seed ^ 0xb10c;
    randombytes((uint8_t *)&prng, sizeof prng);
    if (MSG > 64 && TEST != 0 && !PREP_UNIFORM) {
        pool = malloc(POOL);
        randombytes(pool, POOL);
        randombytes((uint8_t *)&prng, sizeof prng);
    }
    int chunk_batches = TEST == 6 ? 1 : CHUNK_B; /* histogram chunk: 1 batch (blocked) or 10 batches (~1M) */
    dudect_config_t cfg = {.chunk_size = TEST == 0 ? 16 : TEST == 6 ? 16 + MSG : MSG, .number_measurements = BATCH};
    dudect_ctx_t ctx;
    dudect_init(&ctx, &cfg);
    char path[512];
    snprintf(path, sizeof path, "%s.hist", argv[4]);
    FILE *H = fopen(path, "wb");
    snprintf(path, sizeof path, "%s.json", argv[4]);
    FILE *J = fopen(path, "w");
    if (!H || !J) { perror("output"); return 3; }
    uint32_t *hist = calloc(2 * (size_t)HMAX, sizeof(uint32_t));
    double ov_n[2] = {0}, ov_s[2] = {0}, ov_ss[2] = {0};
    fprintf(J, "{\"test\":\"%s\",\"budget\":%.0f,\"seed\":%llu,\"param\":%u,\"prep_uniform\":%d,\"hmax\":%d,\"batch\":%d,"
               "\"chunk_batches\":%d,\"msg_bytes\":%d,\"batch_size\":%d,\"cpu_start\":%d,\"freq_khz_start\":%ld,\"ia32cap\":\"%s\",\"chunks\":[\n",
            argv[1], budget, (unsigned long long)seed, K_CAL, PREP_UNIFORM, HMAX, BATCH, chunk_batches, MSG, BATCH, sched_getcpu(),
            own_freq_khz(), getenv("OPENSSL_ia32cap") ? getenv("OPENSSL_ia32cap") : "");
    struct timespec a, b;
    clock_gettime(CLOCK_MONOTONIC, &a);
    double n = 0;
    int batch_no = 0, in_chunk = 0, chunk_no = 0;
    while (n < budget) {
        BATCH_CLASS = (int)(splitmix(&bs) & 1);
        int first = ctx.percentiles[DUDECT_NUMBER_PERCENTILES - 1] == 0;
        dudect_main(&ctx);
        batch_no++;
        if (first) continue; /* warm-up batch: discarded by dudect, discarded here too */
        for (size_t i = 10; i < BATCH - 1; i++) { /* exactly the samples update_statistics() pushed */
            int64_t d = ctx.exec_times[i];
            if (d < 0) continue;
            int c = ctx.classes[i];
            n += 1;
            if (d < HMAX) hist[(size_t)c * HMAX + d]++;
            else { ov_n[c]++; ov_s[c] += (double)d; ov_ss[c] += (double)d * (double)d; }
        }
        if (++in_chunk == chunk_batches || n >= budget) {
            int32_t hdr[4] = {chunk_no, in_chunk, TEST == 6 ? BATCH_CLASS : -1, HMAX};
            fwrite(hdr, sizeof hdr, 1, H);
            fwrite(hist, sizeof(uint32_t), 2 * (size_t)HMAX, H);
            double ov[6] = {ov_n[0], ov_s[0], ov_ss[0], ov_n[1], ov_s[1], ov_ss[1]};
            fwrite(ov, sizeof ov, 1, H);
            memset(hist, 0, 2 * (size_t)HMAX * sizeof(uint32_t));
            memset(ov_n, 0, sizeof ov_n); memset(ov_s, 0, sizeof ov_s); memset(ov_ss, 0, sizeof ov_ss);
            ttest_ctx_t *t = max_test(&ctx);
            int mi = 0;
            for (int i = 0; i < DUDECT_TESTS; i++) if (ctx.ttest_ctxs[i] == t) mi = i;
            clock_gettime(CLOCK_MONOTONIC, &b);
            fprintf(J, "%s{\"chunk\":%d,\"batches\":%d,\"class\":%d,\"n\":%.0f,\"max_t\":%.4f,\"max_idx\":%d,"
                       "\"raw_t\":%.4f,\"freq_khz\":%ld,\"cpu\":%d,\"sec\":%.3f}\n",
                    chunk_no ? "," : "", chunk_no, in_chunk, hdr[2], n, fabs(tsafe(t)), mi,
                    fabs(tsafe(ctx.ttest_ctxs[0])), own_freq_khz(), sched_getcpu(),
                    (b.tv_sec - a.tv_sec) + 1e-9 * (b.tv_nsec - a.tv_nsec));
            fflush(J);
            chunk_no++; in_chunk = 0;
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &b);
    struct rusage ru;
    getrusage(RUSAGE_SELF, &ru);
    fprintf(J, "],\"percentiles\":[");
    for (int i = 0; i < DUDECT_NUMBER_PERCENTILES; i++) fprintf(J, "%s%lld", i ? "," : "", (long long)ctx.percentiles[i]);
    fprintf(J, "],\"t_all\":[");
    for (int i = 0; i < DUDECT_TESTS; i++) {
        ttest_ctx_t *t = ctx.ttest_ctxs[i];
        fprintf(J, "%s[%.0f,%.0f,%.6f]", i ? "," : "", t->n[0], t->n[1], tsafe(t));
    }
    fprintf(J, "],\"measurements\":%.0f,\"batches\":%d,\"seconds\":%.3f,\"cpu_end\":%d,\"freq_khz_end\":%ld,"
               "\"nvcsw\":%ld,\"nivcsw\":%ld}\n",
            n, batch_no, (b.tv_sec - a.tv_sec) + 1e-9 * (b.tv_nsec - a.tv_nsec), sched_getcpu(), own_freq_khz(),
            ru.ru_nvcsw, ru.ru_nivcsw);
    fclose(J); fclose(H);
    dudect_free(&ctx);
    printf("measurements=%.0f\nDUDECT_DONE\n", n);
    return 0;
}
