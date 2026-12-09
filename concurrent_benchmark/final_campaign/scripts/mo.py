#!/usr/bin/env python3
"""Multi-objective reanalysis (PROTOCOL.md Amendment 3, "MO") of the exhaustive landscapes:
Ookay A (W1, CMP, DOM, MEM, CRY: app x OS), Ookay D (MIX, CMP, MEM: app x crypto x OS), Upgrade U (app x crypto x OS).
Per repetition: makespan, mean completion, 1/WS_ref, 1/WS_same, max slowdown, s per GiB of C (all minimized; WS and
throughput are reported back in their natural, maximized form). Methods/ANOVA: expansion_campaign factorial.py.
-> results/mo_summary.json ; usage: mo.py [A] [D] [U]"""
import itertools, json, statistics, sys

import numpy as np

import ux  # registers U scenarios; also imports fc/camp

camp, FC = ux.camp, ux.FC
sys.path.insert(0, str(FC.parent / "expansion_campaign/scripts"))
import factorial as F  # noqa: E402

EXP = FC.parent / "expansion_campaign"
OBJ = ["makespan", "mean_ct", "inv_ws_ref", "inv_ws_same", "max_slowdown", "c_s_per_gib"]
MAXIMIZED = {"inv_ws_ref": "WS_ref", "inv_ws_same": "WS_same", "c_s_per_gib": "crypto GiB/s"}


def completions(x):
    return {n: max(i["end"] for i in v if "end" in i) for n, v in x["instances"].items()}


def c_gib(w):
    k, *a = w.split(":")
    return {"aes": lambda: int(a[1]) / 1024, "aead": lambda: int(a[1]) / 1024}[k]()


def objectives(x, solo_own, solo_ref):
    """solo_own/solo_ref: {role: s} or None (WS/MS unavailable)."""
    T = completions(x)
    cw = next(t["workload"] for t in x["trial"]["tasks"] if t["name"] == "C")
    o = {"makespan": max(T.values()), "mean_ct": statistics.mean(T.values()), "c_s_per_gib": T["C"] / c_gib(cw)}
    if solo_own:
        o["inv_ws_ref"] = 1 / sum(solo_ref[j] / T[j] for j in T)
        o["inv_ws_same"] = 1 / sum(solo_own[j] / T[j] for j in T)
        o["max_slowdown"] = max(T[j] / solo_own[j] for j in T)
    return o


# ---------------------------------------------------------------- landscapes -> {name: dict(layers, base, L{obj: {cfg: [..]}}, host)}
def iso_ookay():
    t = {}
    for x in camp.XE.jl_read(FC.parent / "results/raw/opt_ookay/isolated.jsonl"):
        if x.get("status") == "ok" and x.get("all_ok"):
            t.setdefault(x["trial"]["tasks"][0]["workload"], []).append(x["makespan"])
    return {k: statistics.mean(v) for k, v in t.items()}


def land_A():
    iso, out = iso_ookay(), {}
    for s in ("W1", "CMP", "DOM", "MEM", "CRY"):
        jobs, oss = camp.SCEN[s], list(camp.os_levels(s))
        wl = lambda j, p: jobs[j][1].format(p=p, **camp.PARAMS)
        ok = all(wl(j, p) in iso for j in jobs for p in camp.P_LEVELS)
        L = {}
        for x in camp.XE.jl_read(EXP / "raw/A.jsonl"):
            if x["trial"]["scen"] != s or not camp.valid(x):
                continue
            p = x["trial"]["cfg"]["app"]
            own = {j: iso[wl(j, p)] for j in jobs} if ok else None
            ref = {j: iso[wl(j, 0)] for j in jobs} if ok else None
            for k, v in objectives(x, own, ref).items():
                L.setdefault(k, {}).setdefault((p, x["trial"]["cfg"]["os"]), []).append(v)
        out["A_" + s] = dict(host="Ookay i7-7700 (Kaby Lake, 4C/8T)", layers=[("app", camp.P_LEVELS), ("os", oss)], base=(0, "part2"), L=L,
                             ws_note="Ookay standalone 2026-11-28 (isolated.jsonl)" if ok else "no matching standalone runs")
    return out


def land_D():
    lv = json.load(open(EXP / "results/D_levels.json"))
    layers = [("app", lv["app"]), ("crypto", lv["crypto"]), ("os", lv["os"])]
    out = {}
    for x in camp.XE.jl_read(EXP / "raw/D.jsonl"):
        if not camp.valid(x):
            continue
        c = x["trial"]["cfg"]
        d = out.setdefault("D_" + x["trial"]["scen"][2:], dict(host="Ookay i7-7700 (Kaby Lake, 4C/8T)", layers=layers,
                                                                base=tuple(lv["baseline"][k] for k in ("app", "crypto", "os")), L={},
                                                                ws_note="no Ookay standalone runs of spec2/aead_bench"))
        for k, v in objectives(x, None, None).items():
            d["L"].setdefault(k, {}).setdefault((c["app"], c["crypto"], c["os"]), []).append(v)
    for n in list(out):  # CORRECTIONS §7: 256 KiB changes message structure; equivalent-request-size variant (16 KiB only)
        e = dict(out[n], layers=[layers[0], ("crypto", [c for c in lv["crypto"] if c.endswith("@16384")]), layers[2]])
        e["L"] = {k: {c: v for c, v in L.items() if c[1].endswith("@16384")} for k, L in out[n]["L"].items()}
        out[n + "_16K"] = e
    return out


