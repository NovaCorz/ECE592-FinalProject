#!/usr/bin/env bash
# usage: selftest.sh LABEL CORE   harness self-tests: AES known-answer tests, Spectre checker, placement, repeatability
cd "$(dirname "$0")"; LABEL=$1; CORE=$2
bash space.sh "$CORE"
echo "-- AES known-answer + block-position tests (all must be kat=PASS)"
for a in 0 1 2 3 4; do
  out=$(bash measure.sh "$LABEL" "$CORE" "A=1,B=1,C=1,D=1,aes=$a,sched=0" 2>&1 | head -1)
  if [[ $out == UNAVAILABLE* || $out == ERROR* ]]; then echo "aes=$a SKIP($out)"; continue; fi
  echo "aes=$a $(./build/x_1111_$a --selftest)"
done
echo "-- Spectre static checker (expect PASS for 1 and 2, FAIL(A,B,C) for 0)"
for m in 0 1 2; do
  bash measure.sh "$LABEL" "$CORE" "A=$m,B=$m,C=$m,D=$m,aes=1,sched=0" | grep -o 'sec_spectre=[^ ]*' | sed "s/^/mitigation=$m /"
done
echo "-- Placement (UNAVAILABLE is fine, wrong placement is not)"
for s in 0 1 2 3; do echo "sched=$s $(bash placement.sh "$CORE" "$s")"; done
echo "-- Repeatability: baseline config, 10 independent runs (cv_pct should be small, e.g. < 3)"
for i in $(seq 10); do bash measure.sh "$LABEL" "$CORE" "A=1,B=1,C=1,D=1,aes=3,sched=0" | grep -o 'median_ns=[0-9.]*'; done \
  | awk -F= '{v[NR]=$2;s+=$2} END{if(NR==0){print "REPEATABILITY n=0 (aes=3 unavailable?)"; exit} m=s/NR; for(i in v)d+=(v[i]-m)^2; printf "REPEATABILITY n=%d mean_ns=%.1f cv_pct=%.2f\n",NR,m,100*sqrt(d/NR)/m}'
