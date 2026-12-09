/* Fixed-work AEAD service benchmark over OpenSSL EVP (extended experiment).
 * Copy of ../../src/aes_bench.c generalized to two AEAD algorithms:
 *   gcm    = AES-128-GCM (path chosen by OpenSSL dispatch; steered only via OPENSSL_ia32cap)
 *   chacha = ChaCha20-Poly1305 (RFC 8439)
 * Correctness: known-answer test before timing (GCM: McGrew-Viega test case 3; ChaCha20-Poly1305: RFC 8439
 * section 2.8.2, cross-checked against the Python 'cryptography' package), plus an FNV digest of all tags that
 * must be identical across dispatch paths of the same algorithm.
 * usage: crypto_bench {gcm|chacha} MiB [chunk_bytes]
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

static int aead(const EVP_CIPHER *ci, const unsigned char *k, const unsigned char *iv, int ivl,
                const unsigned char *aad, int aadl, const unsigned char *in, int n, unsigned char *out,
                unsigned char *tag) {
    EVP_CIPHER_CTX *c = EVP_CIPHER_CTX_new();
    int l, ok = c && EVP_EncryptInit_ex(c, ci, NULL, NULL, NULL) &&
                EVP_CIPHER_CTX_ctrl(c, EVP_CTRL_AEAD_SET_IVLEN, ivl, NULL) &&
                EVP_EncryptInit_ex(c, NULL, NULL, k, iv) &&
                (aadl == 0 || EVP_EncryptUpdate(c, NULL, &l, aad, aadl)) && EVP_EncryptUpdate(c, out, &l, in, n) &&
                EVP_EncryptFinal_ex(c, out + l, &l) && EVP_CIPHER_CTX_ctrl(c, EVP_CTRL_AEAD_GET_TAG, 16, tag);
    EVP_CIPHER_CTX_free(c);
    return ok;
}

static int kat(int chacha) {
    unsigned char k[32], iv[12], aad[12], p[128], c[128], t[16], ec[128], et[16];
    if (!chacha) {
        hex("feffe9928665731c6d6a8f9467308308", k);
        hex("cafebabefacedbaddecaf888", iv);
        hex("d9313225f88406e5a55909c5aff5269a86a7a9531534f7da2e4c303d8a318a72"
            "1c3c0c95956809532fcf0e2449a6b525b16aedf5aa0de657ba637b391aafd255", p);
        hex("42831ec2217774244b7221b784d0d49ce3aa212f2c02a4e035c17e2329aca12e"
            "21d514b25466931c7d8f6a5aac84aa051ba30b396a0aac973d58e091473f5985", ec);
        hex("4d5c2af327cd64a62cf35abd2ba6fab4", et);
        return aead(EVP_aes_128_gcm(), k, iv, 12, NULL, 0, p, 64, c, t) && !memcmp(c, ec, 64) && !memcmp(t, et, 16);
    }
    for (int i = 0; i < 32; i++) k[i] = (unsigned char)(0x80 + i);
    hex("070000004041424344454647", iv);
    hex("50515253c0c1c2c3c4c5c6c7", aad);
    const char *pt = "Ladies and Gentlemen of the class of '99: If I could offer you only one tip for the future, "
                     "sunscreen would be it.";
    hex("d31a8d34648e60db7b86afbc53ef7ec2a4aded51296e08fea9e2b5a736ee62d63dbea45e8ca9671282fafb69da92728b"
        "1a71de0a9e060b2905d6a5b67ecd3b3692ddbd7f2d778b8c9803aee328091b58fab324e4fad675945585808b4831d7bc"
        "3ff4def08e4b7a9de576d26586cec64b6116", ec);
    hex("1ae10b594f09e26a7e902ecbd0600691", et);
    return aead(EVP_chacha20_poly1305(), k, iv, 12, aad, 12, (const unsigned char *)pt, 114, c, t) &&
           !memcmp(c, ec, 114) && !memcmp(t, et, 16);
}

int main(int argc, char **argv) {
    if (argc < 3 || (strcmp(argv[1], "gcm") && strcmp(argv[1], "chacha"))) {
        fputs("usage: crypto_bench {gcm|chacha} MiB [chunk_bytes]\n", stderr);
        return 2;
    }
    int chacha = !strcmp(argv[1], "chacha");
    if (!kat(chacha)) {
        puts("kat=fail");
        return 1;
    }
    long mib = atol(argv[2]);
    int chunk = argc > 3 ? atoi(argv[3]) : 16384; /* one TLS-record-sized message per AEAD invocation */
    const EVP_CIPHER *ci = chacha ? EVP_chacha20_poly1305() : EVP_aes_128_gcm();
    unsigned char k[32], iv[12] = {0}, *in = malloc(chunk), *out = malloc(chunk + 16), tag[16];
    for (int i = 0; i < 32; i++) k[i] = (unsigned char)(i * 29 + 1);
    for (int i = 0; i < chunk; i++) in[i] = (unsigned char)(i * 131 + 7);
    uint64_t digest = 1469598103934665603ULL; /* FNV-1a over tags */
    long msgs = mib * (1L << 20) / chunk;
    struct timespec a, b;
    clock_gettime(CLOCK_MONOTONIC_RAW, &a);
    for (long m = 0; m < msgs; m++) {
        memcpy(iv, &m, sizeof m); /* unique nonce per message */
        if (!aead(ci, k, iv, 12, NULL, 0, in, chunk, out, tag)) { puts("enc=fail"); return 1; }
        for (int i = 0; i < 16; i++) digest = (digest ^ tag[i]) * 1099511628211ULL;
    }
    clock_gettime(CLOCK_MONOTONIC_RAW, &b);
    double s = (b.tv_sec - a.tv_sec) + (b.tv_nsec - a.tv_nsec) * 1e-9;
    printf("kat=pass alg=%s mib=%ld chunk=%d seconds=%.6f gbps=%.4f digest=%016llx\n", argv[1], mib, chunk, s,
           mib / 1024.0 * 8 / s, (unsigned long long)digest);
    return 0;
}
