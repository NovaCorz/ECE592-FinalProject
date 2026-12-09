#!/usr/bin/env python3
"""Extended lab-host worker (extended experiment). Additive: imports the original ../../scripts/worker.py and
isolation.py unchanged and adds
  * per-task affinity SETS (a job's threads float inside its set) instead of one CPU per job,
  * OpenMP thread counts for NPB (dynamically linked OpenMP build under ~/xl/ext/build/npb_omp),
  * AEAD service strategies (crypto_bench: AES-128-GCM / ChaCha20-Poly1305, dispatch steered by OPENSSL_ia32cap),
  * the co-execution probe (defensive S3 validation tool),
  * trial-level S3 enforcement mechanism  sched = "affinity" | "coresched":
      affinity : static guarantee. Tasks of different trust domains must not have affinity sets touching the same
                 physical core. Checked before launch (worker check + independent isolation.check_config).
      coresched: Linux core scheduling. One cookie per trust domain (prctl PR_SCHED_CORE, unprivileged, own
                 processes). Every task joins its domain's cookie in the child BEFORE exec; a failure aborts the
                 trial. Cookies of every launched process are read back. Affinity sets may then overlap across
                 domains; the kernel guarantees that only same-cookie tasks run simultaneously on SMT siblings.
The runtime monitor is the original isolation.Monitor rule (state R + last CPU), extended only so that the
affinity checks compare against the assigned SET. Its cross-domain rule is NOT changed.
usage: xworker.py eval < request.json   (same protocol as worker.py eval)
"""
import ctypes, json, os, pathlib, signal, subprocess, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts"))
import worker as W  # noqa: E402  original worker (unchanged)
import isolation  # noqa: E402

EXT = pathlib.Path(__file__).resolve().parents[1]
NPB_OMP = EXT / "build/npb_omp/NPB3.4.3/NPB3.4-OMP/bin"
CRYPTO = EXT / "build/crypto_bench"
COEXEC = EXT / "build/coexec_probe"
# AEAD strategies: (algorithm, OPENSSL_ia32cap or None). Masks only clear capability bits (documented interface).
CRYPTO_STRAT = {"gcm": ("gcm", None),                       # default dispatch (AES-NI + AVX stitched GCM on Kaby Lake)
                "gcm_noavx": ("gcm", "~0x1000000000000000"),  # AVX bit cleared: AES-NI CTR + PCLMUL GHASH
                "chacha": ("chacha", None),                 # default dispatch (AVX2 on Kaby Lake)
                "chacha_noavx2": ("chacha", "~0x0:~0x20")}   # AVX2 bit cleared: SSSE3/AVX path
libc = ctypes.CDLL(None, use_errno=True)
PR_SCHED_CORE, GET, CREATE, SHARE_FROM = 62, 0, 1, 3
PIDTYPE_PID, PIDTYPE_TGID = 0, 1


def cookie(pid):
    c = ctypes.c_ulong(0)
    r = libc.prctl(PR_SCHED_CORE, GET, pid, PIDTYPE_PID, ctypes.byref(c))
    return c.value if r == 0 else -ctypes.get_errno()


def command(w):
    kind, _, arg = w.partition(":")
    if kind == "omp":  # omp:mg.A:THREADS
        bench, thr = arg.rsplit(":", 1)
        env = dict(os.environ, OMP_NUM_THREADS=thr, OMP_PROC_BIND="false", OMP_WAIT_POLICY="passive")
        return [str(NPB_OMP / f"{bench}.x")], env, lambda out: "SUCCESSFUL" in out and "UNSUCCESSFUL" not in out
    if kind == "crypto":  # crypto:STRAT:MiB
        strat, mib = arg.split(":")
        alg, cap = CRYPTO_STRAT[strat]
        env = dict(os.environ, OMP_NUM_THREADS="1")
        env.pop("OPENSSL_ia32cap", None)
        if cap:
            env["OPENSSL_ia32cap"] = cap
        return [str(CRYPTO), alg, mib], env, lambda out: "kat=pass" in out
    if kind == "coexec":  # coexec:SECONDS:OUTNAME
        secs, name = arg.split(":")
        out = EXT / "results/coexec"
        out.mkdir(parents=True, exist_ok=True)
        return [str(COEXEC), secs, str(out / name)], dict(os.environ), lambda out: "COEXEC_OK" in out
    return W.command(w)  # spectre:, npb:, aes:, dudect*, probe: unchanged


def core_of_map(topo):
    return {cpu: (di, ci) for di, d in enumerate(topo["domains"]) for ci, core in enumerate(d) for cpu in core}


