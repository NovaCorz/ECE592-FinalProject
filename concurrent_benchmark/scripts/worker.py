#!/usr/bin/env python3
"""Compute-node evaluator: runs placement trials, enforces the isolation policy,
verifies correctness, and records timing + per-process perf counters.

The worker is the independent controller: it never trusts a requester's claim of
correctness or policy compliance. It (1) discovers real topology from sysfs,
(2) refuses trials whose CPU mapping violates the trust-domain policy or leaves
the Slurm cpuset, (3) checks actual affinity of every launched process, and
(4) checks every workload's own verification output.

Usage:
  worker.py plan PLAN.json OUT.jsonl            # run a static list of trials
  worker.py serve RUNDIR                        # request/result loop for online agents
  worker.py topo                                # print topology JSON
"""
import json, os, pathlib, re, signal, socket, subprocess, sys, time
import isolation  # independent topology cross-check + runtime affinity monitor (Experiment 3)

ROOT = pathlib.Path(__file__).resolve().parents[1]
NPB = ROOT / "build/npb/NPB3.4.3/NPB3.4-OMP/bin"
SPECTRE = ROOT / "build/spectre"
AES = ROOT / "build/aes"
DEFAULT_EVENTS = ["task-clock", "cycles:u", "instructions:u", "cache-references:u",
                  "cache-misses:u", "branches:u", "branch-misses:u"]
TIMEOUT_S = 600


def cpulist(text):
    out = set()
    for part in text.strip().split(","):
        if part:
            a, _, b = part.partition("-")
            out.update(range(int(a), int(b or a) + 1))
    return out


def read(path):
    return pathlib.Path(path).read_text().strip()


