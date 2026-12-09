#!/usr/bin/env python3
"""Experiments B and C screen analysis -> results/screen_<B|C>_<host>.json
Metrics (means over valid repetitions):
  t_meas      elapsed of the measured (fixed) job
  t_co        mean elapsed of the co-runner's COMPLETED loop instances (killed instances excluded)
  smt_pen     t(sib)/t(oth) for the measured job; co_pen the same for the co-runner (oth = other physical core,
              which still shares the LLC and memory, so it isolates the SMT-sharing component)
  smt_eff     1/smt_pen + 1/co_pen: combined progress rate of the pair on one core relative to each having its own core
usage: analyze_screens.py HOST"""
import json, sys
import numpy as np
import camp, factorial as F
import importlib.util, pathlib
_sp = importlib.util.spec_from_file_location("cscreen", pathlib.Path(__file__).with_name("screen.py"))
screen = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(screen)  # extended_experiment/scripts/screen.py would shadow a plain import

HOST = sys.argv[1] if len(sys.argv) > 1 else "upgrade"


def load(exp):
    D = {}
    for x in camp.XE.jl_read(camp.CAMP / f"raw/{exp}_screen_{HOST}.jsonl"):
        if not camp.valid(x):
            continue
        k = x["trial"]["ckey"]
        meas = next(t["name"] for t in x["trial"]["tasks"] if t["mode"] == "fixed")
        tm = x["instances"][meas][0]["elapsed"]
        tc = [i["elapsed"] for i in x["instances"].get("X", []) if i.get("ok") and not i.get("killed")]
        out = x["instances"][meas][0].get("tail", "")
        D.setdefault(k, []).append({"t": tm, "co": tc, "tail": out})
    return D


def m(D, k):
    return float(np.mean([r["t"] for r in D[k]])) if k in D else None


def mco(D, k):
    v = [t for r in D.get(k, []) for t in r["co"]]
    return float(np.mean(v)) if v else None


def pair(D, prefix):
    s, o = f"{prefix}|sib", f"{prefix}|oth"
    r = {"t_sib": m(D, s), "t_oth": m(D, o), "co_sib": mco(D, s), "co_oth": mco(D, o)}
    if r["t_sib"] and r["t_oth"]:
        r["smt_pen"] = r["t_sib"] / r["t_oth"]
    if r["co_sib"] and r["co_oth"]:
        r["co_pen"] = r["co_sib"] / r["co_oth"]
    if "smt_pen" in r and "co_pen" in r:
        r["smt_eff"] = 1 / r["smt_pen"] + 1 / r["co_pen"]
    return r


def B():
    D = load("B")
    out = {"builds": {}}
    for b in screen.SPEC_B:
        e = {"solo": m(D, f"{b}|solo"), "checksums": sorted({r["tail"].split('"checksum":')[-1].strip(" }\n") for r in D.get(f"{b}|solo", [])})}
        for c in screen.CO_B:
            e[c] = pair(D, f"{b}|{c}")
        out["builds"][b] = e
    # build x co-runner interaction on the measured time when sharing the core (sibling), via the factorial ANOVA
    L = {(b, c): [r["t"] for r in D[f"{b}|{c}|sib"]] for b in screen.SPEC_B for c in screen.CO_B if f"{b}|{c}|sib" in D}
    lay = [("build", screen.SPEC_B), ("co", list(screen.CO_B))]
    if L:
        out["anova_sib_time"] = F.anova(L, lay)
        Lp = {(b, c): [r["t"] / out["builds"][b]["solo"] for r in D[f"{b}|{c}|sib"]] for b, c in L if out["builds"][b]["solo"]}
        out["anova_sib_slowdown"] = F.anova(Lp, lay)
        out["best_partner_per_build"] = {b: max((c for c in screen.CO_B if "smt_eff" in out["builds"][b][c]),
                                                key=lambda c: out["builds"][b][c]["smt_eff"], default=None) for b in screen.SPEC_B}
        out["fastest_build_per_condition"] = {f"{c}|{w}": min((b for b in screen.SPEC_B if f"{b}|{c}|{w}" in D), key=lambda b: m(D, f"{b}|{c}|{w}"))
                                              for c in screen.CO_B for w in ("sib", "oth")}
        out["fastest_build_per_condition"]["solo"] = min((b for b in screen.SPEC_B if f"{b}|solo" in D), key=lambda b: m(D, f"{b}|solo"))
    return out


def C():
    D = load("C")
    out = {"impls": {}}
    for i in screen.IMPLS:
        e = {"solo": {k.split("|")[1]: m(D, k) for k in D if k.startswith(f"{i}|") and k.endswith("|t1|solo")},
             "t2_sib": m(D, f"{i}|r16384|t2|sib"), "t2_oth": m(D, f"{i}|r16384|t2|oth"),
             "digests": sorted({r["tail"].split("digest=")[-1].strip()[:16] for k in D if k.startswith(f"{i}|") for r in D[k] if "digest=" in r["tail"]})}
        for c in ("pl", "pm", "ep", "mg"):
            e[c] = pair(D, f"{i}|r16384|t1|{c}")
        out["impls"][i] = e
    out["interference_on_P"] = {}
    for v in ("gcc13_L1_cfg00", "gcc13_L1_cfg15"):
        out["interference_on_P"][v] = {i: pair(D, f"{v}|co={i}|r16384") for i in screen.IMPLS}
        out["interference_on_P"][v]["ossl_req"] = {r: m(D, f"{v}|co=ossl|r{r}|sib") for r in (1024, 16384, 262144)}
        out["interference_on_P"][v]["ossl_req"]["16384"] = m(D, f"{v}|co=ossl|r16384|sib")
    L = {(i, c): [r["t"] for r in D[f"{i}|r16384|t1|{c}|sib"]] for i in screen.IMPLS for c in ("pl", "pm", "ep", "mg") if f"{i}|r16384|t1|{c}|sib" in D}
    if L:
        out["anova_sib_time"] = F.anova(L, [("impl", [i for i in screen.IMPLS if any(k[0] == i for k in L)]), ("co", ["pl", "pm", "ep", "mg"])])
        out["fastest_impl_per_condition"] = {f"{c}|{w}": min((i for i in screen.IMPLS if f"{i}|r16384|t1|{c}|{w}" in D), key=lambda i: m(D, f"{i}|r16384|t1|{c}|{w}"))
                                             for c in ("pl", "pm", "ep", "mg") for w in ("sib", "oth")}
    return out


if __name__ == "__main__":
    res = {"B": B(), "C": C()}
    for k, v in res.items():
        json.dump(v, open(camp.CAMP / f"results/screen_{k}_{HOST}.json", "w"), indent=1)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk.startswith(("fastest", "best"))} for k, v in res.items()}, indent=1))
