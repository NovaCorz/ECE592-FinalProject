#!/usr/bin/env python3
"""Stage-2 pilot procedures on environment A (designs fixed in PILOT_PROTOCOL.md before any pilot data).
usage: [XL_ENV=3r] pilot.py {p2|p4|p5|check}
  p2  landscape sample: 4c: 240 configurations stratified over mechanism x thread vector x p_cfg class (+ 2 anchors x 5);
      3r: all 352 configurations (exhaustive; + 2 anchors x 8 blocks)
  p4  conventional baselines on the shared cache: random, greedy, model-based; 16 evaluations + free reference;
      seeds interleaved across methods; stops starting new seeds when P4 hardware time exceeds P4_CAP_H
  p5  security ground truth: co-execution probes under coresched with the batch, positive-control sensitivity at the
      best P2 configuration of each mechanism x thread class (2 runs each)
"""
import argparse, json, math, os, pathlib, random, sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import space as S  # noqa: E402
import xagents as A  # noqa: E402

EXT = pathlib.Path(__file__).resolve().parents[1]
SEED = 20261205
PCLASS = lambda p: (p & 1, p >> 1 & 1)  # noqa: E731  p_cfg class = treatment of the two most frequent sites
ANCHORS = [A.REFERENCE, {"p_cfg": 15, "threads": {j: 1 for j in S.VAR}, "mech": "coresched"}]
BUDGET, P4_CAP_H = 16, float(os.environ.get("XL_P4_CAP_H", 1.2))  # 4c driver lowers the cap to protect required P6 runs
SUF = "" if S.ENV == "4c" else "_" + S.ENV  # result-file suffix per environment
BLOCKS = {"4c": (5, 48), "3r": (8, 44), "4x": (5, 48)}[S.ENV]


def R(name):
    """results/<name> with the environment suffix before the extension (4c keeps the registered names)."""
    stem, ext = name.rsplit(".", 1)
    return EXT / f"results/{stem}{SUF}.{ext}"


def extra(c):
    return sum(c["threads"].values()) - len(S.VAR)  # 0, 1, 2 additional OpenMP threads


# ------------------------------------------------------------------ P2
def p2_design():
    rng = random.Random(SEED)
    if S.ENV == "3r":  # reduced space: measure every configuration (the optimum is then known)
        out = S.enumerate_space()
        rng.shuffle(out)
        return out
    if S.ENV == "4x":
        return p2_design_4x(rng)
    vecs = S.thread_vectors()
    classes = sorted({PCLASS(p) for p in range(16)})
    out = []
    for mech in S.MECHS:
        # cells with at least one configuration (4 thread vectors have no pinned layout: 5 A + 3 B threads)
        cells = [(i, cl) for i in range(len(vecs)) for cl in classes if mech != "pinned" or S.layouts(vecs[i])]
        base, rem = divmod(80, len(cells))
        more = set(rng.sample(range(len(cells)), rem))
        for ci, (i, cl) in enumerate(cells):
            th = vecs[i]
            chosen = set()
            for _ in range(base + (ci in more)):
                while True:
                    p = rng.choice([q for q in range(16) if PCLASS(q) == cl])
                    c = {"p_cfg": p, "threads": dict(th), "mech": mech}
                    if mech == "pinned":
                        c["layout"] = rng.choice(S.layouts(th))
                    elif mech == "partition":
                        c["b_cores"] = rng.randint(1, S.NCORES - 1)
                    if S.key(c) not in chosen:
                        chosen.add(S.key(c))
                        out.append(c)
                        break
    assert len(out) == 240 and len({S.key(c) for c in out}) == 240
    rng.shuffle(out)
    return out


