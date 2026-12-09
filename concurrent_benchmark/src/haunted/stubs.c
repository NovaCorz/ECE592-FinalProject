/* Link-only stubs for the freestanding 32-bit analysis build. Never executed by the analysis, whose
 * entry points (harness.c) only call protected_siteK and touch the tables/probe/secret arrays. */
#include <stddef.h>
#include <stdint.h>
int errno;
struct FILE { int x; };
struct FILE *stderr;
int printf(const char *f, ...) { (void)f; return 0; }
int fprintf(struct FILE *s, const char *f, ...) { (void)s; (void)f; return 0; }
int fputs(const char *a, struct FILE *s) { (void)a; (void)s; return 0; }
void perror(const char *a) { (void)a; }
unsigned long long strtoull(const char *a, char **e, int b) { (void)a; (void)e; (void)b; return 0; }
void exit(int c) { (void)c; for (;;) {} }
void *malloc(size_t n) { (void)n; return 0; }
void free(void *p) { (void)p; }
int strcmp(const char *a, const char *b) { while (*a && *a == *b) { a++; b++; } return (unsigned char)*a - (unsigned char)*b; }
void *memset(void *d, int c, size_t n) { unsigned char *p = d; while (n--) *p++ = (unsigned char)c; return d; }
void *memcpy(void *d, const void *s, size_t n) { unsigned char *p = d; const unsigned char *q = s; while (n--) *p++ = *q++; return d; }
struct timespec;
int clock_gettime(int c, struct timespec *t) { (void)c; (void)t; return 0; }
uint64_t __udivdi3(uint64_t a, uint64_t b) { uint64_t q = 0; while (a >= b) { a -= b; q++; } return q; }
uint64_t __umoddi3(uint64_t a, uint64_t b) { while (a >= b) a -= b; return a; }
int main(int, char **);
void _start(void) { main(0, 0); for (;;) {} }
