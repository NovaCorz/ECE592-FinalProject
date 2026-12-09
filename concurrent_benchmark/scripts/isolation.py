#!/usr/bin/env python3
"""Independent SMT-isolation validation (Experiment 3).

Separate from worker.check_policy (which reasons over the *planned* mapping), this module
  1. derives SMT topology from three independent kernel sources and cross-checks them:
       a) sysfs topology/thread_siblings_list
       b) sysfs topology/{physical_package_id, core_id}
       c) /proc/cpuinfo "physical id" / "core id"
  2. checks a configuration description (job -> domain -> logical CPU) against the policy,
  3. monitors execution: periodically walks the process tree of every launched job
     (via /proc/<pid>/task/<tid>/children, i.e. only descendants of OUR jobs -- no other
     user's process is ever read) and records, per thread, Cpus_allowed_list and the CPU it
     last ran on (/proc/<pid>/task/<tid>/stat field 39).
Limitations: sampling (default 20 ms) can miss a migration shorter than the period;
"last CPU" is the CPU of the most recent run, not continuous residency; other users'
processes are deliberately not observed, so isolation from them is NOT established.
"""
import os, pathlib, re, threading, time


def _cpulist(text):
    out = set()
    for part in text.strip().split(","):
        if part:
            a, _, b = part.partition("-")
            out.update(range(int(a), int(b or a) + 1))
    return out


def _rd(p):
    return pathlib.Path(p).read_text().strip()


def topology_sources(cpus):
    """Return {source: {cpu: physical-core key}} from three independent sources."""
    sysd = "/sys/devices/system/cpu"
    sib = {c: tuple(sorted(_cpulist(_rd(f"{sysd}/cpu{c}/topology/thread_siblings_list")))) for c in cpus}
    ids = {c: (int(_rd(f"{sysd}/cpu{c}/topology/physical_package_id")), int(_rd(f"{sysd}/cpu{c}/topology/core_id")))
           for c in cpus}
    info, cur = {}, {}
    for line in open("/proc/cpuinfo"):
        k, _, v = line.partition(":")
        k, v = k.strip(), v.strip()
        if k == "processor":
            cur = {"cpu": int(v)}
        elif k in ("physical id", "core id"):
            cur[k] = int(v)
            if "physical id" in cur and "core id" in cur and cur["cpu"] in cpus:
                info[cur["cpu"]] = (cur["physical id"], cur["core id"])
    return {"sysfs_siblings": sib, "sysfs_ids": ids, "proc_cpuinfo": info}


def partition_of(mapping):
    """cpu->key  ==>  frozenset of frozensets (the physical-core partition)."""
    groups = {}
    for c, k in mapping.items():
        groups.setdefault(k, set()).add(c)
    return frozenset(frozenset(g) for g in groups.values())


def crosscheck(cpus):
    """All three sources must induce the same partition of `cpus` into physical cores."""
    src = topology_sources(cpus)
    parts = {k: partition_of(v) for k, v in src.items()}
    missing = {k: sorted(set(cpus) - set(v)) for k, v in src.items() if set(cpus) - set(v)}
    agree = len(set(parts.values())) == 1 and not missing
    core = src["sysfs_ids"]
    return {"agree": agree, "missing": missing,
            "cores": sorted(sorted(g) for g in parts["sysfs_siblings"]),
            "smt_width": max(len(g) for g in parts["sysfs_siblings"]) if cpus else 0,
            "core_key": {c: list(k) for c, k in core.items()}}


def check_config(jobs, cores, allowed):
    """Static check of a configuration description, independent of worker.check_policy.
    jobs: [{name, domain, cpu}]; cores: list of lists of logical CPUs (physical cores).
    Returns list of violation strings (empty = compliant)."""
    core_of = {c: i for i, g in enumerate(cores) for c in g}
    v, seen = [], {}
    for j in jobs:
        if j["cpu"] not in allowed:
            v.append(f"{j['name']}: cpu {j['cpu']} not in allowed set")
        if j["cpu"] not in core_of:
            v.append(f"{j['name']}: cpu {j['cpu']} has no known physical core")
        if j["cpu"] in seen:
            v.append(f"{j['name']}/{seen[j['cpu']]}: same logical cpu {j['cpu']}")
        seen[j["cpu"]] = j["name"]
    for i, a in enumerate(jobs):
        for b in jobs[i + 1:]:
            if a["domain"] != b["domain"] and a["cpu"] in core_of and core_of.get(a["cpu"]) == core_of.get(b["cpu"]):
                v.append(f"cross-domain SMT sharing {a['name']}({a['domain']})/{b['name']}({b['domain']}) on core {core_of[a['cpu']]}")
    return v


