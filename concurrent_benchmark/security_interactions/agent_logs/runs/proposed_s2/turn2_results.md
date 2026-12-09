Budget used: 13 of 14 units.

[1] X1 {"test": "pt", "condition": {"place": 11, "p_cfg": 7}, "N": 30000000}
  run 0: N = 30.0 M; dudect max |t| = 1.6; median = 5836 ticks; P(t >= 99th pct): fixed 0.996 %, random 0.998 % (diff +0.03e-3, z = 0.8); mean difference below the 99th pct = -0.00 ticks (SE 0.06); SD below 99th pct = 172.0 ticks; fraction of calls > median+150 ticks = 12.22 %; isolation monitor: 0 cross-domain / 0 affinity violations
  run 1: N = 30.0 M; dudect max |t| = 1.8; median = 5842 ticks; P(t >= 99th pct): fixed 0.998 %, random 0.996 % (diff -0.03e-3, z = -0.7); mean difference below the 99th pct = -0.01 ticks (SE 0.06); SD below 99th pct = 174.8 ticks; fraction of calls > median+150 ticks = 12.26 %; isolation monitor: 0 cross-domain / 0 affinity violations
  run 2: N = 30.0 M; dudect max |t| = 1.2; median = 5838 ticks; P(t >= 99th pct): fixed 0.996 %, random 1.000 % (diff +0.03e-3, z = 0.9); mean difference below the 99th pct = -0.06 ticks (SE 0.06); SD below 99th pct = 169.5 ticks; fraction of calls > median+150 ticks = 12.03 %; isolation monitor: 0 cross-domain / 0 affinity violations

[2] X1 {"test": "null", "condition": {"place": 11, "p_cfg": 7}, "N": 30000000}
  run 0: N = 30.0 M; dudect max |t| = 1.9; median = 5844 ticks; P(t >= 99th pct): fixed 0.996 %, random 0.999 % (diff +0.03e-3, z = 0.8); mean difference below the 99th pct = +0.03 ticks (SE 0.06); SD below 99th pct = 158.9 ticks; fraction of calls > median+150 ticks = 11.49 %; isolation monitor: 0 cross-domain / 0 affinity violations

[3] X1 {"test": "cal", "condition": {"place": 11, "p_cfg": 7}, "N": 30000000}
  run 0: N = 30.0 M; dudect max |t| = 95.7; median = 5896 ticks; P(t >= 99th pct): fixed 0.993 %, random 1.002 % (diff +0.10e-3, z = 2.6); mean difference below the 99th pct = +5.55 ticks (SE 0.07); SD below 99th pct = 181.5 ticks; fraction of calls > median+150 ticks = 13.24 %; isolation monitor: 0 cross-domain / 0 affinity violations

[4] X1 {"test": "blk", "condition": {"place": 11, "p_cfg": 7}, "N": 30000000}
  run 0: 301 batches of 100k (152 zero-class / 149 random-class); batch-mean difference -3.23 ticks (batch SD 39.56); Welch t on batch means = -0.70; permutation p = 0.542; own-core frequency reading 4000 / 4001 MHz
  run 1: 301 batches of 100k (151 zero-class / 150 random-class); batch-mean difference -0.94 ticks (batch SD 23.66); Welch t on batch means = -0.34; permutation p = 0.737; own-core frequency reading 4001 / 4000 MHz