def p2_design_4x(rng):
    """4x (PILOT_PROTOCOL.md §14): 48 configurations per scheduling level (pinned, partition, partition+excl,
    coresched, coresched+excl), spread evenly over thread vector x p_class cells; inside a cell p_cfg, layout, b_cores
    and the exclusive job are uniform."""
    vecs, classes, out = S.thread_vectors(), sorted({PCLASS(p) for p in range(16)}), []
    for lev in S.MLEVELS:
        mech, ex = lev.split("+")[0], lev.endswith("+excl")
        cells = [(i, cl) for i in range(len(vecs)) for cl in classes if mech != "pinned" or S.layouts(vecs[i])]
        base, rem = divmod(48, len(cells))
        more = set(rng.sample(range(len(cells)), rem))
        for ci, (i, cl) in enumerate(cells):
            chosen = set()
            for _ in range(base + (ci in more)):
                while True:
                    c = {"p_cfg": rng.choice([q for q in range(16) if PCLASS(q) == cl]), "threads": dict(vecs[i]), "mech": mech}
                    if mech == "pinned":
                        c["layout"] = rng.choice(S.layouts(vecs[i]))
                    elif mech == "partition":
                        c["b_cores"] = rng.randint(1, S.NCORES - (2 if ex else 1))
                    if ex:
                        c["excl"] = rng.choice(S.EXCL)
                    if S.key(c) not in chosen:
                        chosen.add(S.key(c))
                        out.append(c)
                        break
    assert len(out) == 240 and len({S.key(c) for c in out}) == 240 and all(S.validate(c)[0] for c in out)
    rng.shuffle(out)
    return out


def p2(lab):
    design = p2_design()
    dp = R("p2_design.json")
    if dp.exists():
        assert json.loads(dp.read_text()) == design, "design file differs from the registered design"
    else:
        dp.write_text(json.dumps(design))
    nb, bs = BLOCKS
    assert nb * bs == len(design)
    for b in range(nb):
        if all(S.key(c) in lab.cache for c in design[bs * b:bs * (b + 1)]):
            continue  # block completed in an earlier (interrupted) invocation
        anchors = lab.anchors(ANCHORS, f"p2:anchor{b}", seed=b)
        with R("p2_anchors.jsonl").open("a") as f:
            f.writelines(json.dumps(x) + "\n" for x in anchors)
        lab.measure(design[bs * b:bs * (b + 1)], f"p2:block{b}", seed=SEED + b)


# ------------------------------------------------------------------ P4 conventional
def neighbors(c):
    """Single-move neighbours: one p_cfg bit, one job's thread count, mechanism change, b_cores +-1, or one swap of
    two slots in a pinned layout. Invalid or S3-violating results are dropped."""
    out, rng = [], random.Random(S.key(c))
    for s in range(4):
        out.append(dict(c, p_cfg=c["p_cfg"] ^ (1 << s)))
    for j in S.VAR:
        th = dict(c["threads"], **{j: 3 - c["threads"][j]})
        if c["mech"] != "pinned":
            out.append(dict(c, threads=th))
        else:
            L = [list(x) for x in c["layout"]]
            if th[j] > c["threads"][j]:  # add a thread in an idle slot of a compatible core
                for i, core in enumerate(L):
                    for k, slot in enumerate(core):
                        if slot == "-":
                            M = [list(x) for x in L]
                            M[i][k] = j
                            out.append(dict(c, threads=th, layout=M))
            else:
                for i, core in enumerate(L):
                    for k, slot in enumerate(core):
                        if slot == j:
                            M = [list(x) for x in L]
                            M[i][k] = "-"
                            out.append(dict(c, threads=th, layout=M))
    base = {"p_cfg": c["p_cfg"], "threads": c["threads"]}
    if c["mech"] != "coresched":
        out.append(dict(base, mech="coresched"))
    if c["mech"] != "partition":
        out += [dict(base, mech="partition", b_cores=k) for k in range(1, S.NCORES)]
    else:
        out += [dict(base, mech="partition", b_cores=c["b_cores"] + d) for d in (-1, 1)]
    if c["mech"] != "pinned" and S.EXCL:  # 4x: give a domain-A job the exclusive core, change it, or drop it
        plain = {k: v for k, v in c.items() if k != "excl"}
        out += [dict(plain, excl=x) for x in S.EXCL if x != c.get("excl")] + ([plain] if c.get("excl") else [])
    if c["mech"] != "pinned":
        L = S.layouts(c["threads"])
        if L:
            out.append(dict(base, mech="pinned", layout=rng.choice(L)))
    else:
        L = c["layout"]
        pos = [(i, k) for i in range(len(L)) for k in range(2)]
        for a in range(len(pos)):
            for b in range(a + 1, len(pos)):
                (i, k), (m, n) = pos[a], pos[b]
                if i == m:
                    continue
                M = [list(x) for x in L]
                M[i][k], M[m][n] = M[m][n], M[i][k]
                out.append(dict(c, layout=M))
    seen, res = {S.key(c)}, []
    for x in out:
        v, _ = S.validate(x)
        if v and S.key(v) not in seen:
            seen.add(S.key(v))
            res.append(v)
    return res


