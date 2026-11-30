// Cross-layer benchmark: request handler = Spectre-v1-style gadget sites + AES-128 + worker placement.
// NOT an exploit. It measures the cost of defensive choices on in-bounds data only.
#define _GNU_SOURCE
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sched.h>
#include <pthread.h>
#include <immintrin.h>

#ifndef MIT_A
#define MIT_A 1
#endif
#ifndef MIT_B
#define MIT_B 1
#endif
#ifndef MIT_C
#define MIT_C 1
#endif
#ifndef MIT_D
#define MIT_D 1
#endif
// AES_IMPL: 0 table S-box (NOT constant-time), 1 CT software (scan all 256 entries),
//           2 CT software (GF(2^8) arithmetic), 3 AES-NI one block at a time, 4 AES-NI 4-way interleaved
#ifndef AES_IMPL
#define AES_IMPL 1
#endif

/* ---------------- Layer 1: Spectre-v1 style gadget sites ---------------- */
static uint8_t arrA[4096], arrB[2048], arrC[256], arrD[64];
static uint8_t tbl[256 * 64];
volatile uint32_t sink;

static inline size_t idx_nospec(size_t idx, size_t size) {
  size_t mask;   // mask = (idx < size) ? ~0 : 0, computed without a branch
  __asm__ volatile("cmp %2, %1\n\tsbb %0, %0" : "=r"(mask) : "r"(idx), "r"(size) : "cc");
  return idx & mask;
}
#define GADGET(S, ARR, SIZE, MIT)                                         \
  __attribute__((noinline)) uint8_t site_##S(size_t x) {                  \
    if (x < (SIZE)) {                                                     \
      if ((MIT) == 1) _mm_lfence();                                       \
      size_t i = ((MIT) == 2) ? idx_nospec(x, (SIZE)) : x;                \
      return tbl[(size_t)ARR[i] * 64];                                    \
    }                                                                     \
    return 0;                                                             \
  }
GADGET(A, arrA, 4096, MIT_A)
GADGET(B, arrB, 2048, MIT_B)
GADGET(C, arrC, 256,  MIT_C)
GADGET(D, arrD, 64,   MIT_D)

/* ---------------- Layer 2: AES-128 implementations ---------------- */
static uint8_t SBOX[256];
static inline uint8_t xtime(uint8_t x) { return (uint8_t)((x << 1) ^ (0x1b & (uint8_t)(0 - (x >> 7)))); }
static inline uint8_t gmul(uint8_t a, uint8_t b) {
  uint8_t p = 0;
  for (int i = 0; i < 8; i++) { p ^= (uint8_t)(a & (uint8_t)(0 - (b & 1))); a = xtime(a); b >>= 1; }
  return p;
}
static inline uint8_t rotl8(uint8_t x, int n) { return (uint8_t)((x << n) | (x >> (8 - n))); }
static uint8_t sbox_arith(uint8_t x) {            // S(x) = affine(x^254), branch-free and table-free
  uint8_t y = x, r = 1;
  for (int i = 0; i < 7; i++) { y = gmul(y, y); r = gmul(r, y); }
  return (uint8_t)(r ^ rotl8(r, 1) ^ rotl8(r, 2) ^ rotl8(r, 3) ^ rotl8(r, 4) ^ 0x63);
}
static inline uint8_t sbox_scan(uint8_t x) {      // touches all 256 entries, selects with a mask
  uint8_t r = 0;
  for (unsigned i = 0; i < 256; i++) { unsigned d = i ^ x; uint8_t m = (uint8_t)(((d - 1u) >> 8) & 0xff); r |= (uint8_t)(SBOX[i] & m); }
  return r;
}
#if AES_IMPL == 0
#define SUB(x) (SBOX[(x)])
#elif AES_IMPL == 1
#define SUB(x) sbox_scan(x)
#else
#define SUB(x) sbox_arith(x)
#endif

