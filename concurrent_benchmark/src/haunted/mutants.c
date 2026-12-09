/* NEGATIVE CONTROLS ONLY (never used in performance experiments): deliberately broken variants of the
 * site-0 protection, compiled -m32 with the same flags. Each must be reported as a violation. */
#include <stddef.h>
#include <stdint.h>
#include <x86intrin.h>
#define NOINLINE __attribute__((noinline, noipa))
/* global, written by harness.c (mutant_init), so the compiler cannot fold loads from it to 0 */
uint32_t tab[64];

static inline size_t index_mask_nospec(size_t index, size_t size) {
    size_t mask;
    __asm__ volatile("cmp %1,%2; sbb %0,%0" : "=r"(mask) : "g"(size), "r"(index) : "cc");
    return mask;
}
/* M1: LFENCE before the bounds check instead of after it (misplaced fence) */
NOINLINE uint32_t m1_fence_before_check(size_t index) {
    _mm_lfence();
    if (index < 64) return tab[index];
    return 0;
}
/* M2: mask computed against a wrong (huge) bound, so it never clears an out-of-range index */
NOINLINE uint32_t m2_mask_wrong_bound(size_t index) {
    if (index < 64) {
        index &= index_mask_nospec(index, (size_t)-1);
        return tab[index];
    }
    return 0;
}
/* M3: mask computed but its result discarded */
NOINLINE uint32_t m3_mask_unused(size_t index) {
    if (index < 64) {
        volatile size_t m = index_mask_nospec(index, 64);
        (void)m;
        return tab[index];
    }
    return 0;
}
extern uint8_t probe[];
extern volatile uint8_t temp;
#define TX(v) (temp &= probe[((v) & 0xffu) * 64u])
void case_m1(size_t i) { TX(m1_fence_before_check(i)); }
void case_m2(size_t i) { TX(m2_mask_wrong_bound(i)); }
void case_m3(size_t i) { TX(m3_mask_unused(i)); }