def _threads(pid):
    try:
        return [int(t) for t in os.listdir(f"/proc/{pid}/task")]
    except OSError:
        return []


def descendants(pid):
    """pid plus all descendants, found only through /proc/<pid>/task/<tid>/children."""
    out, stack = [], [pid]
    while stack:
        p = stack.pop()
        out.append(p)
        for t in _threads(p):
            try:
                stack.extend(int(x) for x in _rd(f"/proc/{p}/task/{t}/children").split())
            except (OSError, ValueError):
                pass
    return out


def thread_state(pid, tid):
    st = _rd(f"/proc/{pid}/task/{tid}/status")
    allowed = _cpulist(re.search(r"Cpus_allowed_list:\s*(\S+)", st).group(1))
    stat = _rd(f"/proc/{pid}/task/{tid}/stat")
    fields = stat[stat.rindex(")") + 2:].split()  # fields from #3 (state) onward
    last_cpu = int(fields[39 - 3])
    comm = stat[stat.index("(") + 1:stat.rindex(")")]
    return allowed, last_cpu, fields[0], comm


class Monitor(threading.Thread):
    """Samples all threads of all descendants of the registered job pids every `period` s."""

    def __init__(self, cores, period=0.02):
        super().__init__(daemon=True)
        self.core_of = {c: i for i, g in enumerate(cores) for c in g}
        self.period, self.jobs, self.lock, self.stop_ev = period, {}, threading.Lock(), threading.Event()
        self.samples = 0
        self.threads_seen, self.procs_seen = set(), set()
        self.affinity_violations, self.cpu_violations, self.cross_domain = [], [], []
        self.max_threads = {}

    def register(self, pid, name, domain, cpu):
        with self.lock:
            self.jobs[pid] = (name, domain, cpu)

    def sample(self):
        with self.lock:
            jobs = dict(self.jobs)
        running = []  # (name, domain, observed core) of threads currently runnable
        for root, (name, dom, cpu) in jobs.items():
            nthr = 0
            for p in descendants(root):
                for t in _threads(p):
                    try:
                        allowed, last, state, comm = thread_state(p, t)
                    except (OSError, AttributeError, ValueError, IndexError):
                        continue  # thread exited between listing and reading
                    nthr += 1
                    self.threads_seen.add((root, t))
                    self.procs_seen.add((root, p))
                    if allowed != {cpu}:
                        self.affinity_violations.append({"job": name, "pid": p, "tid": t, "comm": comm,
                                                         "allowed": sorted(allowed), "assigned": cpu})
                    if last != cpu:
                        self.cpu_violations.append({"job": name, "pid": p, "tid": t, "comm": comm,
                                                    "last_cpu": last, "assigned": cpu})
                    if state == "R":
                        running.append((name, dom, self.core_of.get(last)))
            self.max_threads[name] = max(self.max_threads.get(name, 0), nthr)
        for i, a in enumerate(running):
            for b in running[i + 1:]:
                if a[1] != b[1] and a[2] is not None and a[2] == b[2]:
                    self.cross_domain.append({"a": a[0], "b": b[0], "core": a[2], "t": time.time()})
        self.samples += 1

    def run(self):
        while not self.stop_ev.is_set():
            self.sample()
            time.sleep(self.period)

    def finish(self):
        self.stop_ev.set()
        if self.is_alive():
            self.join(timeout=2)
        cap = 20  # keep records compact; counts are exact
        return {"samples": self.samples, "period_s": self.period, "threads_seen": len(self.threads_seen),
                "processes_seen": len(self.procs_seen), "max_threads_per_job": self.max_threads,
                "n_affinity_violations": len(self.affinity_violations),
                "n_cpu_violations": len(self.cpu_violations), "n_cross_domain": len(self.cross_domain),
                "affinity_violations": self.affinity_violations[:cap], "cpu_violations": self.cpu_violations[:cap],
                "cross_domain": self.cross_domain[:cap]}