#if AES_IMPL <= 2
typedef struct { uint8_t rk[176]; } Key;
static void key_setup(Key *k, const uint8_t key[16]) {
  memcpy(k->rk, key, 16); uint8_t rcon = 1;
  for (int i = 16; i < 176; i += 4) {
    uint8_t t[4] = {k->rk[i - 4], k->rk[i - 3], k->rk[i - 2], k->rk[i - 1]};
    if ((i & 15) == 0) { uint8_t t0 = t[0]; t[0] = SUB(t[1]) ^ rcon; t[1] = SUB(t[2]); t[2] = SUB(t[3]); t[3] = SUB(t0); rcon = xtime(rcon); }
    for (int j = 0; j < 4; j++) k->rk[i + j] = k->rk[i - 16 + j] ^ t[j];
  }
}
static void sw_encrypt(const Key *k, const uint8_t in[16], uint8_t out[16]) {
  uint8_t s[16], t[16];
  for (int i = 0; i < 16; i++) s[i] = in[i] ^ k->rk[i];
  for (int r = 1; r <= 10; r++) {
    for (int i = 0; i < 16; i++) s[i] = SUB(s[i]);
    for (int c = 0; c < 4; c++) for (int row = 0; row < 4; row++) t[row + 4 * c] = s[row + 4 * ((c + row) & 3)];
    if (r < 10) {
      for (int c = 0; c < 4; c++) {
        uint8_t a0 = t[4 * c], a1 = t[4 * c + 1], a2 = t[4 * c + 2], a3 = t[4 * c + 3], x = a0 ^ a1 ^ a2 ^ a3;
        s[4 * c] = a0 ^ x ^ xtime(a0 ^ a1); s[4 * c + 1] = a1 ^ x ^ xtime(a1 ^ a2);
        s[4 * c + 2] = a2 ^ x ^ xtime(a2 ^ a3); s[4 * c + 3] = a3 ^ x ^ xtime(a3 ^ a0);
      }
    } else memcpy(s, t, 16);
    for (int i = 0; i < 16; i++) s[i] ^= k->rk[16 * r + i];
  }
  memcpy(out, s, 16);
}
static inline void enc4(const Key *k, const uint8_t *in, uint8_t *out) { for (int j = 0; j < 4; j++) sw_encrypt(k, in + 16 * j, out + 16 * j); }
#else
#include <wmmintrin.h>
typedef struct { __m128i rk[11]; } Key;
static inline __m128i ni_step(__m128i k, __m128i gen) {
  gen = _mm_shuffle_epi32(gen, _MM_SHUFFLE(3, 3, 3, 3));
  k = _mm_xor_si128(k, _mm_slli_si128(k, 4)); k = _mm_xor_si128(k, _mm_slli_si128(k, 4)); k = _mm_xor_si128(k, _mm_slli_si128(k, 4));
  return _mm_xor_si128(k, gen);
}
#define EXP(i, rc) k->rk[i] = ni_step(k->rk[i - 1], _mm_aeskeygenassist_si128(k->rk[i - 1], rc))
static void key_setup(Key *k, const uint8_t key[16]) {
  k->rk[0] = _mm_loadu_si128((const __m128i *)key);
  EXP(1, 0x01); EXP(2, 0x02); EXP(3, 0x04); EXP(4, 0x08); EXP(5, 0x10); EXP(6, 0x20); EXP(7, 0x40); EXP(8, 0x80); EXP(9, 0x1b); EXP(10, 0x36);
}
#if AES_IMPL == 3
static __attribute__((noinline)) void ni_block(const Key *k, const uint8_t *in, uint8_t *out) {
  __m128i b = _mm_xor_si128(_mm_loadu_si128((const __m128i *)in), k->rk[0]);
  for (int r = 1; r < 10; r++) b = _mm_aesenc_si128(b, k->rk[r]);
  _mm_storeu_si128((__m128i *)out, _mm_aesenclast_si128(b, k->rk[10]));
}
static inline void enc4(const Key *k, const uint8_t *in, uint8_t *out) { for (int j = 0; j < 4; j++) ni_block(k, in + 16 * j, out + 16 * j); }
#else
static inline void enc4(const Key *k, const uint8_t *in, uint8_t *out) {
  __m128i b0 = _mm_xor_si128(_mm_loadu_si128((const __m128i *)in), k->rk[0]);
  __m128i b1 = _mm_xor_si128(_mm_loadu_si128((const __m128i *)(in + 16)), k->rk[0]);
  __m128i b2 = _mm_xor_si128(_mm_loadu_si128((const __m128i *)(in + 32)), k->rk[0]);
  __m128i b3 = _mm_xor_si128(_mm_loadu_si128((const __m128i *)(in + 48)), k->rk[0]);
  for (int r = 1; r < 10; r++) {
    b0 = _mm_aesenc_si128(b0, k->rk[r]); b1 = _mm_aesenc_si128(b1, k->rk[r]);
    b2 = _mm_aesenc_si128(b2, k->rk[r]); b3 = _mm_aesenc_si128(b3, k->rk[r]);
  }
  _mm_storeu_si128((__m128i *)out, _mm_aesenclast_si128(b0, k->rk[10]));
  _mm_storeu_si128((__m128i *)(out + 16), _mm_aesenclast_si128(b1, k->rk[10]));
  _mm_storeu_si128((__m128i *)(out + 32), _mm_aesenclast_si128(b2, k->rk[10]));
  _mm_storeu_si128((__m128i *)(out + 48), _mm_aesenclast_si128(b3, k->rk[10]));
}
#endif
#endif