def solo_U():
    t = {}
    for x in camp.XE.jl_read(FC / "raw/U.jsonl"):
        s = x["trial"]["scen"]
        if s.startswith("U_SOLO_") and camp.valid(x):
            j, c = s[7:], x["trial"]["cfg"]
            t.setdefault((j, c.get("app") or c.get("crypto")), []).append(x["makespan"])
    return {k: statistics.mean(v) for k, v in t.items()}


def land_U():
    solo = solo_U()
    layers = [("app", ux.APP), ("crypto", ux.CRYPTO), ("os", list(ux.OS))]
    base = tuple(ux.BASE[k] for k in ("app", "crypto", "os"))
    L = {}
    for x in camp.XE.jl_read(FC / "raw/U.jsonl"):
        if x["trial"]["scen"] != "U" or not camp.valid(x):
            continue
        c = x["trial"]["cfg"]
        lvl = {"P": c["app"], "C": c["crypto"], "E": None, "M": None}
        blv = {"P": base[0], "C": base[1], "E": None, "M": None}
        have = all((j, lvl[j]) in solo and (j, blv[j]) in solo for j in lvl)
        own = {j: solo[(j, lvl[j])] for j in lvl} if have else None
        ref = {j: solo[(j, blv[j])] for j in lvl} if have else None
        for k, v in objectives(x, own, ref).items():
            L.setdefault(k, {}).setdefault((c["app"], c["crypto"], c["os"]), []).append(v)
    return {"U": dict(host="Upgrade i7-8700 (Coffee Lake), 2 SMT cores / 4 threads", layers=layers, base=base, L=L,
                      ws_note="Upgrade standalone runs interleaved with the factorial", solo={f"{j}|{l}": v for (j, l), v in solo.items()})}


# ---------------------------------------------------------------- analysis
def analyze(d):
    layers, base = d["layers"], d["base"]
    ncell = int(np.prod([len(l[1]) for _, l in [(0, x) for x in layers]]))
    res = {"host": d["host"], "ws_note": d["ws_note"], "baseline": list(base), "objectives": {}}
    if "solo" in d:
        res["solo"] = d["solo"]
    for k in OBJ:
        L = d["L"].get(k)
        if not L or len(L) < ncell:
            continue
        f = F.means(L)
        ev = F.evaluate(L, layers, base)
        an = F.anova(L, layers)
        r = {"n_cells": len(L), "methods": ev, "anova": {t: {q: s.get(q) for q in ("share_of_explained", "noise_expected_share", "p", "df")}
                                                        for t, s in an.items() if t != "_resid"}, "r2": an["_resid"]["r2"]}
        if k in MAXIMIZED:
            r["natural"] = {m: 1 / v["makespan"] for m, v in ev.items()}
        if len(layers) == 3:
            cr = [t for t in r["anova"] if "crypto" in t]
            r["crypto_relevance"] = {
                "anova_share_crypto_terms": sum(r["anova"][t]["share_of_explained"] for t in cr),
                "noise_expected_share_crypto_terms": sum(r["anova"][t]["noise_expected_share"] for t in cr),
                "crypto_terms_p": {t: r["anova"][t]["p"] for t in cr},
                "pair_app_os_gap": ev["pair:app+os"]["gap_to_joint"], "pair_app_os_gap_ci95": ev["pair:app+os"]["boot_gap_ci95"],
                "joint_crypto": ev["joint"]["cfg"][1], "joint_crypto_is_baseline": ev["joint"]["cfg"][1] == base[1],
                "crypto_range_at_joint_app_os": max(f[c] for c in f if c[0] == ev["joint"]["cfg"][0] and c[2] == ev["joint"]["cfg"][2])
                / min(f[c] for c in f if c[0] == ev["joint"]["cfg"][0] and c[2] == ev["joint"]["cfg"][2]) - 1}
        res["objectives"][k] = r
    # cross-objective regret: what the joint optimum of objective a costs on objective b
    J = {k: tuple(v["methods"]["joint"]["cfg"]) for k, v in res["objectives"].items()}
    means = {k: F.means(d["L"][k]) for k in res["objectives"]}
    res["cross_regret"] = {a: {b: means[b][J[a]] / means[b][J[b]] - 1 for b in J} for a in J}
    return res


