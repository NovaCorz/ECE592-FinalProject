#!/usr/bin/env python3
"""Pilot evaluator for environment A. The Hazel controller only dispatches over SSH to xworker.py on the lab host.

* Shared measurement cache (results/perf_cache_<env>.jsonl, append-only): each configuration is measured once with REPS
  repetitions and reused by every method (conventional and agentic). Raw trial records: hardware/pilot_raw.jsonl.
* Security experiments (timing test in the deployed context, co-execution probe) are cached by their full spec
  (results/sec_cache_<env>.jsonl). Raw harness and probe outputs are copied to hardware/.
* Host gate (P0): before and after every block of trials, per-CPU busy is sampled for 2 s while none of our trials
  runs. Foreign load > 5 % on any CPU we use -> wait (before) or flag + re-measure (after).
* Hardware ledger: logs/hw_ledger.jsonl (wall time of every dispatched block).
Never overwrites; never measures on the Hazel login node.
"""
import json, pathlib, random, statistics, subprocess, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import space as S  # noqa: E402
import coexec_analyze as CA  # noqa: E402

EXT = pathlib.Path(__file__).resolve().parents[1]
HOSTS = {"ookay": "ookay.ece.ncsu.edu", "upgrade": "upgrade.ece.ncsu.edu"}
REPS = 3
FOREIGN_MAX = 0.05
DUDECT_IMPL = "aesni_v2"  # histogram harness v2 (64 B AES-128-GCM; adds memcpy control and uniform preparation)
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20"]


def jl_append(path, rec):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(rec) + "\n")


def jl_read(path):
    return [json.loads(l) for l in open(path)] if path.exists() else []


