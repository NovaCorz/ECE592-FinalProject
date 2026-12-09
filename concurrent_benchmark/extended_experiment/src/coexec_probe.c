/* Co-execution probe (defensive S3 validation tool, extended experiment).
 * Spins for SECONDS, reading RDTSCP (invariant, cross-core synchronized TSC; IA32_TSC_AUX = Linux cpu number).
 * Every stretch of uninterrupted user-mode execution on one logical CPU is recorded as an interval
 * [start, end] in TSC cycles. A gap longer than GAP cycles (preemption, interrupt, forced idle) or a CPU change
 * closes the interval. Offline analysis intersects the intervals of probes of different trust domains that ran
 * on SMT siblings: any overlap is simultaneous cross-domain execution on one physical core.
 * Same-domain probe pairs on siblings are the positive control (overlap must be observed).
 * It reads nothing but its own TSC and CPU number. usage: coexec_probe SECONDS OUTFILE [GAP_CYCLES]
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <x86intrin.h>

int main(int argc, char **argv) {
    if (argc < 3) {
        fputs("usage: coexec_probe SECONDS OUTFILE [GAP_CYCLES]\n", stderr);
        return 2;
    }
    double secs = atof(argv[1]);
    uint64_t gap = argc > 3 ? strtoull(argv[3], 0, 10) : 2000; /* ~0.5 us at 3.6-4.2 GHz */
    size_t cap = 4u << 20, n = 0;
    uint64_t(*iv)[3] = malloc(cap * sizeof *iv);
    unsigned aux;
    uint64_t t0 = __rdtscp(&aux), start = t0, last = t0, budget;
    unsigned cpu = aux & 0xfff;
    /* run time: TSC rate measured over 100 ms of CLOCK_MONOTONIC_RAW, then SECONDS worth of cycles */
    {
        struct timespec a, b;
        clock_gettime(CLOCK_MONOTONIC_RAW, &a);
        uint64_t c0 = __rdtscp(&aux);
        do clock_gettime(CLOCK_MONOTONIC_RAW, &b); while ((b.tv_sec - a.tv_sec) * 1e9 + (b.tv_nsec - a.tv_nsec) < 1e8);
        uint64_t c1 = __rdtscp(&aux);
        budget = (uint64_t)((c1 - c0) * 10.0 * secs);
        start = last = c1;
        cpu = aux & 0xfff;
        t0 = c0;
    }
    for (;;) {
        uint64_t t = __rdtscp(&aux);
        unsigned c = aux & 0xfff;
        if (t - last > gap || c != cpu) {
            if (n < cap) { iv[n][0] = cpu; iv[n][1] = start; iv[n][2] = last; n++; }
            start = t;
            cpu = c;
        }
        last = t;
        if (t - t0 > budget) break;
    }
    if (n < cap) { iv[n][0] = cpu; iv[n][1] = start; iv[n][2] = last; n++; }
    FILE *f = fopen(argv[2], "w");
    if (!f) { perror("open"); return 1; }
    for (size_t i = 0; i < n; i++) fprintf(f, "%llu %llu %llu\n", (unsigned long long)iv[i][0],
                                           (unsigned long long)iv[i][1], (unsigned long long)iv[i][2]);
    fclose(f);
    printf("COEXEC_OK intervals=%zu truncated=%d\n", n, n >= cap);
    return 0;
}
