#!/usr/bin/env bash
echo "date_utc: $(date -u +%FT%TZ)"
echo "hostname: $(hostname)"; echo "kernel: $(uname -srvm)"
echo "## lscpu";            lscpu
echo "## per-cpu (hybrid check: E-cores have lower MAXMHZ)"; lscpu -e=CPU,CORE,SOCKET,MAXMHZ 2>/dev/null
echo "## topology";         for c in /sys/devices/system/cpu/cpu[0-9]*; do echo "$(basename "$c") core=$(cat "$c"/topology/core_id 2>/dev/null) siblings=$(cat "$c"/topology/thread_siblings_list 2>/dev/null)"; done | sort -V
echo "## cpuset";           awk '/Cpus_allowed_list/' /proc/self/status
echo "## hybrid dirs";      ls -d /sys/devices/cpu_core /sys/devices/cpu_atom 2>/dev/null || echo "none"
echo "## microcode";        grep -m1 microcode /proc/cpuinfo
echo "## vulnerabilities (kernel mitigation state)"
for f in /sys/devices/system/cpu/vulnerabilities/*; do echo "$(basename "$f"): $(cat "$f")"; done
echo "## cmdline";          cat /proc/cmdline
echo "## smt";              cat /sys/devices/system/cpu/smt/control /sys/devices/system/cpu/smt/active 2>/dev/null
echo "## governor";         cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null
echo "## turbo";            cat /sys/devices/system/cpu/intel_pstate/no_turbo /sys/devices/system/cpu/cpufreq/boost 2>/dev/null
echo "## crypto/sgx flags"; grep -o -w -m1 -E 'aes|avx2|sgx|sgx_lc' /proc/cpuinfo | sort -u | tr '\n' ' '; echo
echo "## toolchain";        gcc --version | head -1; objdump --version | head -1; command -v perf taskset rsync shuf
echo "## load";             uptime