def check_policy(tasks, topo, sched):
    """Independent pre-launch check. tasks: [{name, domain, cpus}]"""
    core_of, allowed, bad = core_of_map(topo), set(topo["allowed"]), []
    for t in tasks:
        if not t["cpus"] or any(c not in allowed or c not in core_of for c in t["cpus"]):
            bad.append(f"{t['name']}: cpus {t['cpus']} outside verified full cores of the allocation")
    if sched == "affinity":
        for i, a in enumerate(tasks):
            for b in tasks[i + 1:]:
                if a["domain"] != b["domain"] and {core_of.get(c) for c in a["cpus"]} & {core_of.get(c) for c in b["cpus"]}:
                    bad.append(f"cross-domain SMT sharing possible: {a['name']}/{b['name']}")
    elif sched != "coresched":
        bad.append(f"unknown sched {sched}")
    return bad


class XMonitor(isolation.Monitor):
    """Original sampling rule; affinity compared with the assigned set; cookies read back per thread."""

    def __init__(self, cores, period, sched):
        super().__init__(cores, period)
        self.sched, self.cookies, self.cookie_violations = sched, {}, []

    def sample(self):
        with self.lock:
            jobs = dict(self.jobs)
        running = []
        for root, (name, dom, cpus) in jobs.items():
            nthr = 0
            for p in isolation.descendants(root):
                for t in isolation._threads(p):
                    try:
                        allowed, last, state, comm = isolation.thread_state(p, t)
                    except (OSError, AttributeError, ValueError, IndexError):
                        continue
                    nthr += 1
                    if (root, t) not in self.threads_seen and self.sched == "coresched":
                        ck = cookie(t)
                        self.cookies.setdefault(dom, set()).add(ck)
                        if ck <= 0:
                            self.cookie_violations.append({"job": name, "tid": t, "cookie": ck})
                    self.threads_seen.add((root, t))
                    self.procs_seen.add((root, p))
                    if allowed != set(cpus):
                        self.affinity_violations.append({"job": name, "pid": p, "tid": t, "comm": comm,
                                                         "allowed": sorted(allowed), "assigned": sorted(cpus)})
                    if last not in cpus:
                        self.cpu_violations.append({"job": name, "pid": p, "tid": t, "comm": comm,
                                                    "last_cpu": last, "assigned": sorted(cpus)})
                    if state == "R":
                        running.append((name, dom, self.core_of.get(last)))
            self.max_threads[name] = max(self.max_threads.get(name, 0), nthr)
        for i, a in enumerate(running):
            for b in running[i + 1:]:
                if a[1] != b[1] and a[2] is not None and a[2] == b[2]:
                    self.cross_domain.append({"a": a[0], "b": b[0], "core": a[2], "t": time.time()})
        self.samples += 1

    def finish(self):
        r = super().finish()
        doms = {d: sorted(v) for d, v in self.cookies.items()}
        shared = len({c for v in self.cookies.values() for c in v}) < sum(len(v) for v in self.cookies.values())
        r.update(sched=self.sched, cookies={d: [hex(c) if c > 0 else c for c in v] for d, v in doms.items()},
                 n_cookie_violations=len(self.cookie_violations) + (1 if shared else 0)
                 + sum(len(v) > 1 for v in self.cookies.values()))
        return r


