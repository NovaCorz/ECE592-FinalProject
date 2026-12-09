/* Fixed-work AES-128-GCM benchmark over OpenSSL EVP.
 * The implementation path (VAES/AVX-512, AES-NI, vpaes) is chosen by OpenSSL's
 * capability dispatch, steered only through the documented OPENSSL_ia32cap
 * environment variable. Correctness: NIST GCM known-answer test (McGrew-Viega
 * test case 3) before timing, plus a digest of all outputs that must be identical
 * across implementations (cross-implementation equivalence).
 * usage: aes_bench MiB_to_encrypt
 */
#include <openssl/evp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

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

int main(int argc, char **argv) {
    unsigned char k[16], iv[12], p[64], c[64], t[16], ec[64], et[16];
    hex("feffe9928665731c6d6a8f9467308308", k);
    hex("cafebabefacedbaddecaf888", iv);
    hex("d9313225f88406e5a55909c5aff5269a86a7a9531534f7da2e4c303d8a318a72"
        "1c3c0c95956809532fcf0e2449a6b525b16aedf5aa0de657ba637b391aafd255", p);
    hex("42831ec2217774244b7221b784d0d49ce3aa212f2c02a4e035c17e2329aca12e"
        "21d514b25466931c7d8f6a5aac84aa051ba30b396a0aac973d58e091473f5985", ec);
    hex("4d5c2af327cd64a62cf35abd2ba6fab4", et);
    if (!gcm(k, iv, 12, p, 64, c, t) || memcmp(c, ec, 64) || memcmp(t, et, 16)) {
        puts("kat=fail");
        return 1;
    }
    long mib = argc > 1 ? atol(argv[1]) : 1024;
    const int chunk = 16384; /* one TLS-record-sized message per GCM invocation */
    unsigned char *in = malloc(chunk), *out = malloc(chunk + 16), tag[16];
    for (int i = 0; i < chunk; i++) in[i] = (unsigned char)(i * 131 + 7);
    uint64_t digest = 1469598103934665603ULL; /* FNV-1a over tags */
    long msgs = mib * (1L << 20) / chunk;
    struct timespec a, b;
    clock_gettime(CLOCK_MONOTONIC_RAW, &a);
    for (long m = 0; m < msgs; m++) {
        memcpy(iv, &m, sizeof m); /* unique nonce per message */
        if (!gcm(k, iv, 12, in, chunk, out, tag)) { puts("enc=fail"); return 1; }
        for (int i = 0; i < 16; i++) digest = (digest ^ tag[i]) * 1099511628211ULL;
    }
    clock_gettime(CLOCK_MONOTONIC_RAW, &b);
    double s = (b.tv_sec - a.tv_sec) + (b.tv_nsec - a.tv_nsec) * 1e-9;
    printf("kat=pass mib=%ld seconds=%.6f gbps=%.4f digest=%016llx\n", mib, s, mib / 1024.0 * 8 / s,
           (unsigned long long)digest);
    return 0;
}