def tables(out):
    """results/mo_tables.md: Table M1 (methods per objective) and M2 (crypto relevance)."""
    O = [("makespan", "makespan"), ("mean_ct", "mean CT"), ("inv_ws_ref", "WS_ref"), ("inv_ws_same", "WS_same"),
         ("max_slowdown", "max slowdown"), ("c_s_per_gib", "crypto GiB/s")]
    nm = lambda n: n.replace("A_", "").replace("D_", "D-") + (" (Upgrade)" if n == "U" else "")
    t = ["**Table M1.** Gap to the joint optimum of each objective (%, bootstrap 95 % CI). [measured landscapes, reanalysed]", "",
         "| landscape | objective | baseline | independent | sequential (best–worst order) | app+OS only (crypto at baseline) |", "|---|---|---|---|---|---|"]
    for n, r in out.items():
        for k, lab in O:
            o = r["objectives"].get(k)
            if not o:
                continue
            m = o["methods"]
            g = lambda x: 100 * m[x]["gap_to_joint"]
            ci = lambda x: f"[{100 * m[x]['boot_gap_ci95'][0]:.1f}, {100 * m[x]['boot_gap_ci95'][1]:.1f}]"
            sq = sorted(g(x) for x in m if x.startswith("seq:"))
            pa = f"{g('pair:app+os'):.1f} {ci('pair:app+os')}" if "pair:app+os" in m else "–"
            t.append(f"| {nm(n)} | {lab} | {g('baseline'):.1f} | {g('independent'):.1f} {ci('independent')} | {sq[0]:.1f}–{sq[-1]:.1f} | {pa} |")
    t += ["", "**Table M2.** Crypto relevance on three-layer landscapes: ANOVA share of all terms involving crypto (noise "
          "expectation), gap of app+OS-only optimization to full joint, crypto level of the joint optimum.", "",
          "| landscape | objective | crypto terms share (noise) | app+OS-only gap | joint crypto level |", "|---|---|---|---|---|"]
    for n, r in out.items():
        for k, lab in O:
            c = r["objectives"].get(k, {}).get("crypto_relevance")
            if c:
                t.append(f"| {nm(n)} | {lab} | {100 * c['anova_share_crypto_terms']:.1f} % ({100 * c['noise_expected_share_crypto_terms']:.1f} %) | "
                         f"{100 * c['pair_app_os_gap']:.1f} % [{100 * c['pair_app_os_gap_ci95'][0]:.1f}, {100 * c['pair_app_os_gap_ci95'][1]:.1f}] | "
                         f"{c['joint_crypto']}{' (baseline)' if c['joint_crypto_is_baseline'] else ''} |")
    open(FC / "results/mo_tables.md", "w").write("\n".join(t) + "\n")


def main():
    which = sys.argv[1:] or ["A", "D", "U"]
    lands = {}
    for w in which:
        lands.update({"A": land_A, "D": land_D, "U": land_U}[w]())
    p = FC / "results/mo_summary.json"
    out = json.load(open(p)) if p.exists() else {}
    for name, d in lands.items():
        if not d["L"]:
            continue
        out[name] = analyze(d)
        r = out[name]
        print(f"== {name} [{r['host']}] base {'/'.join(map(str, r['baseline']))}  ({r['ws_note']})")
        for k, v in r["objectives"].items():
            m = v["methods"]
            seqs = [x for x in m if x.startswith("seq:")]
            pairs = [x for x in m if x.startswith("pair:")]
            g = lambda x: 100 * m[x]["gap_to_joint"]
            line = (f"   {k:13s} joint {'/'.join(map(str, m['joint']['cfg'])):38s} base→joint {100 * m['baseline']['gap_to_joint']:5.1f}%  indep {g('independent'):5.1f}%  "
                    f"seq {min(map(g, seqs)):4.1f}–{max(map(g, seqs)):4.1f}%")
            if pairs:
                line += "  pairs " + " ".join(f"{x[5:]}={g(x):.1f}%" for x in pairs)
            print(line)
            if "crypto_relevance" in v:
                c = v["crypto_relevance"]
                print(f"      crypto: anova share {100 * c['anova_share_crypto_terms']:.1f}% (noise {100 * c['noise_expected_share_crypto_terms']:.1f}%)  "
                      f"app+os-only gap {100 * c['pair_app_os_gap']:.1f}% CI [{100 * c['pair_app_os_gap_ci95'][0]:.1f},{100 * c['pair_app_os_gap_ci95'][1]:.1f}]  "
                      f"joint crypto {c['joint_crypto']}  crypto range at joint app/os {100 * c['crypto_range_at_joint_app_os']:.1f}%")
    json.dump(out, open(p, "w"), indent=1, default=str)
    tables(out)


if __name__ == "__main__":
    main()