def run_trial(trial, topo, events, workdir):
    sched = trial.get("sched", "affinity")
    tasks = [dict(t, cpus=sorted(t["cpus"])) for t in trial["tasks"]]
    viol = check_policy(tasks, topo, sched)
    xc = topo.get("crosscheck") or isolation.crosscheck(topo["allowed"])
    if not xc["agree"]:
        viol.append("topology sources disagree")
    if sched == "affinity":  # independent checker: one instance per distinct (domain, cpu) any task may run on
        inst_ = {(t["domain"], c): t["name"] for t in tasks for c in t["cpus"]}
        viol += [f"[independent] {v}" for v in isolation.check_config(
            [{"name": f"{n}@{c}", "domain": d, "cpu": c} for (d, c), n in sorted(inst_.items())],
            xc["cores"], set(topo["allowed"]))]
    rec = {"id": trial["id"], "sched": sched, "mapping": {t["name"]: t["cpus"] for t in tasks}, "violations": viol,
           "loadavg_start": W.read("/proc/loadavg")}
    if viol:
        rec["status"] = "rejected"
        return rec
    used = {c for t in tasks for c in t["cpus"]}
    free = sorted(set(topo["allowed"]) - used)
    os.sched_setaffinity(0, {free[-1]} if free else set(topo["allowed"]))
    rec["controller_cpu"] = free[-1] if free else None
    workdir = workdir.resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    anchors = {}
    if sched == "coresched":  # one cookie per trust domain, held by an idle anchor process
        for dom in sorted({t["domain"] for t in tasks}):
            a = subprocess.Popen(["sleep", "3600"], start_new_session=True)
            if libc.prctl(PR_SCHED_CORE, CREATE, a.pid, PIDTYPE_TGID, 0) != 0:
                rec.update(status="rejected", violations=[f"cookie create failed errno {ctypes.get_errno()}"])
                a.kill()
                return rec
            anchors[dom] = a
        rec["domain_cookies"] = {d: hex(cookie(a.pid)) for d, a in anchors.items()}
    live, inst = {}, {t["name"]: [] for t in tasks}
    mon = XMonitor(xc["cores"], trial.get("monitor_period", 0.02), sched)
    mon.start()

    def launch(t, k):
        argv, env, _ = command(t["workload"])
        out = workdir / f"{t['name']}.{k}"
        cpus, anchor = set(t["cpus"]), anchors.get(t["domain"])

        def pre():
            os.sched_setaffinity(0, cpus)
            if anchor is not None and libc.prctl(PR_SCHED_CORE, SHARE_FROM, anchor.pid, PIDTYPE_PID, 0) != 0:
                raise OSError("core-scheduling cookie join failed")  # aborts the launch: never runs unprotected
        p = subprocess.Popen(argv, env=env, cwd=workdir, stdout=open(f"{out}.out", "w"), stderr=subprocess.STDOUT,
                             preexec_fn=pre, start_new_session=True)
        aff = W.re.search(r"Cpus_allowed_list:\s*(\S+)", pathlib.Path(f"/proc/{p.pid}/status").read_text())
        ck = cookie(p.pid) if anchor is not None else None
        mon.register(p.pid, t["name"], t["domain"], cpus)
        return p, out, time.monotonic(), (aff.group(1) if aff else "?"), ck

    t0 = time.monotonic()
    try:
        for t in sorted(tasks, key=lambda t: t.get("delay", 0)):
            if t.get("delay", 0) > time.monotonic() - t0:
                time.sleep(t["delay"] - (time.monotonic() - t0))
            live[t["name"]] = (t, *launch(t, 0))
    except (OSError, subprocess.SubprocessError) as e:
        for name, (t, p, *_r) in live.items():
            os.killpg(p.pid, signal.SIGKILL)
        for a in anchors.values():
            a.kill()
        mon.finish()
        rec.update(status="rejected", violations=[f"launch failed: {e}"])
        return rec
    pending = {t["name"] for t in tasks if t.get("mode", "fixed") == "fixed"}
    deadline = t0 + trial.get("timeout", W.TIMEOUT_S)
    while pending and time.monotonic() < deadline:
        try:
            pid, status, _ = os.wait4(-1, os.WNOHANG)
        except ChildProcessError:
            break
        if pid == 0:
            time.sleep(0.005)
            continue
        now = time.monotonic()
        name = next((n for n, v in live.items() if v[1].pid == pid), None)
        if name is None:
            continue
        t, p, out, start, aff, ck = live.pop(name)
        text = pathlib.Path(f"{out}.out").read_text(errors="replace")
        ok = os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0 and command(t["workload"])[2](text)
        inst[name].append({"start": start - t0, "end": now - t0, "elapsed": now - start, "ok": ok, "affinity": aff,
                           "cookie": hex(ck) if isinstance(ck, int) and ck > 0 else ck, "tail": text[-400:]})
        if t.get("mode", "fixed") == "fixed":
            if ok and len(inst[name]) < t.get("count", 1):
                live[name] = (t, *launch(t, len(inst[name])))
            else:
                pending.discard(name)
        elif pending:
            live[name] = (t, *launch(t, len(inst[name])))
    for name, (t, p, out, start, aff, ck) in live.items():
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.wait()
        inst[name].append({"start": start - t0, "killed": True, "affinity": aff})
    for a in anchors.values():
        a.kill()
        a.wait()
    fixed = {t["name"] for t in tasks if t.get("mode", "fixed") == "fixed"}
    ends = [i["end"] for n, L in inst.items() for i in L if "end" in i and n in fixed]
    want_ck = {t["domain"]: rec.get("domain_cookies", {}).get(t["domain"]) for t in tasks}
    rec.update(status="ok" if not pending else "timeout", makespan=max(ends) if ends else None, instances=inst,
               all_ok=all(i.get("ok", True) for L in inst.values() for i in L if not i.get("killed")),
               affinity_ok=all(W.cpulist(i["affinity"]) == set(next(t["cpus"] for t in tasks if t["name"] == n))
                               for n, L in inst.items() for i in L),
               cookie_ok=(sched != "coresched") or all(
                   i.get("cookie") == want_ck[next(t["domain"] for t in tasks if t["name"] == n)]
                   for n, L in inst.items() for i in L if not i.get("killed")),
               loadavg_end=W.read("/proc/loadavg"), isolation=mon.finish())
    return rec


def main():
    if sys.argv[1] != "eval":
        sys.exit("usage: xworker.py eval < request.json")
    W.guard()
    topo = W.topology()
    req = json.load(sys.stdin)
    out = []
    for trial in req["trials"]:
        rec = run_trial(trial, topo, [], EXT / "results/eval_work" / trial["id"])
        rec["trial"] = trial
        out.append(rec)
    json.dump({"topology": topo, "results": out}, sys.stdout)


if __name__ == "__main__":
    main()
