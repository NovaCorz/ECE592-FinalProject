"""Conventional optimization baselines over the joint space (problem.py), equal evaluation budget.

Layers: 'spectre' (p_cfg, 16), 'aes' (2), 'place' (12).
Within-layer search used by independent/sequential/coordinate methods:
  spectre: best-improvement bit-flip local search from the current value (4 neighbours per step)
  aes:     try the other implementation
  place:   exhaustive over the 12 placements (or until the layer's sub-budget runs out)
"""
import itertools, random

import numpy as np

import problem
from evaluator import BudgetExhausted

LAYERS = ["spectre", "aes", "place"]


class Search:
    def __init__(self, ev):
        self.ev, self.seen, self.jobs = ev, {}, {}

    def f(self, cfg, why):
        k = problem.key(cfg)
        if k not in self.seen:
            s = self.ev.evaluate(dict(cfg), why)
            self.seen[k] = s["makespan"] if s.get("valid") else float("inf")
            reps = [r["jobs"] for r in s.get("reps", []) if r.get("valid")]
            self.jobs[k] = {j: float(np.median([r[j] for r in reps])) for j in problem.JOBS} if reps else None
        return self.seen[k]

    def opt_layer(self, base, layer, cap, why):
        """Optimize one layer holding the others at `base`. Returns best cfg. Spends <= cap new evals."""
        best, fb = dict(base), self.f(base, why)
        start = self.ev.used
        if layer == "aes":
            c = dict(best, aes="vpaes" if best["aes"] == "aesni" else "aesni")
            if self.f(c, why) < fb:
                best = c
        elif layer == "place":
            for k in range(len(problem.PLACEMENTS)):
                if self.ev.used - start >= cap:
                    break
                c = dict(base, place=k)
                if self.f(c, why) < self.f(best, why):
                    best = c
        else:
            improved = True
            while improved and self.ev.used - start < cap:
                improved = False
                cur = best
                for s in range(4):
                    if self.ev.used - start >= cap:
                        break
                    c = dict(cur, p_cfg=cur["p_cfg"] ^ (1 << s))
                    if self.f(c, why) < self.f(best, why):
                        best, improved = c, True
        return best


def independent(ev, seed=0):
    """Each layer optimized alone with the other layers at the reference; combine; evaluate combo."""
    s, ref = Search(ev), dict(problem.REFERENCE)
    s.f(ref, "reference")
    caps = {"aes": 1, "place": 11, "spectre": ev.budget - 1 - 1 - 11 - 1}
    picks = {L: s.opt_layer(ref, L, caps[L], f"independent:{L}") for L in ("aes", "place", "spectre")}
    combo = {"p_cfg": picks["spectre"]["p_cfg"], "aes": picks["aes"]["aes"], "place": picks["place"]["place"]}
    s.f(combo, "independent:combined")
    return combo


def sequential(ev, order, seed=0):
    s, cur = Search(ev), dict(problem.REFERENCE)
    s.f(cur, "reference")
    caps = {"aes": 1, "place": 11, "spectre": ev.budget - 1 - 1 - 11}
    for L in order:
        cur = s.opt_layer(cur, L, caps[L], f"sequential:{'>'.join(order)}:{L}")
    return cur


def coordinate(ev, seed=0):
    s, cur = Search(ev), dict(problem.REFERENCE)
    s.f(cur, "reference")
    try:
        while True:
            before = problem.key(cur)
            for L in ("spectre", "aes", "place"):
                cur = s.opt_layer(cur, L, ev.budget, f"coordinate:{L}")
            if problem.key(cur) == before:  # converged: spend remaining budget nowhere else
                break
    except BudgetExhausted:
        pass
    return min((c for c in problem.space() if problem.key(c) in s.seen), key=lambda c: s.seen[problem.key(c)])


def random_search(ev, seed=0):
    s = Search(ev)
    sp = problem.space()
    random.Random(seed).shuffle(sp)
    s.f(problem.REFERENCE, "reference")
    for c in sp:
        s.f(c, "random")
    return None


def place_neighbors(k):
    """Placements reachable by moving or swapping one job between cores."""
    def norm(cores):
        return sorted(tuple(sorted(c)) for c in cores if c)
    canon = {str(norm(c)): i for i, c in enumerate(problem.PLACEMENTS)}
    cur = [list(c) for c in problem.PLACEMENTS[k]]
    out = set()
    for i, j in itertools.permutations(range(len(cur) + 1), 2):
        cores = [list(c) for c in cur] + [[]]
        for a in list(cores[i]):
            moved = [list(c) for c in cores]
            moved[i].remove(a); moved[j].append(a)
            n = canon.get(str(norm(moved)))
            if n is not None and n != k:
                out.add(n)
            for b in list(cores[j]):
                sw = [list(c) for c in cores]
                sw[i].remove(a); sw[j].remove(b); sw[i].append(b); sw[j].append(a)
                n = canon.get(str(norm(sw)))
                if n is not None and n != k:
                    out.add(n)
    return sorted(out)


