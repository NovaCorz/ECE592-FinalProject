#!/bin/sh
# Build 32-bit analysis binaries for Binsec/Haunted (x86-32 only). Mitigation source: UNMODIFIED
# ../spectre_v1_bench.c. Flags = performance flags (-std=c11 -O2 -Wall -Wextra -fno-lto -fno-pie -no-pie)
# + -m32 -msse2, freestanding because no i386 libc/headers exist on any available host:
# -ffreestanding -nostdlib -static -Ifsinc (stub headers) + stubs.c (link-only stubs, never analyzed).
set -eu
cd "$(dirname "$0")"
OUT=${1:-../../build/haunted}
mkdir -p "$OUT"
CF="-std=c11 -O2 -Wall -Wextra -fno-lto -fno-pie -no-pie -m32 -msse2 -ffreestanding -nostdlib -static -Ifsinc"
for c in -1 $(seq 0 15); do
  n=$(printf "cfg%02d" "$c"); [ "$c" = -1 ] && n=cfg_unprot
  gcc $CF -DCONFIG_ID=$c ../spectre_v1_bench.c harness.c mutants.c stubs.c -o "$OUT/sites_$n"
done
gcc --version | head -1 > "$OUT/gcc_version.txt"
echo "$CF" > "$OUT/cflags.txt"
