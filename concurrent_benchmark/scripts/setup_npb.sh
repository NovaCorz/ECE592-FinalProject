#!/bin/bash
# Build NPB 3.4.3 OpenMP suite (run with OMP_NUM_THREADS=1) into build/npb/bin.
# Login-node light compilation only; no benchmark execution here.
set -euo pipefail
cd "$(dirname "$0")/.."
archive=${1:-build/NPB3.4.3.tar.gz}
mkdir -p build
[[ -f $archive ]] || curl -fL --max-time 120 -o "$archive" https://www.nas.nasa.gov/assets/npb/NPB3.4.3.tar.gz
echo "a97c03d7e87ab826fba79c754415a13632c5273877abad270c85201db0f86aeb  $archive" | sha256sum -c
rm -rf build/npb && mkdir -p build/npb && tar -xzf "$archive" -C build/npb
cd build/npb/NPB3.4.3/NPB3.4-OMP
cat > config/make.def <<'MAKE'
FC = gfortran
FLINK = $(FC)
FFLAGS = -O3 -fopenmp -ffixed-line-length-none
FLINKFLAGS = $(FFLAGS)
CC = gcc
CLINK = $(CC)
C_LIB = -lm
CFLAGS = -O3 -fopenmp
CLINKFLAGS = $(CFLAGS)
BINDIR = ../bin
UCC = gcc
RAND = randi8
WTIME = wtime.c
MAKE
# NPB_STATIC=1: fully static binaries (portable to hosts without gfortran)
[[ -n ${NPB_STATIC:-} ]] && sed -i 's/^\(FLINKFLAGS\|CLINKFLAGS\) = .*/& -static/' config/make.def
# NPB_SERIAL=1: compile without OpenMP (static libgomp+Fortran segfaulted on Ubuntu 24.04)
[[ -n ${NPB_SERIAL:-} ]] && sed -i 's/ -fopenmp//' config/make.def
mkdir -p bin
for t in ep cg mg is ft bt lu sp; do for c in A B; do make $t CLASS=$c >/dev/null 2>&1 || echo "build fail $t.$c" >&2; done; done
cp config/make.def bin/
gcc --version | head -1 > bin/gcc.txt; gfortran --version | head -1 > bin/gfortran.txt
(cd bin && sha256sum ./*.x > binaries.sha256)
realpath bin
