#!/usr/bin/env python3
"""Conventional optimizers on a replayed categorical landscape (PROTOCOL.md, Experiment C).
Ported from scripts/baselines.py (main experiment) to any layers x levels grid. Same rules as the agents:
the reference (conservative baseline) row is free; 16 further distinct evaluations; an evaluation returns the recorded
median makespan and per-job medians; scoring uses the landscape mean.
usage: baselines_grid.py ENV [ENV ...]   -> results/baselines_<ENV>.json"""
import itertools, json, random, sys

import numpy as np

import replay as R

BUDGET = 16
SEEDS = range(1, 21)


class Budget(Exception):
    pass


class Env:
    def __init__(self, name):
        self.S = S = R.Space(name)
        self.layers = S.e["layers"]
        self.names = [l for l, _ in self.layers]
        land = R.load_landscape(S.e)
        self.rec = {k: R.record(v, k) for k, v in land.items()}
        self.cells = sorted(self.rec)
        self.base = tuple(S.e["base"][l] for l in self.names)
        self.oracle = min(r["mean"] for r in self.rec.values())

    def sibling(self, cell, j):
        """j's SMT partner under the cell's OS level: a job name, None (alone) or 'float' (partition/coresched)."""
        o = self.S.oslv[cell[self.names.index("os")]]
        if o["kind"] != "pinned":
            return "float"
        for g in o["cores"]:
            if j in g:
                return next((x for x in g if x != j), None)


class Search:
    """Evaluation bookkeeping: ordered distinct evaluations; observed = recorded median."""

    def __init__(self, env, budget=BUDGET):
        self.env, self.budget, self.order = env, budget, []
        self.seen = {env.base: env.rec[env.base]["makespan"]}  # free reference row

    def f(self, cell):
        if cell not in self.seen:
            if len(self.order) >= self.budget:
                raise Budget()
            self.order.append(cell)
            self.seen[cell] = self.env.rec[cell]["makespan"]
        return self.seen[cell]

    def jobs(self, cell):
        return self.env.rec[cell]["jobs"]

    def incumbent(self):
        return min(self.seen, key=self.seen.get)


def with_level(cell, i, v):
    c = list(cell)
    c[i] = v
    return tuple(c)


def opt_layer(s, cur, i, rng, cap=None):
    """Exhaustive over layer i's levels (seeded order) with the other layers at cur; returns the best cell."""
    best = cur
    s.f(cur)
    lv = list(s.env.layers[i][1])
    rng.shuffle(lv)
    for v in lv:
        if cap is not None and len(s.order) >= cap:
            break
        c = with_level(cur, i, v)
        if s.f(c) < s.f(best):
            best = c
    return best


def m_independent(s, rng, order=None):
    picks = [opt_layer(s, s.env.base, i, rng)[i] for i in range(len(s.env.layers))]
    s.f(tuple(picks))


def m_sequential(s, rng, order):
    cur = s.env.base
    for name in order:
        cur = opt_layer(s, cur, s.env.names.index(name), rng)


def m_random(s, rng, order=None):
    c = list(s.env.cells)
    rng.shuffle(c)
    for x in c:
        s.f(x)


def m_coordinate(s, rng, order=None):
    cur = s.env.base
    while True:
        before = cur
        for i in range(len(s.env.layers)):
            cur = opt_layer(s, cur, i, rng)
        if cur == before:
            break
    m_random(s, rng)  # converged: spend the rest of the budget at random (as the original's budget accounting)


def neighbors(env, c):
    return [with_level(c, i, v) for i, (_, lv) in enumerate(env.layers) for v in lv if v != c[i]]


def m_greedy(s, rng, order=None):
    cur = s.env.base
    while True:
        nb = neighbors(s.env, cur)
        rng.shuffle(nb)
        for c in nb:
            if s.f(c) < s.f(cur):
                cur = c
                break
        else:
            cur = rng.choice([c for c in s.env.cells if c not in s.seen] or s.env.cells)


def features(env, c):
    oh = [[1.0 if c[i] == v else 0.0 for v in lv] for i, (_, lv) in enumerate(env.layers)]
    x = [1.0] + [a for o in oh for a in o]
    n_main = len(x)
    for i, j in itertools.combinations(range(len(oh)), 2):
        x += [a * b for a in oh[i] for b in oh[j]]
    return np.array(x), n_main


def m_model(s, rng, order=None, n_init=6, noise=0.05):
    """Bayesian linear regression on log makespan, main effects + all pairwise interactions; Thompson sampling."""
    env, nrng = s.env, np.random.default_rng(rng.randrange(2 ** 31))
    X_all = np.array([features(env, c)[0] for c in env.cells])
    n_main = features(env, env.cells[0])[1]
    for i in nrng.choice(len(env.cells), n_init - 1, replace=False):
        s.f(env.cells[i])
    pv = np.ones(X_all.shape[1])
    pv[0], pv[n_main:] = 10.0, 0.25
    while True:
        idx = [i for i, c in enumerate(env.cells) if c in s.seen]
        X, y = X_all[idx], np.log([s.seen[env.cells[i]] for i in idx])
        A = X.T @ X / noise ** 2 + np.diag(1 / pv)
        cov = np.linalg.inv(A)
        w = nrng.multivariate_normal(cov @ X.T @ y / noise ** 2, (cov + cov.T) / 2)
        for i in np.argsort(X_all @ w):
            if env.cells[i] not in s.seen:
                s.f(env.cells[i])
                break