/* ---------------- Layer 3: worker placement + co-tenant ---------------- */
typedef struct { int cpu; long reqs; const Key *key; uint64_t seed; double t0, t1; int ran_on; uint32_t acc; } Worker;
static pthread_barrier_t bar;
static volatile int stop_flag;
static double nowd(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC_RAW, &t); return t.tv_sec * 1e9 + t.tv_nsec; }
static void pin(int cpu) {
  const char *tc = getenv("XBENCH_TEST_CPU"); if (tc) cpu = atoi(tc);   // TEST ONLY: pipeline dry-runs on 1-CPU machines
  cpu_set_t s; CPU_ZERO(&s); CPU_SET(cpu, &s);
  if (pthread_setaffinity_np(pthread_self(), sizeof s, &s)) { fprintf(stderr, "ERROR affinity cpu%d\n", cpu); exit(3); }
}
static void *worker(void *arg) {
  Worker *w = (Worker *)arg; pin(w->cpu);
  uint64_t s = w->seed; uint32_t acc = 0;
  uint8_t in[64] __attribute__((aligned(16))), out[64] __attribute__((aligned(16)));
  pthread_barrier_wait(&bar);
  w->t0 = nowd();
  for (long r = 0; r < w->reqs; r++) {
    s ^= s << 13; s ^= s >> 7; s ^= s << 17; size_t x = (size_t)s; uint32_t v = 0;
    for (int k = 0; k < 8; k++) v += site_A((x + k * 977) & 4095);          // hot, attacker-influenced
    v += site_B((x >> 12) & 2047);                                           // cold
    for (int k = 0; k < 2; k++) v += site_C(((x >> 20) + k) & 255);
    for (int k = 0; k < 4; k++) v += site_D((x + k) & 63);                   // hot, NOT attacker-influenced
    for (int j = 0; j < 4; j++) { uint64_t a = s + j, b = v; memcpy(in + 16 * j, &a, 8); memcpy(in + 16 * j + 8, &b, 8); }
    enc4(w->key, in, out);                                                   // plaintext depends on gadget results
    uint32_t t; memcpy(&t, out, 4); acc ^= t;
  }
  w->t1 = nowd(); w->ran_on = sched_getcpu(); w->acc = acc;
  return NULL;
}
static void *cotenant(void *arg) {                 // stand-in for an untrusted neighbour: ALU + cache pressure
  pin(*(int *)arg);
  static uint8_t buf[1 << 18]; uint64_t x = 1;
  while (!stop_flag) for (int k = 0; k < 1000; k++) { x = x * 6364136223846793005ull + 1442695040888963407ull; buf[(x >> 40) & ((1 << 18) - 1)] ^= (uint8_t)x; }
  sink = (uint32_t)x; return NULL;
}
static double run_once(const int *cpus, int nw, long total, const Key *key, uint32_t *acc, int *ran) {
  pthread_t th[4]; Worker w[4]; long per = total / nw; if (per < 1) per = 1;
  pthread_barrier_init(&bar, NULL, nw);
  for (int i = 0; i < nw; i++) { w[i] = (Worker){.cpu = cpus[i], .reqs = per, .key = key, .seed = 88172645463325252ull + 7919ull * i}; pthread_create(&th[i], NULL, worker, &w[i]); }
  double t0 = 1e30, t1 = 0;
  for (int i = 0; i < nw; i++) { pthread_join(th[i], NULL); if (w[i].t0 < t0) t0 = w[i].t0; if (w[i].t1 > t1) t1 = w[i].t1; *acc ^= w[i].acc; ran[i] = w[i].ran_on; }
  pthread_barrier_destroy(&bar);
  return (t1 - t0) / (double)(per * nw);          // wall-clock ns per request
}

static int cmpd(const void *a, const void *b) { double x = *(const double *)a, y = *(const double *)b; return (x > y) - (x < y); }
static const uint8_t KEYB[16] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15};

