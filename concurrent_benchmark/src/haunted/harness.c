/* Experiment 1 verification harness (linked with the UNMODIFIED src/spectre_v1_bench.c compiled -m32).
 * Entry points model a worst-case caller that transmits the value returned by each protected lookup
 * through a memory address (Kocher-style transmitter). secretarray is the attacker's target; it is the only
 * memory marked high (-relse-high-sym secretarray). All other memory and the index arguments are low. */
#include <stddef.h>
#include <stdint.h>

uint32_t protected_site0(size_t index);
uint32_t protected_site1(size_t index);
uint32_t protected_site2(size_t index);
uint32_t protected_site3(size_t index);

uint8_t secretarray[64] = {10, 21, 32, 43, 54, 65, 76, 87, 98, 109, 110, 121, 132, 143, 154, 165,
                           1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16,
                           17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32,
                           33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48};
uint8_t probe[256 * 64];
volatile uint8_t temp;

#define TX(v) (temp &= probe[((v) & 0xffu) * 64u])

void case_site0(size_t i) { TX(protected_site0(i)); }
void case_site1(size_t i) { TX(protected_site1(i)); }
void case_site2(size_t i) { TX(protected_site2(i)); }
void case_site3(size_t i) { TX(protected_site3(i)); }
/* same call sequence as one iteration of run_workload() (i % 8 == 0), every result transmitted */
void case_all(size_t i0, size_t i1, size_t i2, size_t i3) {
    TX(protected_site0(i0));
    TX(protected_site1(i1));
    TX(protected_site2(i2));
    TX(protected_site3(i3));
}

/* keeps the mutant table "written" (never executed by the analysis) */
extern uint32_t tab[64];
void mutant_init(void) { for (int i = 0; i < 64; i++) tab[i] = (uint32_t)i * 7u; }
