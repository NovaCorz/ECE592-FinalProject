#!/usr/bin/env bash
# usage: grid.sh LABEL CORE PASSES [QUICK]   exhaustive measurement of the SECURE space + insecure reference points.
# Every pass visits every config once in random order (spreads machine drift across configs).
cd "$(dirname "$0")"; LABEL=$1; CORE=$2; PASSES=${3:-3}; QUICK=${4:-0}
aesni=0; grep -qw aes /proc/cpuinfo && aesni=1
AES="1 2"; ((aesni)) && AES="1 2 3 4"
LIST=$(mktemp)
for a in 1 2; do for b in 1 2; do for c in 1 2; do for d in 0 1 2; do
  if [[ $QUICK == 1 ]] && ! [[ $a == "$b" && $b == "$c" ]]; then continue; fi
  for aes in $AES; do for s in 0 1 2; do echo "A=$a,B=$b,C=$c,D=$d,aes=$aes,sched=$s"; done; done
done; done; done; done >> "$LIST"
B=3; ((aesni)) || B=1
# insecure reference points (one layer switched off at a time, then all) -> "cost of security" per layer
for ref in "A=0,B=0,C=0,D=0,aes=$B,sched=0" "A=1,B=1,C=1,D=1,aes=0,sched=0" "A=1,B=1,C=1,D=1,aes=$B,sched=3" "A=0,B=0,C=0,D=0,aes=0,sched=3" "A=1,B=1,C=1,D=1,aes=1,sched=0"; do echo "$ref" >> "$LIST"; done
echo "# grid label=$LABEL core=$CORE configs=$(wc -l < "$LIST") passes=$PASSES aesni=$aesni" >&2
for p in $(seq "$PASSES"); do
  shuf "$LIST" | while read -r cfg; do bash measure.sh "$LABEL" "$CORE" "$cfg" 0 | sed "s/^RESULT /RESULT pass=$p /"; done
done
rm -f "$LIST"
