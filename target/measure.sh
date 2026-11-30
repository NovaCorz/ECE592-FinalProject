#!/usr/bin/env bash
# usage: measure.sh LABEL CORE CONFIG [PERF]     CONFIG: A=1,B=1,C=1,D=1,aes=3,sched=0 (missing keys use defaults)
# prints one RESULT line (or UNAVAILABLE / ERROR line). Never changes system settings; runs for ~1 s.
set -uo pipefail
cd "$(dirname "$0")"
LABEL=$1; CORE=$2; CFG=$3; PERF=${4:-0}
declare -A K=([A]=1 [B]=1 [C]=1 [D]=1 [aes]=3 [sched]=0)
IFS=, read -ra KV <<<"$CFG"
for kv in "${KV[@]}"; do
  key=${kv%%=*}; val=${kv##*=}
  [[ -v K[$key] ]] || { echo "ERROR bad-key=$key"; exit 2; }
  [[ $val =~ ^[0-9]$ ]] || { echo "ERROR bad-value=$kv"; exit 2; }
  K[$key]=$val
done
CFGN="A=${K[A]},B=${K[B]},C=${K[C]},D=${K[D]},aes=${K[aes]},sched=${K[sched]}"
if (( K[A]>2 || K[B]>2 || K[C]>2 || K[D]>2 || K[aes]>4 || K[sched]>3 )); then echo "ERROR out-of-range $CFGN"; exit 2; fi
if (( K[aes] >= 3 )) && ! grep -qw aes /proc/cpuinfo; then echo "UNAVAILABLE label=$LABEL config=$CFGN reason=no-aesni"; exit 0; fi

P=$(bash placement.sh "$CORE" "${K[sched]}")
if [[ $P == UNAVAILABLE* ]]; then echo "UNAVAILABLE label=$LABEL config=$CFGN reason=${P#UNAVAILABLE=}"; exit 0; fi
for kv in $P; do declare "${kv%%=*}=${kv#*=}"; done      # WORKERS, COTENANT, SCHED_SEC

mkdir -p build; BIN="build/x_${K[A]}${K[B]}${K[C]}${K[D]}_${K[aes]}"
if [[ ! -x $BIN || xbench.c -nt $BIN ]]; then
  EXTRA=""; (( K[aes] >= 3 )) && EXTRA="-maes -msse4.1"
  gcc -O2 -pthread -DMIT_A=${K[A]} -DMIT_B=${K[B]} -DMIT_C=${K[C]} -DMIT_D=${K[D]} -DAES_IMPL=${K[aes]} $EXTRA -o "$BIN" xbench.c \
    || { echo "ERROR build-failed config=$CFGN"; exit 2; }
fi

# ---- security verdicts, one per layer ----
SEC_SPECTRE=$(bash verify.sh "$BIN" policy.txt)
KAT=$("./$BIN" --selftest 2>&1 | grep -o 'kat=[A-Z]*' | head -1)
if grep -qE "^aes +${K[aes]} +forbidden" policy.txt; then SEC_AES="FAIL(non-constant-time)"
elif [[ $KAT == kat=PASS ]]; then SEC_AES=PASS; else SEC_AES="FAIL(kat)"; fi
# HOOK: call a course-provided dynamic leakage / timing test here and fold its verdict into the layer results.
FAILS=(); [[ $SEC_SPECTRE == PASS ]] || FAILS+=(spectre); [[ $SEC_AES == PASS ]] || FAILS+=(aes); [[ $SCHED_SEC == PASS ]] || FAILS+=(sched)
if ((${#FAILS[@]})); then SEC="FAIL($(IFS=+; echo "${FAILS[*]}"))"; else SEC=PASS; fi

OUT=$("./$BIN" --workers "$WORKERS" --cotenant "$COTENANT" --reps 15 2>&1) || { echo "ERROR run-failed config=$CFGN msg=${OUT//[$'\n ']/_}"; exit 2; }
RAN=$(sed -n 's/.*ran_on=\([0-9,]*\).*/\1/p' <<<"$OUT")
exp=$(tr ',' '\n' <<<"$WORKERS" | sort -n | paste -sd,); got=$(tr ',' '\n' <<<"$RAN" | sort -n | paste -sd,)
[[ $exp == "$got" ]] && PL=OK || PL=MISMATCH
echo "RESULT label=$LABEL core=$CORE config=$CFGN sec_spectre=$SEC_SPECTRE sec_aes=$SEC_AES sec_sched=$SCHED_SEC security=$SEC $OUT placement=$PL host=$(hostname)"
if [[ $PERF == 1 ]] && command -v perf >/dev/null; then
  C=$(perf stat -x, -e cycles,instructions,branch-misses "./$BIN" --workers "$WORKERS" --cotenant -1 --reps 3 2>&1 >/dev/null | awk -F, 'NF>2{printf "%s=%s ",$3,$1}')
  echo "COUNTERS (workers only, no co-tenant) ${C:-unavailable}"
fi
