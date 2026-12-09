#!/usr/bin/env python3
"""Benign workload for testing the isolation monitor (Experiment 3). Never touches other users.
usage: affinity_probe.py MODE SECONDS [ESCAPE_CPU]
  threads : 3 busy threads + 1 forked child busy loop; all inherit the launcher's affinity (expect 0 violations)
  escape  : like 'threads', but one thread re-pins itself to ESCAPE_CPU after 0.5 s (expect detection)
Prints PROBE_OK at the end so the worker's verifier accepts the run."""
import os, sys, threading, time

mode, secs = sys.argv[1], float(sys.argv[2])
esc = int(sys.argv[3]) if len(sys.argv) > 3 else None
end = time.time() + secs


def spin(escape=False):
    t0 = time.time()
    moved = False
    while time.time() < end:
        if escape and not moved and time.time() - t0 > 0.5:
            os.sched_setaffinity(0, {esc})  # pid 0 = calling thread only
            moved = True
        sum(range(2000))


pid = os.fork()
if pid == 0:
    spin()
    os._exit(0)
ts = [threading.Thread(target=spin, args=(mode == "escape" and i == 0,)) for i in range(3)]
for t in ts:
    t.start()
spin()
for t in ts:
    t.join()
os.waitpid(pid, 0)
print("PROBE_OK", mode)
