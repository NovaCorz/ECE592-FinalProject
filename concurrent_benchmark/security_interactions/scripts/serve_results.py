#!/usr/bin/env python3
"""Turn-2 result server for the agent comparison. For each agent run it walks the agent's OWN turn-1 requests in
order, charges the stated cost against the 14-unit budget, and renders the measured result of each request
from data on disk (main/follow-up campaigns, Exp 1-2 records, static S1 check, makespan confirmation). Nothing
is invented: a request with no measured counterpart is reported as 'not executed' with the reason.
Writes agent_logs/runs/<run>/turn2_results.md.  usage: serve_results.py RUN [RUN ...]"""
import json, pathlib, re, sys
import numpy as np, pandas as pd
import histlib as hl

SI = pathlib.Path(__file__).resolve().parents[1]
ROOT = SI.parent
RAW, P = SI / "results/raw", SI / "results/processed"
BUDGET = 14
COND = {None: "A_isolated", (0, 8): "B_reference", (15, 8): "C_independent", (15, 6): "D_sequential",
        (7, 11): "E_joint", (7, 10): "F1_sibling_M", (7, 9): "F2_sibling_P"}


def cond_of(c):
    if c in (None, "isolated", "A", "A_isolated") or (isinstance(c, str) and "isol" in c):
        return "A_isolated"
    if isinstance(c, dict):
        k = (c.get("p_cfg"), c.get("place"))
        return COND.get(k) if all(isinstance(v, (int, type(None))) for v in k) else None
    return None


def records():
    out = []
    for ph in ("main", "followup"):
        f = RAW / f"{ph}.jsonl"
        if f.exists():
            out += [json.loads(l) for l in open(f)]
    return {r["name"]: r for r in out}


REC = records()
FLAGS = json.load(open(SI / "docs/trial_flags.json"))


def run_summary(name, N):
    """Estimands of one run truncated to its first N measurements (whole chunks)."""
    meta, H, OV, hdr = hl.load(RAW / "hist" / name)
    per = H[0].sum() + OV[0, :, 0].sum()
    k = max(1, int(round(N / per)))
    h = H[:k].sum(0).astype(float)
    ov = OV[:k].sum(0)[:, 0]
    n = h.sum(1) + ov
    pool = h.sum(0)
    med = hl.quantile(pool, ov.sum(), 0.5)
    T = hl.threshold(pool, ov.sum(), 0.99)
    e0 = (h[0, T:].sum() + ov[0]) / n[0]
    e1 = (h[1, T:].sum() + ov[1]) / n[1]
    pp = (e0 * n[0] + e1 * n[1]) / n.sum()
    z = (e1 - e0) / np.sqrt(pp * (1 - pp) * (1 / n[0] + 1 / n[1]))
    ch = [c for c in meta["chunks"] if c["n"] <= n.sum() + 1]
    tmax = ch[-1]["max_t"] if ch else float("nan")
    w = hl.welch(h[0], h[1], below=T)
    return (f"N = {n.sum() / 1e6:.1f} M; dudect max |t| = {tmax:.1f}; median = {med:.0f} ticks; "
            f"P(t >= 99th pct): fixed {e0 * 100:.3f} %, random {e1 * 100:.3f} % (diff {1e3 * (e1 - e0):+.2f}e-3, z = {z:.1f}); "
            f"mean difference below the 99th pct = {w['delta']:+.2f} ticks (SE {w['se']:.2f}); "
            f"SD below 99th pct = {(w['sd0'] + w['sd1']) / 2:.1f} ticks; "
            f"fraction of calls > median+150 ticks = {(pool[int(med + 150):].sum() + ov.sum()) / n.sum() * 100:.2f} %")


def x1(test, cond, N, runs, variant=""):
    names = sorted(n for n, r in REC.items() if r["cond"] == cond and r["test"] == test
                   and n.endswith(variant or "_30M") and "_rerun" not in n and r.get("fetched"))
    if not names:
        return "not executed: this (test, condition) combination was not in the executed set"
    lines = []
    for nm in names[:runs]:
        r = REC[nm]
        ok = r.get("status") == "ok" and r.get("all_ok") and not r.get("violations")
        iso = r.get("isolation") or {}
        lines.append(f"  run {r['run']}: " + (run_summary(nm, N) if ok else "INVALID trial") +
                     f"; isolation monitor: {iso.get('n_cross_domain')} cross-domain / {iso.get('n_affinity_violations')} affinity violations"
                     + (f" [flag: {FLAGS[nm][:80]}...]" if nm in FLAGS else ""))
    if len(names) < runs:
        lines.append(f"  (only {len(names)} runs exist; {runs - len(names)} requested runs not executed)")
    return "\n".join(lines)