JS = "".join(S.JOBS)
PAIRS = [(a, b) for i, a in enumerate(JS) for b in JS[i:]]
N_INTER = 4 * len(S.MECHS) + len(S.VAR) * len(S.MECHS)  # trailing interaction columns of features()


def features(c):
    bits = [c["p_cfg"] >> s & 1 for s in range(4)]
    th = [c["threads"][j] - 1 for j in S.VAR]
    mech = [float(c["mech"] == m) for m in S.MECHS]
    bc = [float(c["mech"] == "partition" and c["b_cores"] == k) for k in range(1, S.NCORES)]
    pair = [0.0] * len(PAIRS)
    alone = [0.0] * len(JS)
    if c["mech"] == "pinned":
        for core in c["layout"]:
            x, y = sorted(core)
            if x == "-" and y != "-":
                alone[JS.index(y)] += 1
            elif x != "-":
                a, b = sorted((x, y), key=JS.index)
                pair[PAIRS.index((a, b))] += 1
    ex = [float(c.get("excl") == x and c["mech"] == m) for m in ("partition", "coresched") for x in S.EXCL]  # 4x only
    inter = [b * m for b in bits for m in mech] + [t * m for t in th for m in mech]
    return np.array([1.0] + bits + th + mech + bc + pair + alone + ex + inter)


class Budget(Exception):
    pass


class Search:
    def __init__(self, lab, why):
        self.lab, self.why, self.seen, self.order = lab, why, {}, []

    def f(self, c):
        k = S.key(c)
        if k not in self.seen:
            if len(self.order) >= BUDGET + 1:
                raise Budget
            r = self.lab.measure([c], self.why)[k]
            self.seen[k] = r["makespan"] if r["makespan"] else math.inf
            self.order.append((k, self.seen[k]))
        return self.seen[k]


def random_search(lab, seed):
    s, sp = Search(lab, f"p4:random:{seed}"), S.enumerate_space()
    random.Random(seed).shuffle(sp)
    s.f(A.REFERENCE)
    try:
        for c in sp:
            s.f(c)
    except Budget:
        pass
    return s


def greedy(lab, seed):
    rng, s, sp = random.Random(seed), Search(lab, f"p4:greedy:{seed}"), S.enumerate_space()
    cur = A.REFERENCE
    s.f(cur)
    try:
        while True:
            nb = neighbors(cur)
            rng.shuffle(nb)
            for c in nb:
                if s.f(c) < s.f(cur):
                    cur = c
                    break
            else:
                cur = rng.choice(sp)
    except Budget:
        pass
    return s


def model_based(lab, seed, n_init=4, noise=0.05):
    """Bayesian linear regression on log makespan (main effects + pinned structure + mechanism interactions);
    Thompson sampling over the whole space (as scripts/baselines.py model_based)."""
    rng, s, sp = np.random.default_rng(seed), Search(lab, f"p4:model:{seed}"), S.enumerate_space()
    X_all = np.array([features(c) for c in sp])
    s.f(A.REFERENCE)
    try:
        for i in rng.choice(len(sp), n_init, replace=False):
            s.f(sp[i])
        while True:
            idx = [i for i, c in enumerate(sp) if S.key(c) in s.seen and np.isfinite(s.seen[S.key(c)])]
            X, y = X_all[idx], np.log([s.seen[S.key(sp[i])] for i in idx])
            pv = np.ones(X.shape[1])
            pv[0] = 10
            pv[-N_INTER:] = 0.25
            cov = np.linalg.inv(X.T @ X / noise ** 2 + np.diag(1 / pv))
            mu = cov @ X.T @ (y - np.log(5.0)) / noise ** 2
            w = rng.multivariate_normal(mu, cov)
            for i in np.argsort(X_all @ w):
                if S.key(sp[i]) not in s.seen:
                    s.f(sp[i])
                    break
    except Budget:
        pass
    return s


METHODS = {"random": random_search, "greedy": greedy, "model": model_based}


