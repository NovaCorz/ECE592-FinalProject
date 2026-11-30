#!/usr/bin/env python3
"""Conventional optimisers with the same measurement budget as the agents.
greedy   : joint coordinate descent over all knobs      random  : joint random search
isolated : each layer optimised separately by greedy descent (others frozen at baseline), then combined"""
import argparse, json, random, time
from common import *


class Ev:
    def __init__(s, target, label, core, budget): s.t, s.l, s.c, s.budget, s.used = target, label, core, budget, 0
    def __call__(s, cfg):
        if s.used >= s.budget: return None
        s.used += 1; return measure(s.t, s.l, s.c, cfg)


def ok(r): return r and not r.get("unavailable") and r["security"] == "PASS"


def greedy(ev, knobs, start, t_start, sp, passes=2):
    cur, t_cur = dict(start), t_start
    for _ in range(passes):
        improved = False
        for k in knobs:
            for v in sp[k]:
                if v == cur[k]: continue
                cand = dict(cur); cand[k] = v; r = ev(cand)
                if r is None: return cur, t_cur
                if ok(r) and r["median_ns"] < t_cur * 0.99: cur, t_cur, improved = cand, r["median_ns"], True
        if not improved: break
    return cur, t_cur


def episode(mid, m, label, core, method, trial, args):
    tool = f"conv_{method}"; out = ROOT / "data" / mid / "workflows" / f"{tool}_{label}_t{trial}"; out.mkdir(parents=True, exist_ok=True)
    target = m["target"]; t0 = time.time(); rng = random.Random(trial); sp = space(mid, label); base = baseline(mid, label)
    base_res = measure(target, label, core, base); used = 0
    if method == "greedy":
        ev = Ev(target, label, core, args.budget); cfg, _ = greedy(ev, KEYS, base, base_res["median_ns"], sp); used = ev.used
    elif method == "random":
        ev = Ev(target, label, core, args.budget); cfg, tb = dict(base), base_res["median_ns"]
        for _ in range(args.budget):
            c = {k: rng.choice(sp[k]) for k in KEYS}; r = ev(c)
            if ok(r) and r["median_ns"] < tb: cfg, tb = c, r["median_ns"]
        used = ev.used
    else:
        cfg = dict(base); per = max(1, (args.budget - 1) // 3)
        for layer, knobs in LAYERS.items():
            ev = Ev(target, label, core, per); c, _ = greedy(ev, knobs, base, base_res["median_ns"], sp); used += ev.used
            for k in knobs: cfg[k] = c[k]
        used += 1
    res = measure(target, label, core, cfg)
    if res.get("unavailable") or res["security"] != "PASS": cfg, res = dict(base), base_res
    rec = {"machine": mid, "label": label, "core": core, "tool": tool, "trial": trial, "model": "-", "mode": method,
           "config": cfg, "security": res["security"], "median_ns": res["median_ns"], "baseline_median_ns": base_res["median_ns"],
           "bench_calls": used, "llm_tokens": 0, "llm_seconds": 0, "wall_seconds": round(time.time() - t0, 1), "finished_by_agent": True}
    (out / "final.json").write_text(json.dumps(rec, indent=2)); print(json.dumps(rec))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", choices=("greedy", "random", "isolated"), required=True)
    ap.add_argument("--machine", default="all"); ap.add_argument("--trial", type=int, default=1); ap.add_argument("--budget", type=int, default=15)
    a = ap.parse_args()
    for mid, m in machines().items():
        if a.machine not in ("all", mid): continue
        for label, core in m["runs"]: episode(mid, m, label, core, a.method, a.trial, a)