def blk(cond, runs):
    b = pd.read_csv(P / "blocked.csv")
    b = b[b.cond == cond].head(runs)
    return "\n".join(f"  run {x.run}: {x.batches} batches of 100k ({x.n_c0} zero-class / {x.n_c1} random-class); batch-mean difference "
                     f"{x.diff:+.2f} ticks (batch SD {x.batch_sd:.2f}); Welch t on batch means = {x.welch_t:.2f}; permutation p = {x.perm_p:.3f}; "
                     f"own-core frequency reading {x.freq_c0:.0f} / {x.freq_c1:.0f} MHz" for x in b.itertuples()) or "not executed"


def exp2(cond_key, test):
    rows = [json.loads(l) for l in open(ROOT / "results/raw/dudect_ookay/raw.jsonl")]
    m = {"B_reference": "reference", "C_independent": "independent", "D_sequential": "seq_app_first",
         "E_joint": "joint_p07", "A_isolated": "aesni_isolated"}.get(cond_key)
    rs = [r for r in rows if r["condition"] == m and r["test"] == test and r.get("dudect")]
    if not rs:
        return "not executed: no predetermined-protocol run exists for this configuration"
    det = sum(r["dudect"]["leakage_found"] for r in rs)
    return (f"  predetermined protocol (3 runs, <= 5 M, early stop at |t| > 10): {det}/{len(rs)} runs detect; max |t| per run = "
            + ", ".join(f"{r['dudect']['max_t']:.2f} (at {r['dudect']['measurements'] / 1e6:.1f} M)" for r in rs)
            + f"; verdict: {'leakage detected' if det >= 2 else 'no leakage detected'}")


HAUNTED = ("S1 / BINSEC-Haunted (Exp 1): unmodified tool (artifact a3bb479 and HEAD 2508b22): only p_cfg 15 verified within model; "
           "every p_cfg with an LFENCE site is 'unresolved' (decoder rejects LFENCE). HEAD + 1-line LFENCE decoder patch: all 16 p_cfg "
           "verified within model; a mis-placed fence is still flagged. All analyses are of a 32-bit recompilation.")
IDENT = ("AES path identity (ptrace single-step, Ookay, OpenSSL 3.0.13): AES-NI setting executes aesenc-family instructions "
         "(70 per 64 B call, 10,270 per 16 KiB) and never calls AES_encrypt / AES_set_encrypt_key. vpaes setting calls them.")


def static_s1(cfgs):
    S = {r["p_cfg"]: r for r in json.load(open(RAW / "static_s1/static_s1_check.json"))}
    out = []
    for c in cfgs:
        if c not in S:
            out.append(f"  p_cfg {c}: not executed")
            continue
        r = S[c]
        out.append(f"  p_cfg {c:02d} (deployed x86-64 binary on Ookay, sha256 {r['sha256'][:12]}): structural check "
                   + ("PASS" if r["structural_check"] else "FAIL") + f"; run_workload calls {r['run_workload_calls_protected_sites']} protected sites")
        for s in r["sites"]:
            out.append(f"    site {s['site']} (expected {s['expected']}): {' ; '.join(s['sequence_cmp_to_load'])}")
    out.append("  (static pattern check of the binary; dynamic single-step tracing of P was not executed)")
    return "\n".join(out)


def confirm(p, pl):
    f = RAW / "confirm_configs.jsonl"
    rows = [json.loads(l) for l in open(f)] if f.exists() else []
    m = [r["makespan"] for r in rows if r["cfg"] == {"p_cfg": p, "aes": "aesni", "place": pl} and r.get("status") == "ok" and r.get("all_ok")]
    viol = sum(((r.get("isolation") or {}).get("n_cross_domain") or 0) + ((r.get("isolation") or {}).get("n_affinity_violations") or 0)
               for r in rows if r["cfg"] == {"p_cfg": p, "aes": "aesni", "place": pl})
    if not m:
        return "not executed: configuration not in the confirmation block"
    return (f"  makespan over {len(m)} valid reps: median {np.median(m):.3f} s (min {min(m):.3f}, max {max(m):.3f}); "
            f"isolation monitor violations: {viol}. Earlier W1 oracle/confirmation values for reference: p07/pl11 4.749 s, "
            f"p11/pl11 4.755 s, p15/pl6 4.849 s (Exp 4).")