static int selftest(void) {                        // FIPS-197 Appendix C.1 + block-position independence
  static const uint8_t pt[16] = {0x00, 0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88, 0x99, 0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff};
  static const uint8_t ct[16] = {0x69, 0xc4, 0xe0, 0xd8, 0x6a, 0x7b, 0x04, 0x30, 0xd8, 0xcd, 0xb7, 0x80, 0x70, 0xb4, 0xc5, 0x5a};
  Key k; key_setup(&k, KEYB);
  uint8_t in1[64] __attribute__((aligned(16))), in2[64] __attribute__((aligned(16))), o1[64] __attribute__((aligned(16))), o2[64] __attribute__((aligned(16)));
  for (int j = 0; j < 4; j++) { memcpy(in1 + 16 * j, pt, 16); in1[16 * j + 15] ^= (uint8_t)(j * 0x35); }
  for (int j = 0; j < 4; j++) memcpy(in2 + 16 * j, in1 + 16 * (3 - j), 16);
  enc4(&k, in1, o1); enc4(&k, in2, o2);
  int ok = !memcmp(o1, ct, 16);
  for (int j = 0; j < 4; j++) ok &= !memcmp(o1 + 16 * j, o2 + 16 * (3 - j), 16);
  ok &= memcmp(o1, o1 + 16, 16) != 0;
  printf("aes_impl=%d kat=%s\n", AES_IMPL, ok ? "PASS" : "FAIL");
  return ok ? 0 : 1;
}

int main(int argc, char **argv) {
  int cpus[4], nw = 0, cot = -1, reps = 15, st = 0;
  for (int i = 1; i < argc; i++) {
    if (!strcmp(argv[i], "--selftest")) st = 1;
    else if (!strcmp(argv[i], "--workers") && i + 1 < argc) { char *s = strdup(argv[++i]); for (char *t = strtok(s, ","); t && nw < 4; t = strtok(NULL, ",")) cpus[nw++] = atoi(t); }
    else if (!strcmp(argv[i], "--cotenant") && i + 1 < argc) cot = atoi(argv[++i]);
    else if (!strcmp(argv[i], "--reps") && i + 1 < argc) reps = atoi(argv[++i]);
  }
  if (reps > 64) reps = 64;
  if (reps < 1) reps = 1;
  for (int i = 0; i < 256; i++) SBOX[i] = sbox_arith((uint8_t)i);
  for (int i = 0; i < 4096; i++) arrA[i] = (uint8_t)(i * 131 + 7);
  for (int i = 0; i < 2048; i++) arrB[i] = (uint8_t)(i * 31 + 3);
  for (int i = 0; i < 256; i++) arrC[i] = (uint8_t)(i * 17 + 1);
  for (int i = 0; i < 64; i++) arrD[i] = (uint8_t)(i * 5 + 9);
  if (st) return selftest();
  if (nw == 0) { fprintf(stderr, "ERROR no workers\n"); return 2; }
  Key key; key_setup(&key, KEYB);
  pthread_t ct; if (cot >= 0) { pthread_create(&ct, NULL, cotenant, &cot); usleep(30000); }
  uint32_t acc = 0; int ran[4] = {0}; long total = 256;
  for (;;) { double t = run_once(cpus, nw, total, &key, &acc, ran) * (double)total; if (t >= 20e6 || total >= 2000000) break; total *= 4; }
  double r[64];
  for (int rep = -2; rep < reps; rep++) { double ns = run_once(cpus, nw, total, &key, &acc, ran); if (rep >= 0) r[rep] = ns; }
  if (cot >= 0) { stop_flag = 1; pthread_join(ct, NULL); }
  sink = acc;
  double v[64], d[64]; memcpy(v, r, reps * sizeof(double)); qsort(v, reps, sizeof(double), cmpd);
  double med = v[reps / 2], mn = v[0];
  for (int i = 0; i < reps; i++) d[i] = r[i] > med ? r[i] - med : med - r[i];
  qsort(d, reps, sizeof(double), cmpd);
  char ws[64] = "", rs[64] = "";
  for (int i = 0; i < nw; i++) { char b[16]; snprintf(b, sizeof b, "%s%d", i ? "," : "", cpus[i]); strcat(ws, b); snprintf(b, sizeof b, "%s%d", i ? "," : "", ran[i]); strcat(rs, b); }
  printf("median_ns=%.2f min_ns=%.2f mad_ns=%.2f reqs=%ld workers=%s cotenant=%d ran_on=%s\n", med, mn, d[reps / 2], total, ws, cot, rs);
  return 0;
}
