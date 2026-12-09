/* Experiment 2: dudect (Reparaz et al., DATE'17) timing-leakage test of the AES-128-GCM paths used by
 * src/aes_bench.c. The measured operation is the benchmark's own gcm() routine (copied verbatim):
 * EVP_CIPHER_CTX_new + init + set IV length + key/IV + update + final + get tag + free.
 * The OpenSSL implementation (AES-NI, vpaes, forbidden T-table) is selected exactly as in the
 * performance experiments, through OPENSSL_ia32cap set by the caller.
 *
 * usage: dudect_gcm key|pt|leaky BUDGET SEED     fixed-vs-random t-test, BUDGET measurements max
 *        dudect_gcm identify                     single-step one gcm() call (ptrace on our own child)
 *                                                and count executed AES/CLMUL/PSHUFB instructions
 * Tests (secret = the varied input; everything else public and fixed):
 *   key   : class 0 = fixed synthetic key, class 1 = uniformly random key; plaintext/IV fixed
 *   pt    : class 0 = fixed synthetic plaintext, class 1 = random plaintext; key/IV fixed
 *   leaky : harness positive control: pt test plus an artificial secret-dependent early-exit loop
 * All keys/plaintexts are synthetic (from SEED or /dev/urandom); no real secrets are involved.
 * Stopping rule (pre-registered, docs/PREREG_EXPERIMENTS_2026-11-28.md): batches of 100k measurements
 * (first batch = warm-up, discarded by dudect); stop when dudect reports leakage (max |t| > 10) or when
 * BUDGET measurements have been accumulated. */
#define _GNU_SOURCE
#include <openssl/evp.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ptrace.h>
#include <sys/user.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include <dlfcn.h>

#define DUDECT_IMPLEMENTATION
#include "dudect.h"

#define MSG 64
#define BATCH 100000
static unsigned char fixed_key[16], fixed_pt[MSG], pub_iv[12], pub_pt[MSG];
static int TEST; /* 0 key, 1 pt, 2 leaky */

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
    else if (TEST == 3) /* null control: identical input preparation, computation ignores the class data */
        gcm(fixed_key, pub_iv, 12, pub_pt, MSG, out, tag);
    else
        gcm(fixed_key, pub_iv, 12, data, MSG, out, tag);
    if (TEST == 2) { /* positive control: secret-dependent amount of work */
        volatile unsigned x = 0;
        for (unsigned i = 0; i < (data[0] & 0x0f) * 8u; i++) x += i;
    }
    return tag[0] ^ out[0];
}

void prepare_inputs(dudect_config_t *c, uint8_t *input_data, uint8_t *classes) {
    randombytes(input_data, c->number_measurements * c->chunk_size);
    for (size_t i = 0; i < c->number_measurements; i++) {
        classes[i] = randombit();
        if (classes[i] == 0)
            memcpy(input_data + i * c->chunk_size, TEST == 0 ? fixed_key : fixed_pt, c->chunk_size);
    }
}

static __attribute__((noinline)) void marker_end(void) { __asm__ volatile("" ::: "memory"); }

/* classify one instruction by opcode map/opcode (legacy, VEX2, VEX3, EVEX encodings) */
static int classify(const unsigned char *b) {
    int i = 0;
    while (i < 14 && ((b[i] >= 0x40 && b[i] <= 0x4f) || b[i] == 0x66 || b[i] == 0xf2 || b[i] == 0xf3 ||
                      b[i] == 0x2e || b[i] == 0x3e || b[i] == 0x26 || b[i] == 0x64 || b[i] == 0x65 ||
                      b[i] == 0x36 || b[i] == 0xf0 || b[i] == 0x67))
        i++;
    int map = 0, op = -1;
    if (b[i] == 0xc4) { map = b[i + 1] & 0x1f; op = b[i + 3]; }
    else if (b[i] == 0xc5) { map = 1; op = b[i + 2]; }
    else if (b[i] == 0x62) { map = b[i + 1] & 0x07; op = b[i + 4]; }
    else if (b[i] == 0x0f) {
        if (b[i + 1] == 0x38) { map = 2; op = b[i + 2]; }
        else if (b[i + 1] == 0x3a) { map = 3; op = b[i + 2]; }
        else { map = 1; op = b[i + 1]; }
    }
    if (map == 2 && op >= 0xdb && op <= 0xdf) return 1; /* aesimc/aesenc/aesenclast/aesdec/aesdeclast */
    if (map == 3 && op == 0xdf) return 1;               /* aeskeygenassist */
    if (map == 3 && op == 0x44) return 2;               /* (v)pclmulqdq */
    if (map == 2 && op == 0x00) return 3;               /* (v)pshufb */
    return 0;
}