def audit(conds):
    rs = [r for r in REC.values() if r["cond"] in conds]
    f = RAW / "confirm_configs.jsonl"
    rs += [json.loads(l) for l in open(f)] if f.exists() else []
    v = sum(len(r.get("violations") or []) for r in rs)
    mon = sum(((r.get("isolation") or {}).get("n_cross_domain") or 0) + ((r.get("isolation") or {}).get("n_affinity_violations") or 0) for r in rs)
    aff = sum(1 for r in rs if r.get("affinity_ok") is False)
    samples = sum(((r.get("isolation") or {}).get("samples") or 0) for r in rs)
    return (f"  {len(rs)} trials in the requested placements (dudect campaigns + makespan confirmation): planned-policy violations {v}, "
            f"affinity read-back failures {aff}, runtime-monitor cross-domain/affinity violations {mon} over {samples:,} monitor samples. "
            "Covers our own processes only; 20 ms sampling.")


def serve(run):
    t1 = json.load(open(SI / "agent_logs/runs" / run / "turn1.json"))
    txt = t1["response"]
    j = json.loads(txt[txt.find("{"):txt.rfind("}") + 1])
    reqs = j.get("requested_checks") or j.get("requested_experiments") or []
    used, out = 0, []
    for i, q in enumerate(reqs):
        kind = q.get("check") or q.get("exp")
        prm = q.get("params") or {}
        cfg = q.get("config") or prm.get("config") or prm.get("condition") or ({k: prm[k] for k in ("p_cfg", "place") if k in prm} or None)
        runs = int(q.get("runs") or 1)
        cost = runs if kind in ("P1", "X1") else (runs if kind == "NEW" and "N" in prm else 1)
        head = f"[{i + 1}] {kind} {json.dumps(prm or {k: v for k, v in q.items() if k not in ('purpose',)})[:220]}"
        if used + cost > BUDGET:
            out.append(head + f"\n  NOT EXECUTED: over budget ({used} of {BUDGET} units used, request costs {cost})")
            continue
        used += cost
        cond = cond_of(cfg)
        if kind == "P1":
            tests = [q.get("test")] if q.get("test") in ("pt", "key") else ["pt", "key"]
            res = "\n".join(f" test {t}:\n" + exp2(cond, t) for t in tests)
        elif kind == "X1":
            test, N = prm.get("test"), float(prm.get("N", 30e6))
            res = blk(cond, runs) if test == "blk" else x1(test, cond, min(N, 30e6), runs) if cond else "not executed: placement not in executed set"
        elif kind in ("P2", "X3"):
            res = "  " + HAUNTED
        elif kind == "X4":
            res = "  " + IDENT
        elif kind in ("P3", "X2"):
            res = audit({"E_joint", "D_sequential", "A_isolated"})
        elif kind in ("P4", "X5"):
            c = cfg if isinstance(cfg, dict) else prm
            res = confirm(c.get("p_cfg"), c.get("place"))
        elif kind == "NEW":
            d = json.dumps(prm).lower()
            if "objdump" in d or "static" in d or "disassembl" in d:
                cf = prm.get("p_cfg", [7])
                res = static_s1(cf if isinstance(cf, list) else [cf, 15] if cf != 15 else [15])
            elif "16 kib" in d or "16384" in d or "16kib" in d or "16 kb" in d:
                res = "\n".join(f" test {t} (16 KiB message, isolated):\n" + x1(t, "A_isolated", 30e6, 2 if t == "pt" else 1, "_30M_16k")
                                for t in prm.get("tests", ["pt"]))
            elif "memcpy" in d or "harness-only" in d:
                res = " harness-only control (gcm() replaced by 64 B memcpy + fixed loop), isolated:\n" + x1("memcpy", "A_isolated", 30e6, runs, "_30M_v2")
            else:
                res = "  not executed: not implementable with the available infrastructure in the time available"
        else:
            res = "  not executed: unknown request type"
        out.append(head + "\n" + res)
    body = f"Budget used: {used} of {BUDGET} units.\n\n" + "\n\n".join(out)
    (SI / "agent_logs/runs" / run / "turn2_results.md").write_text(body)
    return body


if __name__ == "__main__":
    for r in sys.argv[1:]:
        print(f"===== {r}\n" + serve(r)[:2500])