def neighbors(c):
    out = [dict(c, p_cfg=c["p_cfg"] ^ (1 << s)) for s in range(4)]
    out.append(dict(c, aes="vpaes" if c["aes"] == "aesni" else "aesni"))
    out += [dict(c, place=k) for k in place_neighbors(c["place"])]
    return out


def greedy(ev, seed=0):
    """First-improvement hill climbing over joint single-move neighbours, random restarts."""
    rng, s = random.Random(seed), Search(ev)
    cur = dict(problem.REFERENCE)
    s.f(cur, "reference")
    try:
        while True:
            nb = neighbors(cur)
            rng.shuffle(nb)
            for c in nb:
                if s.f(c, "greedy") < s.f(cur, "greedy"):
                    cur = c
                    break
            else:
                cur = rng.choice(problem.space())  # local optimum: restart
    except BudgetExhausted:
        pass


def features(c):
    """One-hot main effects + cross-layer pairwise interactions (interaction-aware model)."""
    bits = [c["p_cfg"] >> s & 1 for s in range(4)]
    aes = [1.0 if c["aes"] == "vpaes" else 0.0]
    pl = [1.0 if c["place"] == k else 0.0 for k in range(len(problem.PLACEMENTS))]
    x = [1.0] + bits + aes + pl
    x += [b * p for b in bits for p in pl] + [aes[0] * p for p in pl] + [aes[0] * b for b in bits]
    x += [bits[i] * bits[j] for i in range(4) for j in range(i + 1, 4)]
    return np.array(x)


def model_based(ev, seed=0, n_init=6, alpha=1.0, noise=0.05):
    """Bayesian linear regression on log-makespan with interaction features; Thompson sampling."""
    rng = np.random.default_rng(seed)
    s, sp = Search(ev), problem.space()
    X_all = np.array([features(c) for c in sp])
    s.f(problem.REFERENCE, "reference")
    for i in rng.choice(len(sp), n_init - 1, replace=False):
        s.f(sp[i], "model_based:init")
    try:
        while True:
            done = [(i, s.seen[problem.key(c)]) for i, c in enumerate(sp) if problem.key(c) in s.seen]
            idx = [i for i, v in done if np.isfinite(v)]
            y = np.log([dict(done)[i] for i in idx])
            X = X_all[idx]
            # prior: main effects variance 1, interactions variance 0.25 (shrink interactions)
            pv = np.ones(X.shape[1]); pv[1 + 4 + 1 + 12:] = 0.25; pv[0] = 10
            A = X.T @ X / noise ** 2 + np.diag(1 / (alpha * pv))
            cov = np.linalg.inv(A)
            mu = cov @ X.T @ (y - 0) / noise ** 2
            w = rng.multivariate_normal(mu, cov)
            pred = X_all @ w
            for i in np.argsort(pred):
                if problem.key(sp[i]) not in s.seen:
                    s.f(sp[i], "model_based:thompson")
                    break
    except BudgetExhausted:
        pass


# ---------------------------------------------------------------- information-matched baselines (Experiment 5)
# Both receive what the full-information LLM receives: makespan AND each job's completion time, plus the
# structural workload knowledge in the problem statement (which knob changes which job; placement table).

def sibling(cfg, j):
    for core in problem.PLACEMENTS[cfg["place"]]:
        if j in core:
            return next((x for x in core if x != j), None)


OWN_KNOB = {"P": "p_cfg", "C": "aes"}


def knob_moves(c, j):
    if OWN_KNOB.get(j) == "p_cfg":
        return [dict(c, p_cfg=c["p_cfg"] ^ (1 << s)) for s in range(4)]
    if OWN_KNOB.get(j) == "aes":
        return [dict(c, aes="vpaes" if c["aes"] == "aesni" else "aesni")]
    return []


def critical_path(ev, seed=0):
    """Critical-path-aware local search. From the incumbent, take the job that finishes last and try,
    in order: (1) legal placement moves that change that job's SMT sibling (alone first),
    (2) the job's own knob (p_cfg bits for P, aes for C), (3) the knob of its current sibling.
    Ties are broken randomly (seeded). If every candidate for the slowest job is exhausted, move to the
    next-slowest job; if all are exhausted, restart from a random unevaluated neighbour."""
    rng, s = random.Random(seed), Search(ev)
    s.f(problem.REFERENCE, "reference")
    try:
        while True:
            inc = min((c for c in problem.space() if problem.key(c) in s.seen and np.isfinite(s.seen[problem.key(c)])),
                      key=lambda c: s.seen[problem.key(c)])
            times = s.jobs[problem.key(inc)]
            proposal = None
            for j in sorted(times, key=times.get, reverse=True):
                pl = [dict(inc, place=k) for k in place_neighbors(inc["place"])
                      if sibling(dict(inc, place=k), j) != sibling(inc, j)]
                rng.shuffle(pl)
                pl.sort(key=lambda c: sibling(c, j) is not None)  # 'alone' first
                own = knob_moves(inc, j); rng.shuffle(own)
                sib = sibling(inc, j)
                sk = knob_moves(inc, sib) if sib else []; rng.shuffle(sk)
                cand = [c for c in pl + own + sk if problem.key(c) not in s.seen]
                if cand:
                    proposal, why = cand[0], f"critical_path:{j}"
                    break
            if proposal is None:
                nb = [c for c in neighbors(inc) if problem.key(c) not in s.seen] or \
                     [c for c in problem.space() if problem.key(c) not in s.seen]
                proposal, why = rng.choice(nb), "critical_path:escape"
            s.f(proposal, why)
    except BudgetExhausted:
        pass