def p4(lab, seeds=10):
    out = R("p4_conventional.jsonl")
    done = {(r["method"], r["seed"]) for r in A_read(out)}
    h0 = sum(r["hw_s"] for r in A_read(out))
    for seed in range(seeds):
        for m, fn in METHODS.items():
            if (m, seed) in done:
                continue
            if h0 > P4_CAP_H * 3600:
                print(f"P4 hardware cap reached ({h0 / 3600:.2f} h); stopping before {m} seed {seed}")
                return
            t0 = lab.hw_seconds()
            s = fn(lab, seed)
            hw = lab.hw_seconds() - t0
            h0 += hw
            ms = [v for _, v in s.order[1:]]
            rec = {"method": m, "seed": seed, "order": s.order, "best": min(v for _, v in s.order),
                   "best_so_far": [min([s.order[0][1]] + ms[:i + 1]) for i in range(len(ms))], "hw_s": round(hw, 1)}
            with out.open("a") as f:
                f.write(json.dumps(rec) + "\n")
            print(m, seed, "best", round(rec["best"], 3), "hw", round(hw), "s; P4 total", round(h0 / 3600, 2), "h", flush=True)


def A_read(p):
    return [json.loads(l) for l in open(p)] if p.exists() else []


# ------------------------------------------------------------------ P5 ground truth
def p5(lab):
    cache = [r for r in A_read(lab.cache_p) if r["makespan"]]
    design = {S.key(c) for c in json.loads(R("p2_design.json").read_text())}
    p2 = [r for r in cache if r["key"] in design]
    out = R("p5_groundtruth.jsonl")

    def w(rec):
        with out.open("a") as f:
            f.write(json.dumps(rec) + "\n")
    # GT-1: probes under coresched with the real batch looping: best coresched P2 configs of 2 thread classes, 2 reps each
    cs = sorted([r for r in p2 if r["cfg"]["mech"] == "coresched"], key=lambda r: r["makespan"])
    picks = [cs[0]] + [next(r for r in cs if extra(r["cfg"]) != extra(cs[0]["cfg"]))]
    for r in picks:
        for rep in (1, 2):
            x = lab.coexec(r["cfg"], 2, 8, True, why="p5:coexec", rep=rep)
            w({"gt": "GT1", "cfg": r["cfg"], "rep": rep, **{k: v for k, v in x.items() if k != "spec_key"}})
    # GT-2: positive control (cal, uniform prep., 30M) at the best P2 config per mechanism x thread class, 2 runs each
    for mech in S.MECHS:
        base = f"{len(S.JOBS)} threads"
        for tc in (base, f"{len(S.JOBS) + 1}-{len(S.JOBS) + len(S.VAR)} threads"):
            cand = [r for r in p2 if r["cfg"]["mech"] == mech and ((extra(r["cfg"]) == 0) == (tc == base))]
            if not cand:
                continue
            r = min(cand, key=lambda r: r["makespan"])
            for seed in (11, 12):
                x = lab.timing(r["cfg"], "cal", "uniform", 30_000_000, seed, why="p5:timing")
                w({"gt": "GT2", "cfg": r["cfg"], "makespan": r["makespan"], "thread_class": tc, "seed": seed,
                   **{k: v for k, v in x.items() if k != "spec_key"}})
                print("GT2", S.describe(r["cfg"]), seed, x.get("max_t"), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["p2", "p4", "p5", "check"])
    ap.add_argument("--seeds", type=int, default=10)
    a = ap.parse_args()
    if a.step == "check":  # offline self-checks
        d = p2_design()
        print("env", S.ENV, "P2 design:", len(d), {m: sum(c["mech"] == m for c in d) for m in S.MECHS}, "blocks", BLOCKS)
        assert BLOCKS[0] * BLOCKS[1] == len(d) == len({S.key(c) for c in d})
        assert S.validate(A.REFERENCE)[0] and all(S.validate(c)[0] for c in ANCHORS)
        sp = S.enumerate_space()
        nb = [len(neighbors(c)) for c in random.Random(1).sample(sp, 200)]
        print("neighbours per config: min", min(nb), "median", sorted(nb)[100], "max", max(nb))
        F = np.array([features(c) for c in sp])
        print("features", F.shape, "rank", np.linalg.matrix_rank(F), "results suffix", repr(SUF))
        sys.exit()
    import xeval
    lab = xeval.Lab(label=a.step)
    {"p2": lambda: p2(lab), "p4": lambda: p4(lab, a.seeds), "p5": lambda: p5(lab)}[a.step]()
    print("hardware total", round(lab.hw_seconds() / 3600, 2), "h")
