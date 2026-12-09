#!/usr/bin/env python3
"""Markdown tables for REPORT.md from results/*.json -> results/tables.md"""
import json, re, glob, statistics
import camp

R = camp.CAMP / "results"
out = []
P = lambda x: f"{100 * x:.1f}"


def cfgname(c, ol=None):
    a = f"cfg{c[0]:02d}" if isinstance(c[0], int) else c[0]
    return " + ".join([a] + [str(x) for x in c[1:-1]] + [(ol or {}).get(c[-1], c[-1])]).replace("|", "\\|")


A = json.load(open(R / "A_summary.json"))
out.append("#### Table A1\n| scenario | baseline (s) | independent | seq OS→app | seq app→OS | joint (config) |\n|---|---|---|---|---|---|")
W1ol = A["W1"]["os_levels"]
for s in ("W1", "MEM", "CMP", "CRY", "DOM", "W1_old_oracle", "W2_old_oracle"):
    r, ol = A[s], A[s].get("os_levels", W1ol)
    m = r["methods"]
    cell = lambda k: (f"{m[k]['makespan']:.3f} s, +{P(m[k]['improvement_vs_baseline'])} %, gap {P(m[k]['gap_to_joint'])} % "
                      f"[{P(m[k]['boot_gap_ci95'][0])}, {P(m[k]['boot_gap_ci95'][1])}]")
    out.append(f"| {s} | {m['baseline']['makespan']:.3f} ({cfgname(m['baseline']['cfg'], ol)}) | {cell('independent')} | {cell('seq:os>app')} | "
               f"{cell('seq:app>os')} | {m['joint']['makespan']:.3f} s, +{P(m['joint']['improvement_vs_baseline'])} % ({cfgname(m['joint']['cfg'], ol)}) |")
out.append("\n#### Table A1b: configurations chosen\n| scenario | independent | seq OS→app | seq app→OS | joint | critical job (baseline → joint) |\n|---|---|---|---|---|---|")
for s in ("W1", "MEM", "CMP", "CRY", "DOM", "W1_old_oracle", "W2_old_oracle"):
    r, ol = A[s], A[s].get("os_levels", W1ol)
    m = r["methods"]
    out.append(f"| {s} | " + " | ".join(cfgname(m[k]["cfg"], ol) for k in ("independent", "seq:os>app", "seq:app>os", "joint"))
               + f" | {m['baseline']['critical_job']} → {m['joint']['critical_job']} |")
out.append("\n#### Table A2\n| scenario | app share | OS share | app×OS share (noise expectation) | F-test p | partial η² app×OS | largest 2×2 contrast (% of mean, 95 % CI) | distinct best app over OS levels | distinct best OS over app levels | rep CV median / p90 |\n|---|---|---|---|---|---|---|---|---|---|")
for s in ("W1", "MEM", "CMP", "CRY", "DOM", "W1_old_oracle", "W2_old_oracle"):
    r = A[s]
    a = r["anova"]
    ic = r["max_2x2_interaction"]
    out.append(f"| {s} | {P(a['app']['share_of_explained'])} % | {P(a['os']['share_of_explained'])} % | {P(a['appxos']['share_of_explained'])} % ({100 * a['appxos']['noise_expected_share']:.2f} %) | "
               f"{a['appxos']['p']:.1g} | {a['appxos']['partial_eta2']:.2f} | {P(ic['contrast_rel'])} [{P(ic['ci95'][0])}, {P(ic['ci95'][1])}] | "
               f"{len(set(r['best_app_per_os'].values()))} ({', '.join(f'cfg{x:02d}' for x in sorted(set(r['best_app_per_os'].values())))}) | "
               f"{len(set(r['best_os_per_app'].values()))} | {100 * r['rep_cv_median']:.2f} / {100 * r['rep_cv_p90']:.2f} % |")
out.append("\n#### Table A3: best OS policy for each mitigation level (preferred placement depends on the mitigation)\n| scenario | cfg00 | cfg01 | cfg03 | cfg07 | cfg15 |\n|---|---|---|---|---|---|")
for s in ("W1", "MEM", "CMP", "CRY", "DOM"):
    r = A[s]
    out.append(f"| {s} | " + " | ".join(r["os_levels"][r["best_os_per_app"][str(p)]].replace("|", "\\|") for p in camp.P_LEVELS) + " |")
if "W1_replication" in A:
    w = A["W1_replication"]
    out.append(f"\nW1 replication vs. the 2026-11 oracle: {w['n_common']} common pinned cells, Pearson r = {w['pearson_r']:.4f}, median new/old = {w['median_ratio_new_old']:.4f}.")