JOB_LIST = list(problem.JOBS)


def job_features(c, j):
    """Per-job features: own knob, identity of the SMT sibling, the sibling's knob, own-knob x sibling,
    and the placement (global L3/DRAM contention)."""
    bits = [c["p_cfg"] >> s & 1 for s in range(4)]
    vp = 1.0 if c["aes"] == "vpaes" else 0.0
    sib = sibling(c, j)
    sib1h = [1.0 if sib == x else 0.0 for x in JOB_LIST + [None]]
    own_bits = bits if j == "P" else [0] * 4
    own_vp = [vp if j == "C" else 0.0]
    sib_bits = bits if sib == "P" else [0] * 4
    sib_vp = [vp if sib == "C" else 0.0]
    cross = [b * s_ for b in own_bits + own_vp for s_ in sib1h]
    pl = [1.0 if c["place"] == k else 0.0 for k in range(len(problem.PLACEMENTS))]
    return np.array([1.0] + own_bits + own_vp + sib1h + sib_bits + sib_vp + cross + pl, dtype=float)


def model_perjob(ev, seed=0, n_init=6, noise=0.05):
    """Interaction-aware model-based optimizer using per-job completion times: one Bayesian linear
    regression per job on log(job time); predicted makespan = max over jobs; Thompson sampling."""
    rng = np.random.default_rng(seed)
    s, sp = Search(ev), problem.space()
    F = {j: np.array([job_features(c, j) for c in sp]) for j in JOB_LIST}
    s.f(problem.REFERENCE, "reference")
    for i in rng.choice(len(sp), n_init - 1, replace=False):
        s.f(sp[i], "model_perjob:init")
    try:
        while True:
            idx = [i for i, c in enumerate(sp) if s.jobs.get(problem.key(c))]
            pred = np.full(len(sp), -np.inf)
            for j in JOB_LIST:
                X = F[j][idx]
                y = np.log([s.jobs[problem.key(sp[i])][j] for i in idx])
                pv = np.ones(X.shape[1]); pv[0] = 10
                A = X.T @ X / noise ** 2 + np.diag(1 / pv)
                cov = np.linalg.inv(A)
                mu = cov @ X.T @ y / noise ** 2
                w = rng.multivariate_normal(mu, (cov + cov.T) / 2)
                pred = np.maximum(pred, F[j] @ w)
            for i in np.argsort(pred):
                if problem.key(sp[i]) not in s.seen:
                    s.f(sp[i], "model_perjob:thompson")
                    break
    except BudgetExhausted:
        pass


METHODS = {
    "independent": independent,
    "seq_app_first": lambda ev, seed=0: sequential(ev, ["spectre", "aes", "place"], seed),
    "seq_sched_first": lambda ev, seed=0: sequential(ev, ["place", "aes", "spectre"], seed),
    "coordinate": coordinate,
    "random": random_search,
    "greedy": greedy,
    "model_based": model_based,
    "critical_path": critical_path,
    "model_perjob": model_perjob,
}


if __name__ == "__main__":  # offline self-check against a synthetic objective (no hardware)
    class Fake:
        def __init__(self, budget):
            self.budget, self.used, self.history = budget, 0, []
        def evaluate(self, cfg, why=""):
            if self.used >= self.budget:
                raise BudgetExhausted()
            self.used += 1
            m = 5 + bin(cfg["p_cfg"]).count("0") * 0.3 + (cfg["place"] % 5) * 0.2 + (cfg["aes"] == "vpaes") * 2
            self.history.append({"cfg": cfg, "makespan": m, "valid": True})
            jobs = {j: m * (0.6 + 0.08 * i) for i, j in enumerate(problem.JOBS)}
            return {"valid": True, "makespan": m, "reps": [{"valid": True, "jobs": jobs}]}
    assert all(len(place_neighbors(k)) > 0 for k in range(12))
    for name, fn in METHODS.items():
        ev = Fake(24)
        try:
            fn(ev, seed=1)
        except BudgetExhausted:
            pass
        assert 1 <= ev.used <= 24, (name, ev.used)
        print(f"{name:16s} used={ev.used:2d} best={min(h['makespan'] for h in ev.history):.2f}")
    print("baseline self-check pass")