OWN = {"P": "app", "C": "crypto"}


def m_critical(s, rng, order=None):
    """Architecture-informed critical-path search (port of baselines.critical_path): from the incumbent take the job that
    finishes last; try OS levels that change its SMT partner (alone first), then its own knob (P: app, C: crypto), then
    its partner's knob; next-slowest job if exhausted; random unevaluated neighbour as escape."""
    env = s.env
    oi = env.names.index("os")
    while True:
        inc = s.incumbent()
        t = s.jobs(inc)
        prop = None
        for j in sorted(t, key=t.get, reverse=True):
            cur_sib = env.sibling(inc, j)
            pl = [with_level(inc, oi, o) for o in env.layers[oi][1] if env.sibling(with_level(inc, oi, o), j) != cur_sib]
            rng.shuffle(pl)
            pl.sort(key=lambda c: env.sibling(c, j) is not None)
            own = [with_level(inc, env.names.index(OWN[j]), v) for v in env.layers[env.names.index(OWN[j])][1]] if OWN.get(j) in env.names else []
            rng.shuffle(own)
            sib = cur_sib if cur_sib in OWN and OWN[cur_sib] in env.names else None
            sk = [with_level(inc, env.names.index(OWN[sib]), v) for v in env.layers[env.names.index(OWN[sib])][1]] if sib else []
            rng.shuffle(sk)
            cand = [c for c in pl + own + sk if c not in s.seen]
            if cand:
                prop = cand[0]
                break
        if prop is None:
            nb = [c for c in neighbors(env, inc) if c not in s.seen] or [c for c in env.cells if c not in s.seen]
            prop = rng.choice(nb)
        s.f(prop)


def run_method(env, fn, seed, order=None, budget=BUDGET):
    s = Search(env, budget)
    try:
        fn(s, random.Random(seed), order)
    except Budget:
        pass
    return s


def summarize(env, s):
    """Trajectory: best-so-far (by observed median; scored by landscape mean) after each evaluation."""
    seen, traj = {env.base: env.rec[env.base]["makespan"]}, []
    for c in s.order:
        seen[c] = env.rec[c]["makespan"]
        b = min(seen, key=seen.get)
        traj.append(env.rec[b]["mean"])
    b = min(seen, key=seen.get)
    return {"n_evals": len(s.order), "traj_mean": traj, "final": list(b), "final_mean": env.rec[b]["mean"],
            "final_gap": env.rec[b]["mean"] / env.oracle - 1}


def methods(env):
    m = {"random": (m_random, None), "coordinate": (m_coordinate, None), "greedy": (m_greedy, None),
         "model_based": (m_model, None), "critical_path": (m_critical, None), "independent": (m_independent, None)}
    for o in itertools.permutations(env.names):
        m["seq:" + ">".join(o)] = (m_sequential, o)
    return m


def main(envs):
    for name in envs:
        env = Env(name)
        out = {"env": name, "oracle": env.oracle, "base": list(env.base), "base_mean": env.rec[env.base]["mean"],
               "n_cells": len(env.cells), "budget": BUDGET, "methods": {}}
        for k, (fn, order) in methods(env).items():
            out["methods"][k] = {"matched": [summarize(env, run_method(env, fn, sd, order)) for sd in SEEDS]}
            if k == "independent" or k.startswith("seq:"):  # natural exhaustive-per-layer budget
                nat = run_method(env, fn, 1, order, budget=10 ** 6)
                out["methods"][k]["natural"] = summarize(env, nat)
        json.dump(out, open(R.FC / f"results/baselines_{name}.json", "w"), indent=1)
        print(f"== {name}: {len(env.cells)} cells, oracle {env.oracle:.3f}, baseline {out['base_mean']:.3f}")
        for k, v in out["methods"].items():
            g = [x["final_gap"] for x in v["matched"]]
            at = lambda n: np.mean([x["traj_mean"][min(n, len(x["traj_mean"])) - 1] / env.oracle - 1 for x in v["matched"]])
            nat = f"  natural: {v['natural']['n_evals']} evals gap {100 * v['natural']['final_gap']:.1f}%" if "natural" in v else ""
            print(f"   {k:22s} gap@4 {100 * at(4):5.1f}%  @8 {100 * at(8):5.1f}%  @16 {100 * np.mean(g):5.1f}%  (worst {100 * max(g):.1f}%){nat}")


def selfcheck():
    env = Env("DMEM")
    for k, (fn, order) in methods(env).items():
        s = run_method(env, fn, 3, order)
        assert 1 <= len(s.order) <= BUDGET and len(set(s.order)) == len(s.order) and env.base not in s.order, k
    s = run_method(env, m_sequential, 1, ("app", "crypto", "os"), budget=10 ** 6)
    assert len(s.order) == sum(len(lv) - 1 for _, lv in env.layers), len(s.order)  # natural budget of a sequential method
    print("baselines_grid selfcheck pass")


if __name__ == "__main__":
    selfcheck() if sys.argv[1:] == ["selfcheck"] else main(sys.argv[1:])
