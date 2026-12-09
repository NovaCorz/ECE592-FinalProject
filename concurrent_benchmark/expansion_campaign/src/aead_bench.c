/* Fixed-work AES-128-GCM service with interchangeable established implementations (expansion campaign, Exp C).
 *   ossl        OpenSSL EVP, default dispatch (AES-NI + AVX "stitched" GCM on Kaby/Coffee Lake)
 *   ossl_noavx  same code; the worker clears only the AVX capability bit (OPENSSL_ia32cap) -> AES-NI CTR + PCLMUL GHASH
 *   ipp         Intel Cryptography Primitives Library (IPP-Crypto) 2025.3, static; CPU dispatch reported below
 *   bssl_ni     BearSSL 0.6 br_aes_x86ni_ctr + br_ghash_pclmul (AES-NI)
 *   bssl_ct64   BearSSL 0.6 br_aes_ct64_ctr + br_ghash_ctmul64 (constant-time bitsliced software, no AES-NI)
 * Work: MiB of plaintext split into messages of REQ bytes (one GCM encryption + 16-byte tag per message, nonce =
 * message index), processed by THREADS POSIX threads (message m -> thread m % THREADS; the caller's affinity set is
 * inherited). Useful work is identical for every (impl, REQ, THREADS) with the same MiB.
 * Correctness: NIST/McGrew-Viega GCM test cases 3 (no AAD) and 4 (AAD) before timing, and an order-independent
 * digest over (message index, tag) that must be identical for every implementation and thread count.
 * usage: aead_bench IMPL MiB REQ THREADS
 */
#include <bearssl.h>
#include <ippcp.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum { OSSL, IPP, BNI, BCT };
static int impl;
static long msgs;
static int req, nthr;
static const unsigned char KEY[16] = {1, 30, 59, 88, 117, 146, 175, 204, 233, 6, 35, 64, 93, 122, 151, 180};

typedef struct {
    int id;
    uint64_t digest;
    int ok;
} job_t;

/* one GCM encryption; st = per-thread state (EVP ctx / IPP state / BearSSL keys) */
typedef struct {
    EVP_CIPHER_CTX *evp;
    IppsAES_GCMState *ipp;
    br_aes_x86ni_ctr_keys kni;
    br_aes_ct64_ctr_keys kct;
    br_gcm_context gc;
} st_t;

static int st_init(st_t *s, const unsigned char *key) {
    memset(s, 0, sizeof *s);
    if (impl == OSSL) {
        s->evp = EVP_CIPHER_CTX_new();
        return s->evp && EVP_EncryptInit_ex(s->evp, EVP_aes_128_gcm(), NULL, key, NULL);
    }
    if (impl == IPP) {
        int sz;
        if (ippsAES_GCMGetSize(&sz) != ippStsNoErr) return 0;
        s->ipp = malloc(sz);
        return ippsAES_GCMInit(key, 16, s->ipp, sz) == ippStsNoErr;
    }
    if (impl == BNI) {
        const br_block_ctr_class *v = br_aes_x86ni_ctr_get_vtable();
        br_ghash gh = br_ghash_pclmul_get();
        if (!v || !gh) return 0; /* refuses to fall back silently */
        br_aes_x86ni_ctr_init(&s->kni, key, 16);
        br_gcm_init(&s->gc, &s->kni.vtable, gh);
        return 1;
    }
    br_aes_ct64_ctr_init(&s->kct, key, 16);
    br_gcm_init(&s->gc, &s->kct.vtable, br_ghash_ctmul64);
    return 1;
}

static int enc(st_t *s, const unsigned char *iv, const unsigned char *aad, int aadl, const unsigned char *in, int n,
               unsigned char *out, unsigned char *tag) {
    if (impl == OSSL) {
        int l;
        return EVP_EncryptInit_ex(s->evp, NULL, NULL, NULL, iv) && (aadl == 0 || EVP_EncryptUpdate(s->evp, NULL, &l, aad, aadl)) &&
               EVP_EncryptUpdate(s->evp, out, &l, in, n) && EVP_EncryptFinal_ex(s->evp, out + l, &l) &&
               EVP_CIPHER_CTX_ctrl(s->evp, EVP_CTRL_AEAD_GET_TAG, 16, tag);
    }
    if (impl == IPP)
        return ippsAES_GCMStart(iv, 12, aad, aadl, s->ipp) == ippStsNoErr && ippsAES_GCMEncrypt(in, out, n, s->ipp) == ippStsNoErr &&
               ippsAES_GCMGetTag(tag, 16, s->ipp) == ippStsNoErr;
    br_gcm_reset(&s->gc, iv, 12);
    if (aadl) br_gcm_aad_inject(&s->gc, aad, aadl);
    br_gcm_flip(&s->gc);
    memcpy(out, in, n);
    br_gcm_run(&s->gc, 1, out, n);
    br_gcm_get_tag(&s->gc, tag);
    return 1;
}

static int hex(const char *s, unsigned char *o) {
    int n = 0;
    for (; s[0] && s[1]; s += 2) sscanf(s, "%2hhx", &o[n++]);
    return n;
}

