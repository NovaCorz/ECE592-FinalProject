#!/usr/bin/env bash
# usage: placement.sh CORE SCHED
# SCHED 0: 1 worker on CORE;                      co-tenant on another physical core        (secure)
#       1: 2 workers on CORE + its SMT sibling;   co-tenant on another physical core        (secure: same trust domain shares a core)
#       2: 2 workers on 2 different physical cores; co-tenant on a third physical core      (secure)
#       3: 1 worker on CORE;                      co-tenant on CORE's SMT sibling           (INSECURE reference: shares a core)
# prints:  WORKERS=a,b COTENANT=c SCHED_SEC=PASS|FAIL(shares-core)      or      UNAVAILABLE=<reason>
# Test hooks: SYSFS_CPU (fake sysfs root), ALLOWED_OVERRIDE (fake cpuset)
set -u
C=$1; S=$2
SYS=${SYSFS_CPU:-/sys/devices/system/cpu}
ALLOWED_LIST=${ALLOWED_OVERRIDE:-$(awk '/Cpus_allowed_list/{print $2}' /proc/self/status)}
expand() { tr ',' '\n' <<<"$1" | awk -F- 'NF==2{for(i=$1;i<=$2;i++)print i; next} NF==1&&$1!=""{print $1}'; }
ALLOWED=" $(expand "$ALLOWED_LIST" | tr '\n' ' ') "
ok()     { [[ $ALLOWED == *" $1 "* ]]; }
online() { [[ ! -f $SYS/cpu$1/online ]] || [[ $(cat "$SYS/cpu$1/online") == 1 ]]; }
coreid() { echo "$(cat "$SYS/cpu$1/topology/physical_package_id" 2>/dev/null)-$(cat "$SYS/cpu$1/topology/core_id" 2>/dev/null)"; }
maxf()   { cat "$SYS/cpu$1/cpufreq/cpuinfo_max_freq" 2>/dev/null || echo na; }
unav()   { echo "UNAVAILABLE=$1"; exit 0; }

ok "$C" && [[ -d $SYS/cpu$C ]] || unav "cpu$C-not-allowed-or-missing"
MYCORE=$(coreid "$C"); MYF=$(maxf "$C")
SIB=""
if [[ -r $SYS/cpu$C/topology/thread_siblings_list ]]; then
  for s in $(expand "$(cat "$SYS/cpu$C/topology/thread_siblings_list")"); do
    if [[ $s != "$C" ]] && ok "$s" && online "$s"; then SIB=$s; break; fi
  done
fi
OTH=(); declare -A seen
for n in $(ls "$SYS" | sed -n 's/^cpu\([0-9][0-9]*\)$/\1/p' | sort -n); do
  ok "$n" && online "$n" || continue
  cid=$(coreid "$n"); [[ $cid == "$MYCORE" ]] && continue
  [[ -n ${seen[$cid]:-} ]] && continue
  f=$(maxf "$n"); [[ $MYF != na && $f != na && $f != "$MYF" ]] && continue   # hybrid: same core type only
  seen[$cid]=1; OTH+=("$n")
done
case $S in
  0) ((${#OTH[@]}>=1)) || unav "no-second-physical-core";  W="$C";           T=${OTH[0]} ;;
  1) [[ -n $SIB ]]     || unav "no-smt-sibling"; ((${#OTH[@]}>=1)) || unav "no-second-physical-core"
                                                          W="$C,$SIB";      T=${OTH[0]} ;;
  2) ((${#OTH[@]}>=2)) || unav "need-3-physical-cores";   W="$C,${OTH[0]}"; T=${OTH[1]} ;;
  3) [[ -n $SIB ]]     || unav "no-smt-sibling";          W="$C";           T=$SIB ;;
  *) unav "bad-sched" ;;
esac
SEC=PASS
for w in ${W//,/ }; do [[ $(coreid "$w") == "$(coreid "$T")" ]] && SEC="FAIL(shares-core)"; done
echo "WORKERS=$W COTENANT=$T SCHED_SEC=$SEC"