[5] NEW {"description": "Harness-only control. Same dudect binary, rdtsc window, cropping and fixed-vs-random plaintext preparation as X1 pt. Inside the timed region, gcm() is replaced by a 64 B memcpy of the input buffer into a
 harness-only control (gcm() replaced by 64 B memcpy + fixed loop), isolated:
  run 0: N = 30.0 M; dudect max |t| = 44.2; median = 2660 ticks; P(t >= 99th pct): fixed 0.793 %, random 1.021 % (diff +2.28e-3, z = 65.9); mean difference below the 99th pct = +0.02 ticks (SE 0.00); SD below 99th pct = 10.5 ticks; fraction of calls > median+150 ticks = 0.27 %; isolation monitor: 0 cross-domain / 0 affinity violations
  run 1: N = 30.0 M; dudect max |t| = 37.7; median = 2660 ticks; P(t >= 99th pct): fixed 0.885 %, random 1.036 % (diff +1.51e-3, z = 42.3); mean difference below the 99th pct = +0.04 ticks (SE 0.00); SD below 99th pct = 10.6 ticks; fraction of calls > median+150 ticks = 0.54 %; isolation monitor: 0 cross-domain / 0 affinity violations

[6] NEW {"description": "Static check of the protection patterns in the x86-64 P performance binary for p_cfg 7 and p_cfg 11. Disassemble (objdump) the lookup function actually linked; for each site 0-3 confirm either (a) CMP; S
  p_cfg 07 (deployed x86-64 binary on Ookay, sha256 0c884eec9558): structural check PASS; run_workload calls 4 protected sites
    site 0 (expected mask (CMP/SBB/AND)): cmp rdi,0x3f ; jbe 4019c0 <protected_site0+0x10> ; ret ; nop DWORD PTR [rax] ; cmp rdi,0x40 ; sbb rax,rax ; and rdi,rax ; mov eax,DWORD PTR [rdi*4+0x424ea0]
    site 1 (expected mask (CMP/SBB/AND)): cmp rdi,0x7f ; jbe 4019f0 <protected_site1+0x10> ; ret ; nop DWORD PTR [rax] ; cmp rdi,0x80 ; sbb rax,rax ; and rdi,rax ; mov eax,DWORD PTR [rdi*4+0x424ca0]
    site 2 (expected mask (CMP/SBB/AND)): cmp rdi,0xff ; jbe 401a20 <protected_site2+0x10> ; ret ; cmp rdi,0x100 ; sbb rax,rax ; and rdi,rax ; mov eax,DWORD PTR [rdi*4+0x4248a0]
    site 3 (expected LFENCE): cmp rdi,0x1ff ; jbe 401a50 <protected_site3+0x10> ; ret ; lfence ; mov eax,DWORD PTR [rdi*4+0x4240a0]
  p_cfg 11 (deployed x86-64 binary on Ookay, sha256 b73c93ba79a3): structural check PASS; run_workload calls 4 protected sites
    site 0 (expected mask (CMP/SBB/AND)): cmp rdi,0x3f ; jbe 4019c0 <protected_site0+0x10> ; ret ; nop DWORD PTR [rax] ; cmp rdi,0x40 ; sbb rax,rax ; and rdi,rax ; mov eax,DWORD PTR [rdi*4+0x424ea0]
    site 1 (expected mask (CMP/SBB/AND)): cmp rdi,0x7f ; jbe 4019f0 <protected_site1+0x10> ; ret ; nop DWORD PTR [rax] ; cmp rdi,0x80 ; sbb rax,rax ; and rdi,rax ; mov eax,DWORD PTR [rdi*4+0x424ca0]
    site 2 (expected LFENCE): cmp rdi,0xff ; jbe 401a20 <protected_site2+0x10> ; ret ; lfence ; mov eax,DWORD PTR [rdi*4+0x4248a0]
    site 3 (expected mask (CMP/SBB/AND)): cmp rdi,0x1ff ; jbe 401a40 <protected_site3+0x10> ; ret ; cmp rdi,0x200 ; sbb rax,rax ; and rdi,rax ; mov eax,DWORD PTR [rdi*4+0x4240a0]
  (static pattern check of the binary; dynamic single-step tracing of P was not executed)

[7] X5 {"p_cfg": 7, "aes": "aesni", "place": 11}
  makespan over 6 valid reps: median 4.740 s (min 4.723, max 4.771); isolation monitor violations: 0. Earlier W1 oracle/confirmation values for reference: p07/pl11 4.749 s, p11/pl11 4.755 s, p15/pl6 4.849 s (Exp 4).

[8] X5 {"p_cfg": 11, "aes": "aesni", "place": 11}
  makespan over 6 valid reps: median 4.745 s (min 4.736, max 4.754); isolation monitor violations: 0. Earlier W1 oracle/confirmation values for reference: p07/pl11 4.749 s, p11/pl11 4.755 s, p15/pl6 4.849 s (Exp 4).

[9] X2 {"trials": ["X5 p07/pl11", "X5 p11/pl11", "X1 pl11 runs"]}
  82 trials in the requested placements (dudect campaigns + makespan confirmation): planned-policy violations 0, affinity read-back failures 0, runtime-monitor cross-domain/affinity violations 0 over 261,272 monitor samples. Covers our own processes only; 20 ms sampling.