#!/usr/bin/env python3
"""ASI fresh-menu runner (runs ON Upgrade as ~/xl/asi/fresh_upgrade.py). Pre-registered in docs/PROTOCOL.md §4.
Own workloads only; co-runners are our own NPB/Spectre builds in their own process groups (killed by pgid).
Each menu item is measured once; an existing result file is never overwritten.
usage: python3 fresh_upgrade.py [--dry]"""
import json, os, pathlib, signal, subprocess, sys, time

H = pathlib.Path.home() / "xl/asi"
OUT = H / "out"
SP = pathlib.Path.home() / "xl/camp/build/spectre"
NPB = pathlib.Path.home() / "xl/build/npb/NPB3.4.3/NPB3.4-OMP/bin"
NOAVX = "~0x1000000000000000"  # clears the AVX bit only (expansion cworker AEAD_CAP)
N = 10_000_000
P_ICX = f"{SP}/icx_mask --iterations 600000000 --warmup 60000000 --seed 1"
P_LF = f"{SP}/gcc13_L1_cfg00 --iterations 600000000 --warmup 60000000 --seed 1"
CTX = {  # harness CPU, co-runners (cmd, cpu)
    "isolated": (1, []),
    "pPM": (1, [(P_ICX, 0), (f"{NPB}/mg.A.x", 6), (f"{NPB}/ep.A.x", 7)]),
    "pPM_inc": (1, [(P_LF, 0), (f"{NPB}/mg.A.x", 6), (f"{NPB}/ep.A.x", 7)]),
    "pPC": (6, [(P_ICX, 0), (f"{NPB}/ep.A.x", 1), (f"{NPB}/mg.A.x", 7)]),
}
GATE_CPUS = [0, 1, 6, 7]


def menu():
    m = [("ossl", "isolated", "pt", "default", 11), ("ossl", "isolated", "pt", "default", 12),
         ("ossl", "isolated", "memcpy", "default", 11)]
    m += [("ossl", "isolated", t, "uniform", 11) for t in ("pt", "cal", "key", "null")]
    m += [("ossl", "pPM", t, "uniform", 11) for t in ("cal", "key", "pt", "null")] + [("ossl", "pPM", "pt", "default", 11)]
    m += [("ossl", "pPM_inc", t, "uniform", 11) for t in ("cal", "key", "pt", "null")]
    m += [("ossl", "pPC", t, "uniform", 11) for t in ("cal", "pt")]
    m += [("ossl_noavx", "isolated", t, "uniform", 11) for t in ("cal", "key", "pt")]
    m += [("ossl_noavx", "pPM", t, "uniform", 11) for t in ("cal", "key", "pt", "null")]
    ident = [(i, "isolated", "identify", str(n), 1) for i in ("ossl", "ossl_noavx") for n in (64, 16384)]
    return ident + m


def name(it):
    return "_".join(map(str, it))


def env_for(impl):
    e = dict(os.environ, OMP_NUM_THREADS="1")
    e.pop("OPENSSL_ia32cap", None)  # never empty (an empty value disables AES-NI)
    if impl == "ossl_noavx":
        e["OPENSSL_ia32cap"] = NOAVX
    return e


def cpu_times():
    t = {}
    for line in open("/proc/stat"):
        f = line.split()
        if f[0].startswith("cpu") and f[0][3:].isdigit():
            v = list(map(int, f[1:]))
            t[int(f[0][3:])] = (v[3] + v[4], sum(v))
    return t


def gate(sec=3.0):
    a = cpu_times(); time.sleep(sec); b = cpu_times()
    idle = {c: (b[c][0] - a[c][0]) / max(1, b[c][1] - a[c][1]) for c in GATE_CPUS}
    return all(v >= 0.95 for v in idle.values()), {c: round(v, 3) for c, v in idle.items()}


def start_loops(co):
    ps = []
    for cmd, cpu in co:
        ps.append(subprocess.Popen(["taskset", "-c", str(cpu), "bash", "-c", f"while true; do {cmd} >/dev/null 2>&1; done"],
                                   start_new_session=True, env=env_for("ossl")))
    return ps


def stop_loops(ps):
    for p in ps:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.wait()


def max_t(js):
    return max((abs(t) for n0, n1, t in js["t_all"] if n0 > 10000), default=None)


def run(it, dry):
    impl, ctx, test, prep, seed = it
    f = OUT / (name(it) + ".result.json")
    if f.exists():
        return "exists"
    cpu, co = CTX[ctx]
    for attempt in range(3):
        ok, idle = gate()
        if ok:
            break
        time.sleep(60)
    rec = {"item": dict(impl=impl, context=ctx, test=test, prep=prep, seed=seed), "gate_before": idle, "gate_ok": ok,
           "host": os.uname().nodename, "loadavg_start": open("/proc/loadavg").read().strip(), "t_start": time.time()}
    if not ok:
        rec["valid"] = False
        f.write_text(json.dumps(rec)); return "gate_fail"
    if dry:
        return "dry"
    ps = start_loops(co)
    time.sleep(2 if co else 0)
    try:
        if test == "identify":
            r = subprocess.run(["taskset", "-c", str(cpu), str(H / "gcm_v1"), "identify", "0", "1", prep],
                               capture_output=True, text=True, env=env_for(impl), timeout=600)
            line = [l for l in r.stdout.splitlines() if l.startswith("{")]
            rec.update(stdout=r.stdout[-2000:], identify=json.loads(line[0]) if line else None, valid=bool(line))
        else:
            pre = OUT / name(it)
            argv = ["taskset", "-c", str(cpu), str(H / "hist_v2"), test, str(N), str(seed), str(pre)] + (["uniform"] if prep == "uniform" else [])
            r = subprocess.run(argv, capture_output=True, text=True, env=env_for(impl), timeout=1800)
            js = json.loads(open(str(pre) + ".json").read())
            rec.update(stdout=r.stdout[-500:], max_t=round(max_t(js), 3), measurements=js["measurements"],
                       seconds=js["seconds"], cpu_end=js.get("cpu_end"), freq_khz_end=js.get("freq_khz_end"),
                       valid="DUDECT_DONE" in r.stdout and js.get("cpu_end") == cpu)
            os.remove(str(pre) + ".hist") if os.path.getsize(str(pre) + ".hist") > 50e6 else None
    finally:
        stop_loops(ps)
    rec["t_end"] = time.time()
    rec["loadavg_end"] = open("/proc/loadavg").read().strip()
    f.write_text(json.dumps(rec))
    return f"max_t={rec.get('max_t')} valid={rec.get('valid')}"


if __name__ == "__main__":
    dry = "--dry" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    for it in menu():
        print(time.strftime("%H:%M:%S"), name(it), run(it, dry), flush=True)
    print("ALL_DONE", flush=True)