static int identify(int len) {
    unsigned char *in = calloc(1, len), *out = malloc(len + 16), tag[16];
    /* exported OpenSSL entry points of the table-based (T-table) AES code */
    const char *names[] = {"AES_encrypt", "AES_set_encrypt_key"};
    unsigned long addr[2], calls[2] = {0};
    for (int i = 0; i < 2; i++) addr[i] = (unsigned long)(uintptr_t)dlsym(RTLD_DEFAULT, names[i]);
    pid_t pid = fork();
    if (pid == 0) {
        gcm(fixed_key, pub_iv, 12, in, len, out, tag); /* warm-up: one-time library init excluded */
        ptrace(PTRACE_TRACEME, 0, 0, 0);
        raise(SIGSTOP);
        gcm(fixed_key, pub_iv, 12, in, len, out, tag);
        marker_end();
        _exit(0);
    }
    int st;
    waitpid(pid, &st, 0);
    unsigned long total = 0, cls[4] = {0}, in_crypto = 0;
    unsigned long lo = 0, hi = 0; /* libcrypto executable mapping */
    char path[64], line[512];
    snprintf(path, sizeof path, "/proc/%d/maps", pid);
    FILE *m = fopen(path, "r");
    while (m && fgets(line, sizeof line, m))
        if (strstr(line, "libcrypto") && strstr(line, " r-xp ")) sscanf(line, "%lx-%lx", &lo, &hi);
    if (m) fclose(m);
    for (;;) {
        struct user_regs_struct r;
        ptrace(PTRACE_GETREGS, pid, 0, &r);
        if (r.rip == (unsigned long)(uintptr_t)&marker_end) break;
        unsigned char b[24];
        for (int w = 0; w < 3; w++) {
            long v = ptrace(PTRACE_PEEKTEXT, pid, (void *)(r.rip + 8 * w), 0);
            memcpy(b + 8 * w, &v, 8);
        }
        total++;
        cls[classify(b)]++;
        for (int i = 0; i < 2; i++) calls[i] += (addr[i] && r.rip == addr[i]);
        if (r.rip >= lo && r.rip < hi) in_crypto++;
        if (ptrace(PTRACE_SINGLESTEP, pid, 0, 0) < 0) break;
        waitpid(pid, &st, 0);
        if (WIFEXITED(st)) break;
    }
    kill(pid, SIGKILL);
    waitpid(pid, &st, 0);
    const char *ia = getenv("OPENSSL_ia32cap");
    const char *verdict = cls[1] ? (calls[0] || calls[1] ? "AES-NI executed AND T-table entry points called"
                                                          : "AES-NI (aesenc family executed), no T-table calls")
                        : calls[0] || calls[1] ? "no AES-NI; T-table AES_encrypt/AES_set_encrypt_key called"
                        : "no AES-NI, no T-table entry calls (consistent with vpaes/bsaes)";
    printf("{\"identify\":true,\"ia32cap\":\"%s\",\"msg_bytes\":%d,\"instructions\":%lu,\"in_libcrypto\":%lu,"
           "\"aes\":%lu,\"clmul\":%lu,\"pshufb\":%lu,\"AES_encrypt_calls\":%lu,"
           "\"AES_set_encrypt_key_calls\":%lu,\"verdict\":\"%s\"}\n",
           ia ? ia : "", len, total, in_crypto, cls[1], cls[2], cls[3], calls[0], calls[1], verdict);
    return 0;
}

