#!/usr/bin/env bash
# usage: space.sh CORE -> one line describing which knob values exist on this machine/core
cd "$(dirname "$0")"; CORE=$1
aesni=0; grep -qw aes /proc/cpuinfo && aesni=1
smt=$(cat /sys/devices/system/cpu/smt/active 2>/dev/null || echo na)
line="SPACE core=$CORE aesni=$aesni smt=$smt"
for s in 0 1 2 3; do
  r=$(bash placement.sh "$CORE" "$s"); case $r in UNAVAILABLE*) v=0;; *) v=1;; esac; line+=" sched$s=$v"
done
echo "$line"