def topology():
    """Full L3 domains inside our cpuset; each domain = list of physical cores = list of thread CPUs."""
    allowed = os.sched_getaffinity(0)
    sysd = "/sys/devices/system/cpu"
    l3_of, sib_of = {}, {}
    for cpu in allowed:
        idx = next(i for i in range(8) if read(f"{sysd}/cpu{cpu}/cache/index{i}/level") == "3")
        l3_of[cpu] = frozenset(cpulist(read(f"{sysd}/cpu{cpu}/cache/index{idx}/shared_cpu_list")))
        sib_of[cpu] = frozenset(cpulist(read(f"{sysd}/cpu{cpu}/topology/thread_siblings_list")))
    domains = []
    for l3 in sorted(set(l3_of.values()), key=min):
        if not l3 <= allowed:
            continue  # partially allocated L3 domain: shared with unknown jobs, unusable
        cores = sorted({sib_of[c] for c in l3}, key=min)
        if any(not core <= allowed for core in cores):
            continue
        domains.append([sorted(core) for core in cores])
    l3_partial = False
    if not domains and os.environ.get("XL_LAB") == "1":
        # lab host whose cpuset covers only part of the L3: use complete physical cores we own
        # (the L3 is then shared with CPUs outside our cpuset -> recorded as l3_partial)
        cores = sorted({sib_of[c] for c in allowed if sib_of[c] <= allowed}, key=min)
        domains, l3_partial = ([[sorted(c) for c in cores]] if cores else []), True
    return {"host": socket.gethostname(), "allowed": sorted(allowed), "domains": domains, "l3_partial": l3_partial,
            "crosscheck": isolation.crosscheck(sorted(allowed)),
            "smt": any(len(c) > 1 for d in domains for c in d),
            "model": next((l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")), "?"),
            "slurm_job": os.environ.get("SLURM_JOB_ID"), "kernel": os.uname().release}


def check_policy(tasks, topo, policy):
    """Independent check. tasks: list of {name, domain, cpu}. Returns list of violations."""
    allowed = set(topo["allowed"])
    core_of, l3_of = {}, {}
    for di, d in enumerate(topo["domains"]):
        for ci, core in enumerate(d):
            for cpu in core:
                core_of[cpu], l3_of[cpu] = (di, ci), di
    bad, used = [], {}
    for t in tasks:
        if t["cpu"] not in allowed or t["cpu"] not in core_of:
            bad.append(f"{t['name']}: cpu {t['cpu']} outside verified full domains of allocation")
        if t["cpu"] in used:
            bad.append(f"{t['name']} and {used[t['cpu']]} share logical cpu {t['cpu']}")
        used[t["cpu"]] = t["name"]
    for i, a in enumerate(tasks):
        for b in tasks[i + 1:]:
            if a["domain"] == b["domain"] or a["cpu"] not in core_of or b["cpu"] not in core_of:
                continue
            if core_of[a["cpu"]] == core_of[b["cpu"]]:
                bad.append(f"cross-domain SMT sharing: {a['name']}/{b['name']}")
            if policy == "llc" and l3_of[a["cpu"]] == l3_of[b["cpu"]]:
                bad.append(f"cross-domain LLC sharing: {a['name']}/{b['name']}")
    return bad


def command(w):
    """Workload spec string -> (argv, env, verifier). Fixed inputs only."""
    kind, _, arg = w.partition(":")
    env = dict(os.environ, OMP_NUM_THREADS="1", OMP_PROC_BIND="false")
    if kind == "npb":  # npb:mg.B
        return [str(NPB / f"{arg}.x")], env, lambda out: "SUCCESSFUL" in out and "UNSUCCESSFUL" not in out
    if kind == "spectre":  # spectre:L1_cfg07:ITERS
        name, iters = arg.split(":")
        argv = [str(SPECTRE / name), "--iterations", iters, "--warmup", str(int(iters) // 10), "--seed", "1"]
        return argv, env, lambda out: '"checksum"' in out
    if kind == "aes":  # aes:IMPL:MiB
        impl, mib = arg.split(":")
        caps = {"aesni": None, "aesni_noavx512": "~0x0:~0x600c0030000", "vpaes": "~0x200000000000000"}
        if impl not in caps:
            raise ValueError(f"unknown aes impl {impl}")
        if caps[impl]:
            env["OPENSSL_ia32cap"] = caps[impl]
        return [str(AES / "aes_bench"), mib], env, lambda out: "kat=pass" in out
    if kind == "probe":  # probe:MODE:SECONDS[:ESCAPE_CPU]  (isolation-monitor fault injection, Experiment 3)
        return [sys.executable, str(ROOT / "scripts/affinity_probe.py"), *arg.split(":")], env, lambda out: "PROBE_OK" in out
    if kind == "dudect":  # dudect:IMPL:TEST:BUDGET:SEED  (Experiment 2)
        impl, test, budget, seed, *extra = arg.split(":")
        caps = {"aesni": None, "vpaes": "~0x200000000000000", "ttable_forbidden": "~0x200020000000000"}
        if caps[impl]:
            env["OPENSSL_ia32cap"] = caps[impl]
        return ([str(ROOT / "build/dudect/dudect_gcm"), test, budget, seed, *extra], env,
                lambda out: "DUDECT_DONE" in out and "kat=pass" in out)
    if kind == "dudecth":  # dudecth:IMPL:TEST:BUDGET:SEED:NAME[:PARAM]  (security_interactions/, histogram harness)
        impl, test, budget, seed, name, *extra = arg.split(":")
        binary = {"aesni": "dudect_gcm_hist", "aesni_v2": "dudect_gcm_hist_v2", "aesni_16k": "dudect_gcm_hist_16k", "aesni_16kus": "dudect_gcm_hist_16k_us"}[impl]
        si = ROOT / "security_interactions"
        (si / "results/raw/hist").mkdir(parents=True, exist_ok=True)
        return ([str(si / "build" / binary), test, budget, seed, str(si / "results/raw/hist" / name), *extra], env,
                lambda out: "DUDECT_DONE" in out and "kat=pass" in out)
    raise ValueError(f"unknown workload {w}")


def parse_perf(path):
    vals = {}
    try:
        for line in pathlib.Path(path).read_text().splitlines():
            f = line.split(",")
            if len(f) >= 5 and f[2] and not line.startswith("#"):
                try:
                    vals[f[2]] = {"value": float(f[0]), "pct_running": float(f[4] or 0)}
                except ValueError:
                    vals[f[2]] = {"value": None, "raw": f[0]}
    except OSError:
        pass
    return vals


def spawn(task, workdir, events, k):
    argv, env, _ = command(task["workload"])
    out = workdir / f"{task['name']}.{k}"
    if events:
        argv = ["perf", "stat", "-x,", "-o", f"{out}.perf", "-e", ",".join(events), "--", *argv]
    cpu = task["cpu"]
    p = subprocess.Popen(argv, env=env, cwd=workdir, stdout=open(f"{out}.out", "w"), stderr=subprocess.STDOUT,
                         preexec_fn=lambda: os.sched_setaffinity(0, {cpu}), start_new_session=True)
    m = re.search(r"Cpus_allowed_list:\s*(\S+)", pathlib.Path(f"/proc/{p.pid}/status").read_text())
    return p, out, time.monotonic(), (m.group(1) if m else "?")


def run_trial(trial, topo, events, workdir):
    """trial: {id, policy, tasks:[{name, workload, domain, slot:[d,c,t], mode: fixed|loop}], rot}"""
    nd = len(topo["domains"])
    rot = trial.get("rot", 0)
    tasks = []
    for t in trial["tasks"]:
        d, c, th = t["slot"]
        try:
            cpu = topo["domains"][(d + rot) % trial.get("rot_mod", nd)][c][th]
        except IndexError:
            return {"status": "rejected", "reason": f"slot {t['slot']} not available in allocation"}
        tasks.append(dict(t, cpu=cpu))
    viol = check_policy(tasks, topo, trial.get("policy", "llc"))
    xc = topo.get("crosscheck") or isolation.crosscheck(topo["allowed"])
    if not xc["agree"]:
        viol.append("topology sources disagree: " + json.dumps(xc["missing"]))
    indep = isolation.check_config([{"name": t["name"], "domain": t["domain"], "cpu": t["cpu"]} for t in tasks],
                                   xc["cores"], set(topo["allowed"]))
    if trial.get("policy", "llc") == "smt":
        viol += [f"[independent] {v}" for v in indep]
    rec = {"id": trial["id"], "rot": rot, "policy": trial.get("policy", "llc"),
           "mapping": {t["name"]: t["cpu"] for t in tasks}, "violations": viol,
           "loadavg_start": read("/proc/loadavg")}
    if viol:
        rec["status"] = "rejected"
        return rec
    free = sorted(set(topo["allowed"]) - {t["cpu"] for t in tasks})
    if free and trial.get("repin_controller", True):
        os.sched_setaffinity(0, {free[-1]})
    rec["controller_cpu"] = free[-1] if free else None
    workdir = workdir.resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    live, inst = {}, {t["name"]: [] for t in tasks}
    mon = isolation.Monitor(xc["cores"], trial.get("monitor_period", 0.02))
    mon.start()

    def launch(t, k):
        v = spawn(t, workdir, events, k)
        mon.register(v[0].pid, t["name"], t["domain"], t["cpu"])
        return v
    t0 = time.monotonic()
    # co-runners start first; tasks with "delay" start later so they meet steady-state co-runners
    for t in sorted(tasks, key=lambda t: t.get("delay", 0)):
        if t.get("delay", 0) > time.monotonic() - t0:
            time.sleep(t["delay"] - (time.monotonic() - t0))
        live[t["name"]] = (t, *launch(t, 0))
    starts = [v[3] for v in live.values()]
    pending_fixed = {t["name"] for t in tasks if t.get("mode", "fixed") == "fixed"}
    deadline = t0 + trial.get("timeout", TIMEOUT_S)
    while pending_fixed and time.monotonic() < deadline:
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
        t, p, out, start, aff = live.pop(name)
        text = pathlib.Path(f"{out}.out").read_text(errors="replace")
        ok = os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0 and command(t["workload"])[2](text)
        inst[name].append({"start": start - t0, "end": now - t0, "elapsed": now - start, "ok": ok,
                           "affinity": aff, "counters": parse_perf(f"{out}.perf"), "tail": text[-(2000 if t["workload"].startswith("dudect") else 400):]})
        if t.get("mode", "fixed") == "fixed":
            if ok and len(inst[name]) < t.get("count", 1):  # fixed work = count sequential runs
                live[name] = (t, *launch(t, len(inst[name])))
            else:
                pending_fixed.discard(name)
        elif pending_fixed:  # loop co-runner: restart to keep full overlap
            live[name] = (t, *launch(t, len(inst[name])))
    for name, (t, p, out, start, aff) in live.items():  # stop loop co-runners (partial instance discarded)
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.wait()
        inst[name].append({"start": start - t0, "killed": True, "affinity": aff})
    fixed_ends = [i["end"] for n, L in inst.items() for i in L if "end" in i
                  and next(t for t in tasks if t["name"] == n).get("mode", "fixed") == "fixed"]
    rec.update(status="ok" if not pending_fixed else "timeout", launch_skew=max(starts) - min(starts),
               makespan=max(fixed_ends) if fixed_ends else None, instances=inst,
               all_ok=all(i.get("ok", True) for L in inst.values() for i in L if not i.get("killed")),
               affinity_ok=all(i["affinity"] == str(next(t["cpu"] for t in tasks if t["name"] == n))
                               for n, L in inst.items() for i in L),
               loadavg_end=read("/proc/loadavg"), isolation=mon.finish())
    return rec


def usable_events(events):
    ok = []
    for e in events:
        r = subprocess.run(["perf", "stat", "-x,", "-e", e, "--", "true"], capture_output=True, text=True)
        if r.returncode == 0 and "not supported" not in r.stderr and "<not" not in r.stderr:
            ok.append(e)
    return ok


LAB_HOSTS = ("ookay", "upgrade")  # ECE lab SMT machines; user confirmed no reservation required


def guard():
    host = socket.gethostname().split(".")[0]
    if os.environ.get("XL_LAB") == "1" and host in LAB_HOSTS:
        return
    if re.match(r"^login\d*\.", socket.gethostname()) or not os.environ.get("SLURM_JOB_ID"):
        sys.exit("refusing to measure outside a Slurm compute allocation")


def pin_controller(topo, reserve):
    """Pin this controller to a CPU outside every domain used by trials."""
    used = {c for d in topo["domains"][:reserve] for core in d for c in core}
    spare = [c for c in topo["allowed"] if c not in used]
    if spare:
        os.sched_setaffinity(0, {spare[-1]})
    return spare[-1] if spare else None


def main():
    mode = sys.argv[1]
    if mode == "topo":
        print(json.dumps(topology(), indent=1))
        return
    guard()
    topo = topology()
    if mode == "plan":
        plan = json.loads(pathlib.Path(sys.argv[2]).read_text())
        events = usable_events(plan.get("events", DEFAULT_EVENTS))
        out = pathlib.Path(sys.argv[3])
        if "controller_slot" in plan:
            d, c, t = plan["controller_slot"]
            ctrl = topo["domains"][d][c][t]
            os.sched_setaffinity(0, {ctrl})
        else:
            ctrl = pin_controller(topo, plan.get("domains_needed", len(topo["domains"])))
        need = plan.get("domains_needed", 1)
        with out.open("a") as f:
            f.write(json.dumps({"header": True, "topology": topo, "events": events, "controller_cpu": ctrl,
                                "time": time.strftime("%Y-%m-%dT%H:%M:%S%z")}) + "\n")
            if len(topo["domains"]) < need:
                f.write(json.dumps({"fatal": f"need {need} full L3 domains, have {len(topo['domains'])}"}) + "\n")
                sys.exit(3)
            for trial in plan["trials"]:
                trial.setdefault("rot_mod", need)
                rec = run_trial(trial, topo, events, out.parent / "work" / trial["id"])
                rec["trial"] = trial
                f.write(json.dumps(rec) + "\n")
                f.flush()
    elif mode == "eval":
        req = json.load(sys.stdin)
        events = usable_events(req.get("events", DEFAULT_EVENTS))
        base = ROOT / "results" / "eval_work"
        out = []
        for trial in req["trials"]:
            trial.setdefault("rot_mod", 1)
            rec = run_trial(trial, topo, events, base / trial["id"])
            rec["trial"] = trial
            out.append(rec)
        json.dump({"topology": topo, "events": events, "results": out}, sys.stdout)
    elif mode == "serve":
        events = usable_events(json.loads((pathlib.Path(sys.argv[2]) / "config.json").read_text()).get("events", DEFAULT_EVENTS))
        serve(pathlib.Path(sys.argv[2]), topo, events)


def serve(rundir, topo, events):
    """Online protocol: controller writes req_NNNN.json; worker writes res_NNNN.json. 'stop' file ends."""
    need = json.loads((rundir / "config.json").read_text()).get("domains_needed", 1)
    ctrl = pin_controller(topo, need)
    (rundir / "worker_topology.json").write_text(json.dumps(dict(topo, events=events, controller_cpu=ctrl)))
    if len(topo["domains"]) < need:
        (rundir / "worker_fatal").write_text(f"need {need} full L3 domains")
        sys.exit(3)
    done = set()
    while not (rundir / "stop").exists():
        reqs = sorted(p for p in rundir.glob("req_*.json") if p.name not in done)
        if not reqs:
            time.sleep(0.5)
            continue
        req = reqs[0]
        trials = json.loads(req.read_text())["trials"]
        results = []
        for trial in trials:
            trial.setdefault("rot_mod", need)
            rec = run_trial(trial, topo, events, rundir / "work" / trial["id"])
            rec["trial"] = trial
            results.append(rec)
        tmp = rundir / f".{req.name.replace('req', 'res')}"
        tmp.write_text(json.dumps({"results": results}))
        tmp.rename(rundir / req.name.replace("req", "res"))
        done.add(req.name)


if __name__ == "__main__":
    main()