int main(int argc, char **argv) {
    if (!kat()) { puts("kat=fail"); return 1; }
    printf("kat=pass\n");
    uint64_t s = argc > 3 ? strtoull(argv[3], 0, 10) : 1;
    fill(fixed_key, 16, &s); fill(fixed_pt, MSG, &s); fill(pub_iv, 12, &s); fill(pub_pt, MSG, &s);
    if (argc > 1 && !strcmp(argv[1], "identify")) return identify(argc > 4 ? atoi(argv[4]) : MSG);
    if (argc < 4) { fprintf(stderr, "usage: %s key|pt|leaky BUDGET SEED | identify\n", argv[0]); return 2; }
    TEST = !strcmp(argv[1], "key") ? 0 : !strcmp(argv[1], "pt") ? 1 : !strcmp(argv[1], "leaky") ? 2
         : !strcmp(argv[1], "null") ? 3 : -1;
    if (TEST < 0) return 2;
    double budget = atof(argv[2]);
    dudect_config_t cfg = {.chunk_size = TEST == 0 ? 16 : MSG, .number_measurements = BATCH};
    dudect_ctx_t ctx;
    dudect_init(&ctx, &cfg);
    struct timespec a, b;
    clock_gettime(CLOCK_MONOTONIC, &a);
    dudect_state_t state = DUDECT_NO_LEAKAGE_EVIDENCE_YET;
    double n = 0, first_cross = -1;
    int nostop = argc > 4 && !strcmp(argv[4], "nostop"); /* post-hoc diagnostic mode: ignore early stop */
    while ((nostop || state == DUDECT_NO_LEAKAGE_EVIDENCE_YET) && n < budget) {
        dudect_state_t st = dudect_main(&ctx);
        if (st == DUDECT_LEAKAGE_FOUND) { state = st; if (first_cross < 0) first_cross = n; }
        n = ctx.ttest_ctxs[0]->n[0] + ctx.ttest_ctxs[0]->n[1];
    }
    clock_gettime(CLOCK_MONOTONIC, &b);
    ttest_ctx_t *t = max_test(&ctx), *raw = ctx.ttest_ctxs[0];
    int max_idx = 0;
    for (int i = 0; i < DUDECT_TESTS; i++) if (ctx.ttest_ctxs[i] == t) max_idx = i;
    double max_t = fabs(t_compute(t)), nt = t->n[0] + t->n[1];
    double sd0 = sqrt(raw->m2[0] / (raw->n[0] - 1)), sd1 = sqrt(raw->m2[1] / (raw->n[1] - 1));
    printf("{\"test\":\"%s\",\"measurements\":%.0f,\"max_t\":%.4f,\"max_t_n\":%.0f,\"max_tau\":%.3e,"
           "\"raw_t\":%.4f,\"leakage_found\":%s,\"mean0\":%.2f,\"sd0\":%.2f,\"mean1\":%.2f,\"sd1\":%.2f,"
           "\"seconds\":%.2f,\"unit\":\"TSC ticks\",\"max_test_index\":%d,\"first_cross_at\":%.0f,"
           "\"second_order_t\":%.4f}\n",
           argv[1], n, max_t, nt, max_t / sqrt(nt), fabs(t_compute(raw)),
           state == DUDECT_LEAKAGE_FOUND ? "true" : "false", raw->mean[0], sd0, raw->mean[1], sd1,
           (b.tv_sec - a.tv_sec) + 1e-9 * (b.tv_nsec - a.tv_nsec), max_idx, first_cross,
           ctx.ttest_ctxs[DUDECT_TESTS - 1]->n[0] > DUDECT_ENOUGH_MEASUREMENTS ? fabs(t_compute(ctx.ttest_ctxs[DUDECT_TESTS - 1])) : -1.0);
    dudect_free(&ctx);
    puts("DUDECT_DONE");
    return 0;
}