static int kat(void) {
    unsigned char k[16], iv[12], aad[20], p[64], c[64], t[16], ec[64], et[16];
    st_t s;
    hex("feffe9928665731c6d6a8f9467308308", k);
    hex("cafebabefacedbaddecaf888", iv);
    hex("d9313225f88406e5a55909c5aff5269a86a7a9531534f7da2e4c303d8a318a72"
        "1c3c0c95956809532fcf0e2449a6b525b16aedf5aa0de657ba637b391aafd255", p);
    hex("42831ec2217774244b7221b784d0d49ce3aa212f2c02a4e035c17e2329aca12e"
        "21d514b25466931c7d8f6a5aac84aa051ba30b396a0aac973d58e091473f5985", ec);
    hex("4d5c2af327cd64a62cf35abd2ba6fab4", et); /* test case 3 */
    if (!st_init(&s, k) || !enc(&s, iv, NULL, 0, p, 64, c, t) || memcmp(c, ec, 64) || memcmp(t, et, 16)) return 0;
    hex("feedfacedeadbeeffeedfacedeadbeefabaddad2", aad);
    hex("5bc94fbc3221a5db94fae95ae7121a47", et); /* test case 4: 60-byte plaintext + 20-byte AAD */
    return enc(&s, iv, aad, 20, p, 60, c, t) && !memcmp(c, ec, 60) && !memcmp(t, et, 16);
}

static void *worker(void *arg) {
    job_t *j = arg;
    st_t s;
    unsigned char iv[12] = {0}, tag[16], *in = malloc(req), *out = malloc(req + 16);
    for (int i = 0; i < req; i++) in[i] = (unsigned char)(i * 131 + 7);
    j->ok = st_init(&s, KEY);
    for (long m = j->id; j->ok && m < msgs; m += nthr) {
        memcpy(iv, &m, sizeof m);
        if (!enc(&s, iv, NULL, 0, in, req, out, tag)) { j->ok = 0; break; }
        uint64_t h = 1469598103934665603ULL;
        for (int i = 0; i < 8; i++) h = (h ^ ((uint64_t)m >> (8 * i) & 255)) * 1099511628211ULL;
        for (int i = 0; i < 16; i++) h = (h ^ tag[i]) * 1099511628211ULL;
        j->digest += h; /* order-independent */
    }
    return NULL;
}

int main(int argc, char **argv) {
    static const char *names[] = {"ossl", "ossl_noavx", "ipp", "bssl_ni", "bssl_ct64"};
    static const int map[] = {OSSL, OSSL, IPP, BNI, BCT};
    int which = -1;
    for (int i = 0; argc == 5 && i < 5; i++)
        if (!strcmp(argv[1], names[i])) which = i;
    if (which < 0) {
        fputs("usage: aead_bench {ossl|ossl_noavx|ipp|bssl_ni|bssl_ct64} MiB REQ THREADS\n", stderr);
        return 2;
    }
    impl = map[which];
    long mib = atol(argv[2]);
    req = atoi(argv[3]);
    nthr = atoi(argv[4]);
    if (mib <= 0 || req <= 0 || nthr <= 0 || nthr > 64 || (mib << 20) % req) {
        fputs("bad arguments (MiB*2^20 must be a multiple of REQ)\n", stderr);
        return 2;
    }
    const IppLibraryVersion *v = ippcpGetLibVersion();
    printf("impl=%s openssl=\"%s\" ia32cap=%s ipp=%s/%.4s bearssl_x86ni=%d pclmul=%d\n", argv[1],
           OpenSSL_version(OPENSSL_VERSION), getenv("OPENSSL_ia32cap") ? getenv("OPENSSL_ia32cap") : "(unset)",
           v->Name, v->targetCpu, br_aes_x86ni_ctr_get_vtable() != NULL, br_ghash_pclmul_get() != 0);
    if (!kat()) {
        puts("kat=fail");
        return 1;
    }
    msgs = (mib << 20) / req;
    pthread_t th[64];
    job_t jobs[64];
    struct timespec a, b;
    clock_gettime(CLOCK_MONOTONIC_RAW, &a);
    for (int t = 0; t < nthr; t++) {
        jobs[t] = (job_t){t, 0, 0};
        pthread_create(&th[t], NULL, worker, &jobs[t]);
    }
    uint64_t digest = 0;
    int ok = 1;
    for (int t = 0; t < nthr; t++) {
        pthread_join(th[t], NULL);
        digest += jobs[t].digest;
        ok &= jobs[t].ok;
    }
    clock_gettime(CLOCK_MONOTONIC_RAW, &b);
    if (!ok) {
        puts("enc=fail");
        return 1;
    }
    double s = (b.tv_sec - a.tv_sec) + (b.tv_nsec - a.tv_nsec) * 1e-9;
    printf("kat=pass impl=%s mib=%ld req=%d threads=%d msgs=%ld seconds=%.6f gbps=%.4f digest=%016llx\n", argv[1], mib,
           req, nthr, msgs, s, mib / 1024.0 * 8 / s, (unsigned long long)digest);
    return 0;
}