class Lab:
    def __init__(self, host="ookay", cores=S.CORES, label="pilot", dry=False):
        self.host, self.cores, self.label, self.dry = host, cores, label, dry
        self.cpus = sorted(c for core in cores for c in core)
        self.env = S.ENV if cores == S.CORES else f"{len(cores)}c"  # separate caches per environment (4c main, 3r reduced)
        self.cache_p = EXT / f"results/perf_cache_{self.env}.jsonl"
        self.sec_p = EXT / f"results/sec_cache_{self.env}.jsonl"
        self.raw_p = EXT / "hardware/pilot_raw.jsonl"
        self.ledger_p = EXT / "logs/hw_ledger.jsonl"
        self.gate_p = EXT / "logs/host_gate.jsonl"
        self.cache = {r["key"]: r for r in jl_read(self.cache_p)}
        self.sec = {r["spec_key"]: r for r in jl_read(self.sec_p)}

    # ------------------------------------------------------------------ host access
    def busy(self):
        code = ("import time,json\ndef s():\n d={}\n for l in open('/proc/stat'):\n  if l.startswith('cpu') and l[3]!=' ':\n"
                "   f=l.split(); v=list(map(int,f[1:])); d[int(f[0][3:])]=(sum(v), v[3]+v[4])\n return d\n"
                "a=s(); time.sleep(2); b=s()\nprint(json.dumps({k:round(1-(b[k][1]-a[k][1])/max(1,b[k][0]-a[k][0]),3) for k in a}))")
        r = subprocess.run(SSH + [HOSTS[self.host], f"cd ~/xl && flock results/.hw.lock python3 -c \"{code}\""],
                           capture_output=True, text=True, timeout=120)
        return {int(k): v for k, v in json.loads(r.stdout).items()}

    def gate(self, when, max_wait_s=3 * 3600):
        t0 = time.time()
        while True:
            b = self.busy()
            hot = {c: v for c, v in b.items() if c in self.cpus and v > FOREIGN_MAX}
            jl_append(self.gate_p, {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "when": when, "busy": b, "ok": not hot})
            if not hot or when == "after":
                return not hot, b
            if time.time() - t0 > max_wait_s:
                raise SystemExit(f"host gate: foreign load on {hot} for > {max_wait_s} s; stopping")
            time.sleep(60)

    def dispatch(self, trials, why, timeout=7200):
        if self.dry:
            raise SystemExit("dry mode: no hardware")
        self.gate("before")
        t0 = time.time()
        r = subprocess.run(SSH + [HOSTS[self.host], "cd ~/xl && XL_LAB=1 flock results/.hw.lock python3 ext/scripts/xworker.py eval"],
                           input=json.dumps({"trials": trials}), capture_output=True, text=True, timeout=timeout)
        wall = time.time() - t0
        if r.returncode:
            jl_append(self.ledger_p, {"t": t0, "why": why, "n": len(trials), "wall_s": wall, "error": r.stderr[-800:]})
            raise RuntimeError(r.stderr[-1500:])
        ok, b = self.gate("after")
        jl_append(self.ledger_p, {"t": t0, "why": why, "n": len(trials), "wall_s": round(wall, 1), "foreign_after": not ok})
        res = json.loads(r.stdout)["results"]
        for x in res:
            x["host_flag"] = not ok
            x["dispatch"] = why
            x["env"] = self.env
            jl_append(self.raw_p, x)
        return res, ok

    def hw_seconds(self):
        return sum(r.get("wall_s", 0) for r in jl_read(self.ledger_p))

    def fetch(self, remote, local):
        local.parent.mkdir(parents=True, exist_ok=True)
        assert not local.exists(), f"refusing to overwrite {local}"
        subprocess.run(["scp", "-q", "-o", "BatchMode=yes", f"{HOSTS[self.host]}:{remote}", str(local)], check=True, timeout=300)

    # ------------------------------------------------------------------ performance evaluations
    @staticmethod
    def rep_summary(x):
        iso = x.get("isolation") or {}
        fixed = [t["name"] for t in x["trial"]["tasks"] if t.get("mode", "fixed") == "fixed"]
        done = {n: max((i["end"] for i in L if "end" in i), default=None) for n, L in (x.get("instances") or {}).items()}
        valid = (x.get("status") == "ok" and not x.get("violations") and x.get("all_ok") and x.get("affinity_ok")
                 and x.get("cookie_ok") and not iso.get("n_affinity_violations") and not iso.get("n_cookie_violations"))
        return {"id": x["id"], "valid": bool(valid), "makespan": x.get("makespan"), "status": x.get("status"),
                "violations": x.get("violations"), "jobs": {n: round(done[n], 3) for n in fixed if done.get(n) is not None},
                "monitor": {"samples": iso.get("samples"), "cross_domain_events": iso.get("n_cross_domain"),
                            "pairs": sorted({f"{e['a']}/{e['b']}" for e in iso.get("cross_domain", [])})[:6],
                            "affinity_violations": iso.get("n_affinity_violations"),
                            "cookie_violations": iso.get("n_cookie_violations")},
                "cookie_ok": x.get("cookie_ok"), "cookies": iso.get("cookies"), "host_flag": x.get("host_flag")}

    def measure(self, cfgs, why, reps=REPS, chunk=8, seed=0):
        """Measure every uncached configuration (reps each, shuffled), store aggregates, return {key: record}."""
        todo = {}
        for c in cfgs:
            k = S.key(c)
            if k not in self.cache and k not in todo:
                todo[k] = c
        trials, stamp = [], time.strftime("%m%d%H%M%S")
        for i, (k, c) in enumerate(todo.items()):
            for r in range(reps):
                t = S.trial(c, f"{self.label}_{stamp}_{i}_r{r}", self.cores)
                t["cfg_key"] = k
                trials.append(t)
        random.Random(seed).shuffle(trials)
        got = {k: [] for k in todo}
        redo = []
        for i in range(0, len(trials), chunk):
            res, ok = self.dispatch(trials[i:i + chunk], why)
            for x in res:
                (got[x["trial"]["cfg_key"]] if ok else redo).append(x)
            print(f"  [{why}] {min(i + chunk, len(trials))}/{len(trials)} trials, hw {self.hw_seconds() / 3600:.2f} h", flush=True)
        if redo:  # foreign load seen right after the block: measure those repetitions again (once)
            again = [dict(x["trial"], id=x["trial"]["id"] + "_redo") for x in redo]
            for i in range(0, len(again), chunk):
                res, ok = self.dispatch(again[i:i + chunk], why + ":redo")
                for x in res:
                    got[x["trial"]["cfg_key"]].append(x)
        for k, xs in got.items():
            reps_ = [self.rep_summary(x) for x in xs]
            ms = [r["makespan"] for r in reps_ if r["valid"]]
            rec = {"key": k, "cfg": json.loads(k), "why": why, "t": time.time(), "reps": reps_, "n_valid": len(ms),
                   "makespan": statistics.median(ms) if ms else None,
                   "spread": (max(ms) - min(ms)) / min(ms) if len(ms) > 1 else None,
                   "jobs": {j: statistics.median(r["jobs"][j] for r in reps_ if r["valid"] and j in r["jobs"])
                            for j in S.JOBS if any(r["valid"] and j in r["jobs"] for r in reps_)},
                   "monitor_events": [r["monitor"]["cross_domain_events"] for r in reps_],
                   "monitor_samples": [r["monitor"]["samples"] for r in reps_],
                   "cookie_ok": all(r["cookie_ok"] for r in reps_), "host_flags": sum(bool(r["host_flag"]) for r in reps_)}
            self.cache[k] = rec
            jl_append(self.cache_p, rec)
        return {S.key(c): self.cache[S.key(c)] for c in cfgs}

    def anchors(self, cfgs, why, seed=0):
        """Repeated reference measurements (not cached as configurations): noise and drift tracking."""
        trials = []
        for i, c in enumerate(cfgs):
            t = S.trial(c, f"{self.label}_anchor_{time.strftime('%m%d%H%M%S')}_{i}", self.cores)
            t["cfg_key"], t["anchor"] = S.key(c), True
            trials.append(t)
        res, ok = self.dispatch(trials, why)
        return [dict(self.rep_summary(x), key=x["trial"]["cfg_key"], t=time.time(), why=why) for x in res]

    # ------------------------------------------------------------------ security experiments
    def _sec_done(self, spec):
        sk = json.dumps(spec, sort_keys=True)
        return sk, self.sec.get(sk)

    def timing(self, cfg, test, param=None, measurements=30_000_000, seed=1, why="sec"):
        """dudect histogram harness in the deployed context: C's slot (CPU set, cookie, domain) runs the harness,
        every other job of the configuration loops for the whole test."""
        assert test in ("key", "pt", "null", "cal", "memcpy")
        spec = {"exp": "timing", "cfg": S.key(cfg), "test": test, "param": param, "measurements": int(measurements),
                "seed": int(seed), "impl": DUDECT_IMPL}
        sk, done = self._sec_done(spec)
        if done:
            return dict(done, cached=True)
        name = f"XP_{self.label}_{time.strftime('%m%d%H%M%S')}_{test}"
        w = f"dudecth:{DUDECT_IMPL}:{test}:{int(measurements)}:{int(seed)}:{name}" + (f":{param}" if param is not None else "")
        tr = S.trial(cfg, name, self.cores, replace={"C": (w, "fixed", 3.0)}, loop_all=True, timeout=1800)
        res, ok = self.dispatch([tr], why)
        x = res[0]
        local = EXT / "hardware/pilot_hist" / f"{name}.json"
        meta = None
        if x.get("status") == "ok" and x.get("all_ok"):
            self.fetch(f"~/xl/security_interactions/results/raw/hist/{name}.json", local)
            meta = json.load(open(local))
        rs = self.rep_summary(x)
        traj = [(c["n"], round(c["max_t"], 2)) for c in meta["chunks"]] if meta else []
        out = {"spec_key": sk, "spec": spec, "name": name, "valid": rs["valid"], "host_flag": not ok,
               "max_t": round(meta["chunks"][-1]["max_t"], 2) if meta else None,
               "measurements": meta["measurements"] if meta else None, "seconds": meta["seconds"] if meta else None,
               "t_at": [traj[i] for i in (9, 19, len(traj) - 1) if i < len(traj)], "ia32cap": meta.get("ia32cap") if meta else None,
               "prep_uniform": meta.get("prep_uniform") if meta else None,
               "monitor": rs["monitor"], "cookie_ok": rs["cookie_ok"], "violations": rs["violations"], "t": time.time()}
        if out["ia32cap"]:
            out["valid"] = False  # S2 path identity only covers default dispatch
        self.sec[sk] = out
        jl_append(self.sec_p, out)
        return out

    def coexec(self, cfg, per_domain=2, seconds=8, with_batch=True, why="sec", rep=0):
        """Co-execution probe: per_domain probes per trust domain, each restricted to its domain's CPU set under the
        configuration's mechanism (same cookie under coresched). with_batch: the configuration's jobs loop meanwhile."""
        assert 2 <= per_domain <= 3 and 2 <= seconds <= 10  # >= 2 per domain: same-domain pairs are the positive control
        spec = {"exp": "coexec", "cfg": S.key(cfg), "per_domain": per_domain, "seconds": seconds, "with_batch": bool(with_batch)}
        if rep:  # independent repetitions (ground truth); agents always use rep 0
            spec["rep"] = rep
        sk, done = self._sec_done(spec)
        if done:
            return dict(done, cached=True)
        jc = S.job_cpus(cfg, self.cores)
        dom_cpus = {d: sorted({c for j, dd in S.JOBS.items() if dd == d for c in jc[j]}) for d in ("A", "B")}
        prefix = f"XQ_{self.label}_{time.strftime('%m%d%H%M%S')}"
        probes = [{"name": f"Q{d}{i}", "domain": d, "workload": f"coexec:{seconds}:{prefix}_{d}{i}", "cpus": dom_cpus[d],
                   "mode": "fixed"} for d in ("A", "B") for i in range(per_domain)]
        if with_batch:
            tr = S.trial(cfg, prefix, self.cores, extra=probes, loop_all=True, timeout=600)
        else:
            tr = {"id": prefix, "sched": "coresched" if cfg["mech"] == "coresched" else "affinity", "tasks": probes, "timeout": 600}
        res, ok = self.dispatch([tr], why)
        x = res[0]
        rawdir = EXT / "hardware/pilot_coexec" / prefix
        rawdir.mkdir(parents=True, exist_ok=False)
        for p in probes:
            self.fetch(f"~/xl/ext/results/coexec/{p['workload'].split(':')[2]}", rawdir / p["workload"].split(":")[2])
        sib = {a: b for a, b in self.cores} | {b: a for a, b in self.cores}
        an = CA.analyze(str(rawdir), prefix, sib)
        rs = self.rep_summary(x)
        out = {"spec_key": sk, "spec": spec, "name": prefix, "valid": rs["valid"], "host_flag": not ok,
               "cross_domain_sibling_coexec_s": round(an["cross_domain_s"], 4),
               "same_domain_sibling_coexec_s": round(an["same_domain_s"], 4), "probes": an["probes"],
               "cross_pairs_with_overlap": an["cross_pairs_with_overlap"], "monitor": rs["monitor"],
               "cookie_ok": rs["cookie_ok"], "violations": rs["violations"], "t": time.time()}
        self.sec[sk] = out
        jl_append(self.sec_p, out)
        return out


if __name__ == "__main__":  # offline self-check of trial construction (no hardware)
    lab = Lab(dry=True)
    sp = S.enumerate_space()
    c = next(x for x in sp if x["mech"] == "pinned" and x["threads"]["E"] == 2)
    tr = S.trial(c, "x", lab.cores, replace={"C": ("dudecth:aesni_v2:cal:1000:1:n:1", "fixed", 3.0)}, loop_all=True)
    assert [t["mode"] for t in tr["tasks"]] == ["fixed" if j == "C" else "loop" for j in S.JOBS]
    assert lab.env == S.ENV and set(lab.cpus) == {x for core in S.CORES for x in core}
    print(S.describe(c), json.dumps(tr)[:300])
