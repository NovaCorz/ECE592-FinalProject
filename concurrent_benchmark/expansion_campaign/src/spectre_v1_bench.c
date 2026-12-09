#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <x86intrin.h>

#ifndef CONFIG_ID
#define CONFIG_ID 0
#endif

#if CONFIG_ID < -1 || CONFIG_ID > 15
#error "CONFIG_ID must be -1 (unprotected reference) or 0..15"
#endif

/* cross_layer_optimization: sizes are overridable with -D for the large-table
 * variant (TABLE_SCALE multiplies every table length). Defaults are identical
 * to ../SpectrePoC/benchmarks/spectre_v1_bench.c. WORKLOAD_SIZE must be 2^k. */
#ifndef WORKLOAD_SIZE
#define WORKLOAD_SIZE 4096U
#endif
#ifndef TABLE_SCALE
#define TABLE_SCALE 1U
#endif
#define SITE0_LEN (64U * TABLE_SCALE)
#define SITE1_LEN (128U * TABLE_SCALE)
#define SITE2_LEN (256U * TABLE_SCALE)
#ifndef SITE3_SCALE /* S3 variants scale only the cold site-3 table */
#define SITE3_SCALE TABLE_SCALE
#endif
#define SITE3_LEN (512U * SITE3_SCALE)
#define NOINLINE __attribute__((noinline, noipa))

static uint32_t table0[SITE0_LEN];
static uint32_t table1[SITE1_LEN];
static uint32_t table2[SITE2_LEN];
static uint32_t table3[SITE3_LEN];
static size_t workload[WORKLOAD_SIZE][4];
static volatile uint64_t sink;

static inline size_t index_mask_nospec(size_t index, size_t size)
{
    size_t mask;

    __asm__ volatile("cmp %1,%2; sbb %0,%0"
                     : "=r"(mask)
                     : "g"(size), "r"(index)
                     : "cc");
    return mask;
}

NOINLINE uint32_t protected_site0(size_t index)
{
    if (index < SITE0_LEN) {
#if CONFIG_ID >= 0 && ((CONFIG_ID >> 0) & 1)
        index &= index_mask_nospec(index, SITE0_LEN);
#elif CONFIG_ID >= 0
        _mm_lfence();
#endif
        return table0[index];
    }
    return 0;
}

NOINLINE uint32_t protected_site1(size_t index)
{
    if (index < SITE1_LEN) {
#if CONFIG_ID >= 0 && ((CONFIG_ID >> 1) & 1)
        index &= index_mask_nospec(index, SITE1_LEN);
#elif CONFIG_ID >= 0
        _mm_lfence();
#endif
        return table1[index];
    }
    return 0;
}

NOINLINE uint32_t protected_site2(size_t index)
{
    if (index < SITE2_LEN) {
#if CONFIG_ID >= 0 && ((CONFIG_ID >> 2) & 1)
        index &= index_mask_nospec(index, SITE2_LEN);
#elif CONFIG_ID >= 0
        _mm_lfence();
#endif
        return table2[index];
    }
    return 0;
}

NOINLINE uint32_t protected_site3(size_t index)
{
    if (index < SITE3_LEN) {
#if CONFIG_ID >= 0 && ((CONFIG_ID >> 3) & 1)
        index &= index_mask_nospec(index, SITE3_LEN);
#elif CONFIG_ID >= 0
        _mm_lfence();
#endif
        return table3[index];
    }
    return 0;
}

static uint32_t value_for(unsigned site, size_t index)
{
    return (uint32_t)((index + 1U) * (site * 17U + 3U));
}

static uint64_t next_random(uint64_t *state)
{
    uint64_t x = *state;

    x ^= x << 13;
    x ^= x >> 7;
    x ^= x << 17;
    *state = x;
    return x;
}

static void initialize(uint64_t seed)
{
    uint64_t state = seed ? seed : 1U;
    size_t i;

    for (i = 0; i < SITE0_LEN; ++i)
        table0[i] = value_for(0, i);
    for (i = 0; i < SITE1_LEN; ++i)
        table1[i] = value_for(1, i);
    for (i = 0; i < SITE2_LEN; ++i)
        table2[i] = value_for(2, i);
    for (i = 0; i < SITE3_LEN; ++i)
        table3[i] = value_for(3, i);

    for (i = 0; i < WORKLOAD_SIZE; ++i) {
        workload[i][0] = next_random(&state) % SITE0_LEN;
        workload[i][1] = next_random(&state) % SITE1_LEN;
        workload[i][2] = next_random(&state) % SITE2_LEN;
        workload[i][3] = next_random(&state) % SITE3_LEN;
    }
}