# B
B = json.load(open(R / "screen_B_upgrade.json"))["builds"]
out.append("\n#### Table B1\n| build | solo (s) | own slowdown with sibling ep / mg / cg / AES | imposed on sibling mg / cg / AES | fastest? |\n|---|---|---|---|---|")
f = lambda e, c, k: f"{e[c][k]:.2f}" if k in e[c] else "–"
for b, e in B.items():
    out.append(f"| {b} | {e['solo']:.3f} | {f(e, 'ep', 'smt_pen')} / {f(e, 'mg', 'smt_pen')} / {f(e, 'cg', 'smt_pen')} / {f(e, 'aes', 'smt_pen')} | "
               f"{f(e, 'mg', 'co_pen')} / {f(e, 'cg', 'co_pen')} / {f(e, 'aes', 'co_pen')} | |")
Bs = json.load(open(R / "screen_B_upgrade.json"))
for k in ("anova_sib_slowdown",):
    a = Bs[k]
    out.append(f"\nB ANOVA on sibling slowdown (time / solo): build {P(a['build']['share_of_explained'])} %, co-runner {P(a['co']['share_of_explained'])} %, "
               f"build×co-runner {P(a['buildxco']['share_of_explained'])} % (noise expectation {100 * a['buildxco']['noise_expected_share']:.2f} %, p = {a['buildxco']['p']:.1g}).")

# C
Cs = json.load(open(R / "screen_C_upgrade.json"))
out.append("\n#### Table C1 (time for 8 GiB, s; ct64 extrapolated from 1 GiB)\n| implementation | solo 1 KiB / 16 KiB / 256 KiB req | 2 threads: SMT siblings / two cores | with sibling P-LFENCE / P-mask / ep.A / mg.A | own SMT slowdown pl / pm / ep / mg | slowdown imposed on P-LFENCE (sibling) |\n|---|---|---|---|---|---|")
for i, e in Cs["impls"].items():
    so = e["solo"]
    g = lambda k: f"{so[k]:.2f}" if so.get(k) else "–"
    if i == "bssl_ct64":
        out.append(f"| {i} | – / {8 * so['r16384']:.0f} (extrap.) / – | – | – | – | {Cs['interference_on_P']['gcc13_L1_cfg00'][i]['t_sib'] / Cs['interference_on_P']['gcc13_L1_cfg00'][i]['t_oth']:.3f} |")
        continue
    ip = Cs["interference_on_P"]["gcc13_L1_cfg00"][i]
    out.append(f"| {i} | {g('r1024')} / {g('r16384')} / {g('r262144')} | {e['t2_sib']:.2f} / {e['t2_oth']:.2f} | "
               + " / ".join(f"{e[c]['t_sib']:.2f}" for c in ("pl", "pm", "ep", "mg")) + " | "
               + " / ".join(f"{e[c]['smt_pen']:.2f}" for c in ("pl", "pm", "ep", "mg")) + f" | {ip['t_sib'] / ip['t_oth']:.3f} |")
a = Cs["anova_sib_time"]
out.append(f"\nC ANOVA on crypto time with a sibling co-runner: impl {P(a['impl']['share_of_explained'])} %, co-runner {P(a['co']['share_of_explained'])} %, "
           f"impl×co-runner {P(a['implxco']['share_of_explained'])} % (noise {100 * a['implxco']['noise_expected_share']:.2f} %, p = {a['implxco']['p']:.1g}). "
           f"Fastest implementation in every condition: {set(Cs['fastest_impl_per_condition'].values())}.")
ri = Cs["interference_on_P"]
out.append("Request size of an OpenSSL co-runner vs. P (sibling) time: " + "; ".join(
    f"{v}: " + ", ".join(f"{k} B {x:.2f} s" for k, x in sorted(ri[v]['ossl_req'].items(), key=lambda kv: int(kv[0]))) for v in ri))

