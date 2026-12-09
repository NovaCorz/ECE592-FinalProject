#!/bin/bash
#SBATCH --job-name=xl_probe_l3
#SBATCH --account=ece592f26_cpu
#SBATCH --partition=compute_partners
#SBATCH --qos=short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=32
#SBATCH --mem=4G
#SBATCH --time=00:03:00
set -u
echo "job=$SLURM_JOB_ID host=$(hostname) $(grep -m1 'model name' /proc/cpuinfo)"
grep Cpus_allowed_list /proc/self/status
for c in /sys/devices/system/cpu/cpu[0-9]*; do l=$(cat $c/cache/index3/shared_cpu_list 2>/dev/null); echo "$l"; done | sort -u | tr '\n' ' '; echo
for i in 0 1 2 3; do echo "index$i level=$(cat /sys/devices/system/cpu/cpu0/cache/index$i/level) size=$(cat /sys/devices/system/cpu/cpu0/cache/index$i/size) shared=$(cat /sys/devices/system/cpu/cpu0/cache/index$i/shared_cpu_list)"; done
uptime