static int check_correctness(void)
{
    size_t i;

    for (i = 0; i < SITE0_LEN; ++i)
        if (protected_site0(i) != value_for(0, i))
            return 1;
    for (i = 0; i < SITE1_LEN; ++i)
        if (protected_site1(i) != value_for(1, i))
            return 1;
    for (i = 0; i < SITE2_LEN; ++i)
        if (protected_site2(i) != value_for(2, i))
            return 1;
    for (i = 0; i < SITE3_LEN; ++i)
        if (protected_site3(i) != value_for(3, i))
            return 1;

    if (protected_site0(SITE0_LEN) || protected_site0(SITE0_LEN + 1U) ||
        protected_site1(SITE1_LEN) || protected_site1(SITE1_LEN + 1U) ||
        protected_site2(SITE2_LEN) || protected_site2(SITE2_LEN + 1U) ||
        protected_site3(SITE3_LEN) || protected_site3(SITE3_LEN + 1U) ||
        protected_site0(SIZE_MAX) || protected_site1(SIZE_MAX) ||
        protected_site2(SIZE_MAX) || protected_site3(SIZE_MAX))
        return 1;
    return 0;
}

static uint64_t run_workload(uint64_t iterations)
{
    uint64_t sum = 0;
    uint64_t i;

    for (i = 0; i < iterations; ++i) {
        size_t *indices = workload[i & (WORKLOAD_SIZE - 1U)];

        sum += protected_site0(indices[0]);
        if ((i & 1U) == 0)
            sum += protected_site1(indices[1]);
        if ((i & 3U) == 0)
            sum += protected_site2(indices[2]);
        if ((i & 7U) == 0)
            sum += protected_site3(indices[3]);
    }
    sink = sum;
    return sum;
}

static uint64_t operation_count(uint64_t iterations)
{
    return iterations + (iterations + 1U) / 2U +
           (iterations + 3U) / 4U + (iterations + 7U) / 8U;
}

static uint64_t parse_u64(const char *text, const char *name)
{
    char *end;
    unsigned long long value;

    errno = 0;
    value = strtoull(text, &end, 10);
    if (errno || *text == '\0' || *text == '-' || *end != '\0') {
        fprintf(stderr, "invalid %s: %s\n", name, text);
        exit(2);
    }
    return (uint64_t)value;
}

static uint64_t elapsed_ns(const struct timespec *start,
                           const struct timespec *end)
{
    return (uint64_t)((end->tv_sec - start->tv_sec) * 1000000000LL +
                      end->tv_nsec - start->tv_nsec);
}

int main(int argc, char **argv)
{
    uint64_t iterations = 2000000U;
    uint64_t warmup = 200000U;
    uint64_t seed = 1U;
    struct timespec start, end;
    uint64_t checksum, nanoseconds, operations;
    int check_only = 0;
    int i;

    for (i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--check") == 0) {
            check_only = 1;
        } else if (i + 1 < argc && strcmp(argv[i], "--iterations") == 0) {
            iterations = parse_u64(argv[++i], "iterations");
        } else if (i + 1 < argc && strcmp(argv[i], "--warmup") == 0) {
            warmup = parse_u64(argv[++i], "warmup");
        } else if (i + 1 < argc && strcmp(argv[i], "--seed") == 0) {
            seed = parse_u64(argv[++i], "seed");
        } else {
            fprintf(stderr, "usage: %s [--check] [--iterations N] [--warmup N] [--seed N]\n", argv[0]);
            return 2;
        }
    }
    if (!iterations) {
        fputs("iterations must be positive\n", stderr);
        return 2;
    }

    initialize(seed);
    if (check_correctness()) {
        fputs("correctness validation failed\n", stderr);
        return 1;
    }
    if (check_only) {
        printf("{\"config_id\":%d,\"correctness\":\"pass\"}\n", CONFIG_ID);
        return 0;
    }

    run_workload(warmup);
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &start) != 0) {
        perror("clock_gettime");
        return 1;
    }
    checksum = run_workload(iterations);
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &end) != 0) {
        perror("clock_gettime");
        return 1;
    }
    nanoseconds = elapsed_ns(&start, &end);
    operations = operation_count(iterations);
    printf("{\"config_id\":%d,\"iterations\":%" PRIu64
           ",\"operations\":%" PRIu64 ",\"elapsed_ns\":%" PRIu64
           ",\"ns_per_op\":%.9f,\"checksum\":%" PRIu64 "}\n",
           CONFIG_ID, iterations, operations, nanoseconds,
           (double)nanoseconds / (double)operations, checksum);
    return 0;
}