# D
if (R / "D_summary.json").exists():
    D = json.load(open(R / "D_summary.json"))
    out.append("\n#### Table D1 (makespan s, improvement over baseline, gap to full joint [95 % CI])\n| method | " + " | ".join(D) + " |\n|---|" + "---|" * len(D))
    keys = list(D["MIX"]["methods"])
    for k in keys:
        out.append(f"| {k.replace('>', '→')} | " + " | ".join(
            f"{'/'.join(D[e]['methods'][k]['cfg'])}: {D[e]['methods'][k]['makespan']:.3f}, +{P(D[e]['methods'][k]['improvement_vs_baseline'])} %, gap {P(D[e]['methods'][k]['gap_to_joint'])} % [{P(D[e]['methods'][k]['boot_gap_ci95'][0])}, {P(D[e]['methods'][k]['boot_gap_ci95'][1])}]"
            for e in D) + " |")
    out.append("\n#### Table D2 (3-way type-I ANOVA: share of explained SS, noise expectation in parentheses, F-test p)\n| term | " + " | ".join(D) + " |\n|---|" + "---|" * len(D))
    for t in ("app", "crypto", "os", "appxcrypto", "appxos", "cryptoxos", "appxcryptoxos"):
        out.append(f"| {t.replace('x', '×')} | " + " | ".join(
            f"{P(D[e]['anova'][t]['share_of_explained'])} % ({100 * D[e]['anova'][t]['noise_expected_share']:.2f} %), p={D[e]['anova'][t]['p']:.2g}" for e in D) + " |")
    out.append("| rep CV median / p90 | " + " | ".join(f"{100 * D[e]['rep_cv_median']:.2f} / {100 * D[e]['rep_cv_p90']:.2f} %" for e in D) + " |")

# confirmation (winner's curse)
if (R / "confirm_summary.json").exists():
    CF = json.load(open(R / "confirm_summary.json"))
    out.append("\n#### Table CF1: fresh confirmation block (6 interleaved reps per configuration); fresh gap to the joint choice [95 % CI]\n"
               "| scenario | joint: landscape → fresh (drift) | independent | OS-first | app-first | app+OS pair | joint vs. best confirmed | best confirmed |\n|---|---|---|---|---|---|---|---|")
    for s, r in CF.items():
        m = r["methods"]
        d3 = s.startswith("D_")
        pick = lambda k: (f"{P(m[k]['fresh_gap_to_joint'])} % [{P(m[k]['fresh_gap_ci95'][0])}, {P(m[k]['fresh_gap_ci95'][1])}]" if k in m else "–")
        j = m["joint"]
        bc = r["best_confirmed"].split("|", 1)[1].replace("|", "\\|")
        out.append(f"| {s} | {j['landscape']:.3f} → {j['fresh_mean']:.3f} s ({100 * j['drift_vs_landscape']:+.1f} %) | {pick('independent')} | "
                   f"{pick('seq:os>app>crypto' if d3 else 'seq:os>app')} | {pick('seq:app>os>crypto' if d3 else 'seq:app>os')} | {pick('pair:app+os')} | "
                   f"+{P(j['fresh_gap_to_best_confirmed'])} % | {bc} |")

# hardware generalization
rows = {}
for fn in sorted(glob.glob(str(camp.CAMP / "raw/hwgen/*.out"))):
    cpu = fn.rsplit("/", 1)[-1].rsplit("_", 1)[0]
    d = {}
    for l in open(fn):
        if not l.startswith("RES"):
            continue
        name = re.search(r"name=(\S+)", l).group(1)
        if "kind=spectre" in l:
            d.setdefault(name, []).append(int(re.search(r'"elapsed_ns":(\d+)', l).group(1)) / 1e9)
        else:
            m = re.search(r"kat=pass.*?gbps=([\d.]+)", l)
            d.setdefault(name, []).append(float(m.group(1)) if m else float("nan"))
    rows[cpu] = {k: statistics.median(v) for k, v in d.items()}
up = {b: e["solo"] for b, e in B.items()}
up.update({i: 8 * 8 / Cs["impls"][i]["solo"]["r16384"] for i in Cs["impls"] if i != "bssl_ct64"})
up["bssl_ct64"] = 8 / Cs["impls"]["bssl_ct64"]["solo"]["r16384"]
rows = {"coffeelake (Upgrade)": up, **rows}
builds = ["gcc13_L1_cfg00", "icx_lfence", "icx_slh", "icx_slhlf", "gcc13_L1_cfg07", "gcc13_L1_cfg15", "icx_mask"]
out.append("\n#### Table HW1: solo Spectre build time relative to icx_mask (300M iterations; icx_mask absolute in s)\n| CPU | " + " | ".join(builds) + " |\n|---|" + "---|" * len(builds))
for cpu, d in rows.items():
    out.append(f"| {cpu} | " + " | ".join(f"{d[b] / d['icx_mask']:.2f}" if b != "icx_mask" else f"1 ({d[b]:.2f} s)" for b in builds) + " |")
impls = ["ossl", "ossl_noavx", "ipp", "bssl_ni", "bssl_ct64"]
out.append("\n#### Table HW2: AES-128-GCM solo throughput (Gbit/s, 16 KiB requests, 1 thread)\n| CPU | " + " | ".join(impls) + " |\n|---|" + "---|" * len(impls))
for cpu, d in rows.items():
    out.append(f"| {cpu} | " + " | ".join(f"{d[i]:.1f}" for i in impls) + " |")

open(R / "tables.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))
