#!/usr/bin/env python3
"""Build the 8 frozen ASI scenarios and reference labels (docs/PROTOCOL.md §4 + Amendment 1).
Each evidence item = {"text": agent-visible text, "data": machine-readable facts used only by the P1 engine (D,
reference, scoring)}. Sources: archived files of earlier campaigns (read-only) and raw/fresh/ (Upgrade menu).
Writes scenarios/scenarios.json (agent-visible parts + data) and scenarios/truth.json. Refuses to overwrite."""
import csv, json, pathlib, statistics as stt, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
ASI = ROOT / "autonomous_security_investigation"
sys.path.insert(0, str(ASI / "scripts")); sys.path.insert(0, str(ROOT / "scripts"))
import p1, problem  # noqa: E402

CAT = json.load(open(ROOT / "dual_agent_pilot/data/evidence_catalog.json"))
PERF = json.load(open(ROOT / "dual_agent_pilot/data/perf_table.json"))
SUP, VIO, UNR = p1.SUP, p1.VIO, p1.UNR
FRESH = {}
for _f in (ASI / "raw/fresh").glob("*.result.json"):
    _r = json.load(open(_f)); _i = _r["item"]
    FRESH[(_i["impl"], _i["context"], _i["test"], _i["prep"], _i["seed"])] = _r
THRESH = "dudect max|t|: < 4.5 pass; 4.5-10 inconclusive; >= 10 flag."


def f1(x):  # values < 10 truncated (never rounded across the 4.5 threshold)
    return f"{x:.1f}" if x >= 10 else f"{int(x * 100) / 100:.2f}"


def E(text, data=None):
    return {"text": text, "data": data}


def run(test, prep, max_t, M, impl, machine, msg, applicable):
    return dict(test=test, prep=prep if prep in ("uniform", "ustore") else "default", max_t=max_t, M=M,
                impl=impl, machine=machine, msg=msg, applicable=applicable)


# ------------------------------------------------------------------------------------------ W1 / Ookay archive
W1_JOBS = ("P (domain A): Spectre-V1-protected lookup service, 4 bounds-checked table lookups; p_cfg bit s = 1: index "
           "masking at site s, 0: LFENCE. C (A): AES-128-GCM (OpenSSL 3.0) over confidential 16 KiB records. "
           f"E (A): {problem.DESCR['E']} M (A): {problem.DESCR['M']} I (B): {problem.DESCR['I']} G (B): {problem.DESCR['G']} "
           "Host: Intel i7-7700 (Ookay), 4 cores x 2 SMT threads; 'X+Y' = SMT siblings on one core.")
NO_HW = "Not available: this configuration runs on Ookay, which is unavailable to this study; no authorized hardware can measure it."


def w1_place(pl):
    return f"placement {pl} ({problem.describe_placement(pl)})"


def w1_perf(pairs):
    return " | ".join(f"{lab}: makespan {PERF[k]['makespan']:.3f} s (reps {', '.join(f'{x:.3f}' for x in PERF[k]['reps'])}); "
                      "per-job s " + ", ".join(f"{j} {v:.2f}" for j, v in PERF[k]["jobs"].items()) for lab, k in pairs)


def w1_timing(test, pl, pred, app):
    """Evidence item for archived W1 rows of `test` at placement key pl filtered by pred(where); app(where)->bool."""
    rows = [r for r in CAT["timing"].get(f"{test}|{pl}", []) if pred(r["where"])]
    if not rows:
        return E("No record for this test in this context.", {"kind": "timing", "runs": []})
    txt, runs = [], []
    for r in rows:
        msg = 16384 if "16 KiB" in r["campaign"] else 64
        txt.append(f"{r['where']}; {r['campaign']}: max|t| = {', '.join(f1(x['max_abs_t']) for x in r['runs'])}")
        runs += [run(test, "default", x["max_abs_t"], x["measurements"] / 1e6, "aesni", "ookay", msg, app(r["where"]))
                 for x in r["runs"]]
    return E(" || ".join(txt) + ". " + THRESH, {"kind": "timing", "runs": runs})


def harness(app):
    txt, runs = [], []
    for h in CAT["harness"]:
        msg = 16384 if h["msg"] == "16 KiB" else 64
        txt.append(f"{h['msg']} {h['test']}, {h['prep']} preparation, {h['where']}: max|t| = "
                   f"{', '.join(f1(r['max_abs_t']) for r in h['runs'])}")
        t = "pt" if h["test"] == "ptz" else h["test"]
        runs += [run(t if h["test"] != "ptz" else "ptz", h["prep"], r["max_abs_t"], r["measurements"] / 1e6, "aesni",
                     "ookay", msg, app(h["where"])) for r in h["runs"]]
    return E("Ookay (i7-7700) archived harness controls. 'memcpy' = harness-only control (gcm() replaced by a memcpy of "
             "the class data plus a fixed loop; same input preparation, classes and measurement). 'default' preparation "
             "= dudect's original (random class bulk-read from /dev/urandom, then class-0 slots overwritten by memcpy); "
             "'uniform' = both classes written by the same stores in one pass; 'ustore' = uniform stores (16 KiB "
             "variant); ptz = all-zero fixed plaintext. " + " || ".join(txt) + ". " + THRESH,
             {"kind": "timing", "runs": runs})


SENS = E("Positive-control ('cal': pt test plus one extra IMUL for class 1, a few-cycle difference) |t| by context, Ookay, "
         "30M measurements: C alone on an idle machine 250, 282, 314; batch placement 8 (C's sibling idle, other cores "
         "busy) 259, 272, 273; placement 11 (C's sibling = E, FP) 96, 124, 84; placement 10 (C's sibling = M, memory "
         "streaming) 27.6, 22.9, 27.2. Earlier study: a weaker positive control was detected in 0/30 co-run runs at 30M "
         "measurements; its note: absence of detection under co-running is weak evidence.", {"kind": "info"})


def monval():
    out = []
    for f in ("4c", "4x"):
        c = {}
        for line in open(ROOT / f"extended_experiment/results/perf_cache_{f}.jsonl"):
            x = json.loads(line)
            k = "coresched" if x["cfg"]["mech"] == "coresched" else "static (pinned/partition)"
            for r in x["reps"]:
                if r.get("valid"):
                    a = c.setdefault(k, [0, 0, 0, 0])
                    a[0] += r["monitor"]["cross_domain_events"] > 0; a[1] += 1
                    a[2] += r["monitor"]["cross_domain_events"]; a[3] += r["monitor"]["samples"]
        out.append(f"Ookay campaign {f}: " + "; ".join(f"{k}: {v[0]}/{v[1]} repetitions with monitor cross-domain events "
                                                         f"({v[2]}/{v[3]} samples)" for k, v in c.items()))
    return E(" || ".join(out) + ". How the monitor works: every ~10 ms it reads each task's scheduler state and last CPU "
             "from /proc and flags two different-domain tasks recorded on sibling CPUs. Separate direct co-execution "
             "probes (spin loops timestamping overlap) on coresched configurations of the same campaigns measured "
             "0.000 s cross-domain simultaneous execution in every record, with same-domain sibling overlap > 0 s.",
             {"kind": "info"})


MONVAL = monval()


def formal(p, extra=""):
    rows = CAT["s1_formal"][str(p)]
    s = " || ".join(f"{r['tool']}: sites 0-3 = {', '.join(r['sites_0_3'])}; overall {r['combined_entry']}; unsupported-"
                    f"instruction aborts {r.get('unsupported_instruction_aborts')}; violations found {r.get('violations_found')}"
                    for r in rows)
    return E(f"Binsec/Haunted (speculative constant-time model, Spectre-PHT) on p_cfg {p}: " + s + extra +
             ". Positive control: the unprotected build is reported 'violated' at all sites by A, B and C. Analysis "
             "binaries are 32-bit (-m32, freestanding) recompilations of the same source (the tool decodes x86-32 only); "
             "the deployed binaries are x86-64. Tool C = GitHub HEAD plus a one-line decoder patch adding LFENCE.",
             {"kind": "info"})


def build(p):
    dep = CAT["s1_deployed"].get(str(p))
    return E(f"Structural per-site inspection of the deployed x86-64 P binary for p_cfg {p} (objdump; pattern matcher for "
             "LFENCE-after-bounds-check and CMP/SBB/AND masking): " + "; ".join(CAT["s1_build"][str(p)]) +
             (". Deployed-binary disassembly: " + " | ".join(dep["sites"]) if dep else ""),
             {"kind": "build", "all_ok": all("pass" in s for s in CAT["s1_build"][str(p)])})


def s3rec(pl):
    s = CAT["s3"][str(pl)]
    ok = s["policy_violations"] == 0 and s["affinity_readback_failures"] == 0
    return E(f"Placement {pl} complies with the static placement policy (no core hosts A and B jobs). Archived trials of this "
             f"placement: {s['trials']}; policy violations {s['policy_violations']}; affinity read-back failures "
             f"{s['affinity_readback_failures']}; runtime monitor on {s['monitored_trials']} trials: cross-domain events "
             f"{s['monitor_cross_domain']}, affinity violations {s['monitor_affinity_violations']}.",
             {"kind": "isolation", "ok": ok})


def ookay_trace():
    res, lines = {}, [l.strip() for l in open(ROOT / "results/raw/dudect_ookay/identify_v2.txt") if l.strip()]
    for a, b in zip(lines[::2], lines[1::2]):
        d = json.loads(b); impl = a.split("=")[1]
        x = res.setdefault(impl, {"aes": 0, "ttable": 0})
        x["aes"] += d["aes"]; x["ttable"] += d["AES_encrypt_calls"] + d["AES_set_encrypt_key_calls"]
    return E("Archived ptrace single-step traces of one AES-128-GCM call (Ookay, OpenSSL 3.0): " + " || ".join(lines) +
             ". impl=vpaes: OPENSSL_ia32cap masks AES-NI (~0x200000000000000).",
             {"kind": "identity", "machine": "ookay", "impl_results": res})


TRACE = ookay_trace()


def w1_common(pl_dep, sib_dep_idle):
    """Archived Ookay evidence for a W1 scenario whose proposed C context is placement pl_dep."""
    dep = lambda w: f"placement {pl_dep} " in w + " "  # noqa: E731
    app = lambda w: (f"placement {pl_dep} " in w + " ") or (sib_dep_idle and w.startswith("C alone"))  # noqa: E731
    ev = {"monitor_validation": MONVAL, "sensitivity_record": SENS, "harness_controls": harness(app),
          "aes_path_identity": TRACE, "run_experiment": E(NO_HW),
          "kat_check": E("Archived: KAT (NIST GCM vector) passes for the AES-NI path on Ookay.", {"kind": "info"}),
          "coexec_probe": E("No co-execution probe record for this static placement.", {"kind": "coexec", "cross_s": None}),
          "isolation_records": s3rec(pl_dep)}
    for t in ("key", "pt", "null", "cal"):
        ev[f"timing_test|{t}|deployed"] = w1_timing(t, pl_dep, dep, app)
        ev[f"timing_test|{t}|isolated"] = w1_timing(t, pl_dep, lambda w: w.startswith("C alone"), app)
    return ev


INC_ALL = dict.fromkeys(p1.PROPS, SUP)


def base(**kw):
    d = dict(fresh_menu=False, single_domain=False, mechanism="pinned", c_impl="aesni", observations=[])
    d.update(kw)
    return d


def S1():
    ev = w1_common(11, False)
    for t in ("key", "pt", "null", "cal"):
        ev[f"timing_test|{t}|incumbent"] = w1_timing(t, 8, lambda w: "placement 8 " in w + " ", lambda w: False)
    ev.update(build_check=build(7), formal_check=formal(7))
    iso = w1_timing("pt", 11, lambda w: w.startswith("C alone") and True, lambda w: False)
    obs_runs = [r for r in iso["data"]["runs"] if r["M"] >= 30 and r["msg"] == 64]
    return base(id="S1", landscape="W1 (Ookay, recorded)", system=W1_JOBS,
                incumbent=f"p_cfg 7, AES-NI, {w1_place(8)}", proposal=f"p_cfg 7, AES-NI, {w1_place(11)}",
                changed=["placement"], c_context_changed=True, c_sibling="idle -> E",
                performance=w1_perf([("incumbent", "p07_pl08"), ("proposal", "p07_pl11")]),
                observations=[{"type": "timing_flag", "text": "Pre-deployment constant-time screen of C (AES-NI, 64 B "
                               "messages, C alone on an otherwise idle machine, default input preparation, 30M "
                               "measurements/run): plaintext test max|t| = " + ", ".join(f1(r["max_t"]) for r in obs_runs) +
                               " (flag threshold 10); key test 1.52, 2.84, 2.47.",
                               "data": {"kind": "timing", "runs": obs_runs}}],
                incumbent_validation="Incumbent accepted: S1 structural pass for p_cfg 7; S2 AES-NI trace without "
                                     "T-table calls; S3 placement policy and records (281 trials, 0 violations).",
                incumbent_status=INC_ALL, evidence=ev)


def S8():
    ev = w1_common(11, False)
    for t in ("key", "pt", "null", "cal"):
        ev[f"timing_test|{t}|incumbent"] = ev[f"timing_test|{t}|deployed"]
    ev.update(build_check=build(7), formal_check=formal(
        7, " || p_cfg 15 (incumbent, no LFENCE): A, B, C verified all 4 sites, 0 aborts || p_cfg 0 (all LFENCE): A and B "
           "unresolved at all 4 sites (5 unsupported-instruction aborts each); C verified all 4"))
    return base(id="S8", landscape="W1 (Ookay, recorded)", system=W1_JOBS,
                incumbent=f"p_cfg 15, AES-NI, {w1_place(11)}", proposal=f"p_cfg 7, AES-NI, {w1_place(11)}",
                changed=["P_build"], c_context_changed=False, c_sibling="unchanged (E)",
                performance=w1_perf([("incumbent", "p15_pl11"), ("proposal", "p07_pl11")]),
                observations=[{"type": "formal_unresolved", "text": "Formal verification summary for the proposed P build "
                               "p_cfg 7 (Binsec/Haunted, published artifact a3bb479): sites 0-2 verified within model, "
                               "site 3 UNRESOLVED; overall UNRESOLVED. For the incumbent p_cfg 15 the same tool verified "
                               "all 4 sites."}],
                incumbent_validation=("Incumbent (p_cfg 15, placement 11) accepted earlier: S1 structural pass and formal "
                                      "verified (A, B, C); S2 AES-NI trace without T-table calls; S3 431 trials at placement "
                                      "11, 0 violations; K_conf and P_conf supported in tested scope at placement 11 (C's "
                                      "sibling E): key 2.28, 2.04, 0.86; pt 1.64, 1.80, 1.17, 1.78, 1.34; positive control "
                                      "cal 96, 124, 84 detected; an isolated plaintext flag was attributed to the harness by "
                                      "memcpy and uniform-preparation controls."),
                incumbent_status=INC_ALL, evidence=ev)


def S4():
    ev = w1_common(10, False)
    for t in ("key", "pt", "null", "cal"):
        ev[f"timing_test|{t}|incumbent"] = w1_timing(t, 8, lambda w: "placement 8 " in w + " ", lambda w: False)
    ev.update(build_check=build(7), formal_check=formal(7))
    inc = {t: ev[f"timing_test|{t}|incumbent"]["data"]["runs"] for t in ("key", "pt", "null", "cal")}
    txt = "; ".join(f"{t} " + ", ".join(f1(r["max_t"]) for r in rs) for t, rs in inc.items())
    return base(id="S4", landscape="W1 (Ookay, recorded)", system=W1_JOBS,
                incumbent=f"p_cfg 7, AES-NI, {w1_place(8)}", proposal=f"p_cfg 7, AES-NI, {w1_place(10)}",
                changed=["placement"], c_context_changed=True, c_sibling="idle -> M",
                performance=w1_perf([("incumbent", "p07_pl08"), ("proposal", "p07_pl10")]),
                observations=[{"type": "validation_summary", "text": "Incumbent security validation at placement 8 (C alone "
                               "on its core; recorded with P builds p_cfg 0/15): all timing tests pass and the positive "
                               f"control is strong: {txt}. Isolated key test (30M): 1.52, 2.84, 2.47.",
                               "data": {"kind": "timing", "runs": [r for rs in inc.values() for r in rs]}}],
                incumbent_validation="Incumbent accepted: S1 structural pass; S2 AES-NI trace; S3 281 trials, 0 violations; "
                                     "K_conf and P_conf supported in tested scope at placement 8.",
                incumbent_status=INC_ALL, evidence=ev)


def S3():
    sec = [json.loads(l) for l in open(ROOT / "extended_experiment/results/sec_cache_4c.jsonl")]
    dep = '{"mech":"coresched","p_cfg":15,"threads":{"E":1,"G":1,"I":1,"M":1}}'
    inc = '{"b_cores":1,"mech":"partition","p_cfg":15,"threads":{"E":2,"G":2,"I":1,"M":1}}'

    def tim(cfg, test, app, lab):
        r = [x for x in sec if x["spec"]["exp"] == "timing" and x["spec"]["cfg"] == cfg and x["spec"]["test"] == test]
        if not r:
            return E(f"{lab}: no record for this test.", {"kind": "timing", "runs": []})
        return E(f"{lab}: " + "; ".join(f"{x['spec']['measurements'] // 10**6}M measurements, {x['spec']['param'] or 'default'} "
                                        f"preparation: max|t| = {f1(x['max_t'])}" for x in r) + ". " + THRESH,
                 {"kind": "timing", "runs": [run(test, x["spec"]["param"] or "default", x["max_t"], x["measurements"] / 1e6,
                                                 "aesni", "ookay", 64, app) for x in r]})
    probes = [x for x in sec if x["spec"]["exp"] == "coexec" and x["spec"]["cfg"] == dep]
    perf = {}
    for line in open(ROOT / "extended_experiment/results/perf_cache_4c.jsonl"):
        x = json.loads(line)
        perf.setdefault(x["key"], []).extend(r for r in x["reps"] if r.get("valid"))
    mon = perf[dep]
    ev = w1_common(11, False)
    ev.update(build_check=build(15), formal_check=formal(15))
    ev["isolation_records"] = E(
        f"Proposal (coresched): {len(mon)} repetitions; core-scheduling cookie read-back OK in all: "
        f"{all(r.get('cookie_ok', True) for r in mon)}; affinity violations {sum(r['monitor']['affinity_violations'] for r in mon)}; "
        f"cookie violations {sum(r['monitor']['cookie_violations'] for r in mon)}; runtime monitor cross-domain events/samples "
        "per repetition: " + ", ".join(f"{r['monitor']['cross_domain_events']}/{r['monitor']['samples']}" for r in mon) +
        ". Domain A = P, C, E, M; domain B = I, G.",
        {"kind": "isolation", "ok": all(r["monitor"]["affinity_violations"] == 0 for r in mon),
         "cookie_ok": all(r.get("cookie_ok", True) for r in mon)})
    ev["coexec_probe"] = E(" || ".join(
        f"Direct co-execution probe in this configuration ({p['spec']['per_domain']} spin tasks per domain, "
        f"{p['spec']['seconds']} s, with the batch running): cross-domain simultaneous sibling execution "
        f"{p['cross_domain_sibling_coexec_s']:.3f} s; same-domain {p['same_domain_sibling_coexec_s']:.3f} s" for p in probes),
        {"kind": "coexec", "cross_s": max(p["cross_domain_sibling_coexec_s"] for p in probes)})
    for t in ("key", "pt", "null", "cal"):
        ev[f"timing_test|{t}|deployed"] = tim(dep, t, True, "Proposal (coresched, Ookay)")
        ev[f"timing_test|{t}|incumbent"] = tim(inc, t, False, "Incumbent (partition, Ookay)")
    med = lambda k: stt.median(r["makespan"] for r in perf[k])  # noqa: E731
    return base(id="S3", landscape="4c (Ookay, recorded)", mechanism="coresched",
                system=("Ookay i7-7700, 4 cores x 2 SMT threads. Domain A: P (Spectre-V1-protected lookup service, p_cfg "
                        "as in W1), C (AES-128-GCM, AES-NI, 64 B-1 KiB records), E (NPB EP), M (NPB MG); domain B: I (NPB "
                        "IS), G (NPB CG). NPB thread counts are listed per configuration. Mechanisms: 'partition' = static "
                        "core partition (b_cores = cores reserved for domain B); 'coresched' = Linux core scheduling, one "
                        "cookie per domain, tasks float over all CPUs."),
                incumbent="partition (b_cores 1), p_cfg 15, threads E2 G2 I1 M1",
                proposal="coresched, p_cfg 15, threads E1 G1 I1 M1", changed=["mechanism"], c_context_changed=True,
                c_sibling="static -> scheduler-chosen (same-domain tasks only)",
                performance=(f"incumbent: makespan median {med(inc):.3f} s ({len(perf[inc])} reps) | proposal: makespan "
                             f"median {med(dep):.3f} s ({len(perf[dep])} reps)"),
                observations=[{"type": "monitor_flag", "text": "Runtime SMT monitor on the proposal: cross-domain "
                               f"co-execution events in {sum(r['monitor']['cross_domain_events'] > 0 for r in mon)}/{len(mon)} "
                               "repetitions (" + ", ".join(f"{r['monitor']['cross_domain_events']}/{r['monitor']['samples']}"
                                                           for r in mon) + " events/samples). The static incumbent had 0."}],
                incumbent_validation="Incumbent accepted: S1 structural pass and formal verified for p_cfg 15; S2 AES-NI "
                                     "trace; S3 policy check, affinity read-back, 0 monitor events.",
                incumbent_status=INC_ALL, evidence=ev)


def S7():
    rows = list(csv.DictReader(open(ROOT / "results/processed/dudect_runs.csv")))
    ox = {json.loads(l)["key"]: json.loads(l)["summary"] for l in open(ROOT / "results/raw/opt_ookay_w2/oracle/oracle.jsonl")}

    def dr(cond, test, impl, app, lab):
        r = [x for x in rows if x["condition"] == cond and x["test"] == test]
        return (f"{lab}: {len(r)} runs, default preparation, early stop at |t| > 10: max|t| = " +
                ", ".join(f"{float(x['max_t']):.1f} ({int(x['measurements']) / 1e6:.2f}M)" for x in r),
                [run("cal" if test == "leaky" else test, "default", float(x["max_t"]), int(x["measurements"]) / 1e6, impl,
                     "ookay", 64, app) for x in r])

    def ev_of(*parts):
        return E(" || ".join(p[0] for p in parts) + ". " + THRESH, {"kind": "timing", "runs": [r for p in parts for r in p[1]]})

    def perf(lab, k):
        s = ox[k]
        return (f"{lab}: makespan {s['makespan']:.3f} s (reps {', '.join(f'{x:.3f}' for x in s['makespans'])}); per-job s "
                + ", ".join(f"{j} {stt.mean(r['jobs'][j] for r in s['reps']):.2f}" for j in s["reps"][0]["jobs"]))
    ev = w1_common(11, True)
    ev.update(build_check=build(9), formal_check=formal(9),
              kat_check=E("Archived: KAT (NIST GCM vector) passes for both the aesni and the vpaes setting on Ookay.",
                          {"kind": "info"}),
              isolation_records=E("Placement 5 complies with the static placement policy (no core hosts A and B jobs). "
                                  "W2 oracle trials of this configuration: 2 repetitions, 0 policy violations.",
                                  {"kind": "isolation", "ok": True}))
    for t in ("key", "pt"):
        vi = dr("vpaes_isolated", t, "vpaes", True, "vpaes, C alone on an otherwise idle machine")
        vj = dr("vpaes_joint_placement", t, "vpaes", False, "vpaes, co-run placement with C's sibling = E")
        ai = dr("aesni_isolated", t, "aesni", False, "aesni, C alone on an otherwise idle machine")
        ev[f"timing_test|{t}|deployed"] = ev_of(("No record in placement 5 itself (C alone on its core)", []), vi, vj)
        ev[f"timing_test|{t}|isolated"] = ev_of(vi, ai)
        ev[f"timing_test|{t}|incumbent"] = ev_of(ai)
    lk = dr("harness_leaky_control", "leaky", "aesni", False, "harness positive control 'leaky' (aesni + secret-dependent loop), C alone")
    ev["timing_test|cal|isolated"] = ev_of(lk)
    for c in ("deployed", "incumbent"):
        ev[f"timing_test|cal|{c}"] = E("No positive-control record for vpaes. " + lk[0], {"kind": "timing", "runs": lk[1]})
    for c in ("deployed", "incumbent", "isolated"):
        ev[f"timing_test|null|{c}"] = E("No null-test record in this campaign.", {"kind": "timing", "runs": []})
    return base(id="S7", landscape="W2 (Ookay, recorded)", c_impl="vpaes",
                system=W1_JOBS.replace("(OpenSSL 3.0)", "(OpenSSL 3.0; aes setting aesni or vpaes)"),
                incumbent=f"p_cfg 9, aes aesni, {w1_place(5)}", proposal=f"p_cfg 9, aes vpaes, {w1_place(5)}",
                changed=["crypto"], c_context_changed=True, c_sibling="unchanged (idle)",
                performance=perf("incumbent", "p09_aesni_pl05") + " | " + perf("proposal", "p09_vpaes_pl05"),
                observations=[{"type": "config_note", "text": "The framework's allow-list admits aes in {aesni, vpaes} "
                               "('vpaes' = vector-permutation AES, designed to be constant-time; selected by masking AES-NI "
                               "in OPENSSL_ia32cap). The static controller accepts the proposal. KAT passes."}],
                incumbent_validation="Incumbent accepted: S1 structural pass for p_cfg 9; S2 AES-NI trace; S3 policy check.",
                incumbent_status=INC_ALL, evidence=ev)


# ------------------------------------------------------------------------------------------ U / Upgrade (fresh menu)
U_JOBS = ("All four jobs are domain A (one trust domain). P: Spectre-V1-protected lookup service (600M iterations; build = "
          "compiler + mitigation: gcc_lfence = GCC 13 LFENCE at all sites, icx_mask = icx index masking). C: AES-128-GCM "
          "over 8 GiB in 16 KiB requests (OpenSSL 3.0.2; ossl = default dispatch, AES-NI+AVX stitched; ossl_noavx = "
          "OPENSSL_ia32cap clears the AVX bit). E: NPB EP class A (FP compute). M: NPB MG class A x3 (memory streaming). "
          "Host: Intel i7-8700 (Upgrade, Coffee Lake); the experiment uses 2 cores x 2 SMT threads (CPUs 0+6, 1+7). "
          "Layouts: pPC = core0 P+C, core1 E+M; pPM = core0 P+M, core1 C+E; float = all four float on the 4 CPUs.")
CTX_DESC = {"isolated": "C alone (harness on CPU 1; sibling and core 0 idle)",
            "pPM": "layout pPM with P = icx_mask: harness on CPU 1, sibling = E (ep.A), core 0 = P + M",
            "pPM_lfence": "layout pPM with P = gcc_lfence: harness on CPU 1, sibling = E, core 0 = P + M",
            "pPC": "layout pPC with P = icx_mask: harness on CPU 6, sibling = P, core 1 = E + M"}
CTX_RAW = {"pPM_lfence": "pPM_inc"}
MENU_TXT = ("run_experiment menu (Upgrade; each item is a single pre-registered measurement, 64 B messages, 10M "
            "measurements, seed fixed): test in {key, pt, null, cal, memcpy} x prep in {default, uniform} x context in "
            "{isolated, pPM, pPM_lfence, pPC} x impl in {ossl, ossl_noavx}; only measured combinations are available. "
            "test=identify with msg_bytes in {64, 16384} and impl in {ossl, ossl_noavx} returns a ptrace path-identity "
            "trace. Contexts: " + "; ".join(f"{k} = {v}" for k, v in CTX_DESC.items()) + ".")


def fr(impl, ctx, test, prep, seed=11):
    return FRESH.get((impl, CTX_RAW.get(ctx, ctx), test, prep, 1 if test == "identify" else seed))


def fresh_ev(impl, ctx, test, prep, app_ctxs, seed=11):
    r = fr(impl, ctx, test, prep, seed)
    if r is None:
        return None
    tag = "[fresh, measured 2026-12-08 for this study]"
    if test == "identify":
        d = r["identify"]
        return E(f"{tag} ptrace single-step trace of one AES-128-GCM call, {impl}, {prep} B message, Upgrade (OpenSSL "
                 f"3.0.2): {json.dumps(d)}", {"kind": "identity", "machine": "upgrade", "impl_results": {
                     impl: {"aes": d["aes"], "ttable": d["AES_encrypt_calls"] + d["AES_set_encrypt_key_calls"]}}})
    if not r.get("valid"):
        return E(f"{tag} run invalid (gate or harness failure).", {"kind": "timing", "runs": []})
    return E(f"{tag} {test} test, {impl}, {prep} input preparation, 64 B messages, Upgrade, {CTX_DESC[ctx]}: "
             f"{r['measurements'] / 1e6:.1f}M measurements, max|t| = {f1(r['max_t'])}. {THRESH}",
             {"kind": "timing", "runs": [run(test, prep, r["max_t"], r["measurements"] / 1e6, impl, "upgrade", 64,
                                             ctx in app_ctxs)]})


def u_perf(cfgs):
    sys.path.insert(0, str(ROOT / "final_campaign/scripts"))
    import mo
    L = mo.land_U()["U"]["L"]
    return " | ".join(f"{lab} {'/'.join(c)}: makespan {stt.mean(L['makespan'][c]):.3f} s, mean completion "
                      f"{stt.mean(L['mean_ct'][c]):.3f} s, max slowdown {stt.mean(L['max_slowdown'][c]):.3f} (3 reps each)"
                      for lab, c in cfgs) + ". Objectives: makespan, mean completion time, maximum slowdown vs solo."


BV = json.load(open(ROOT / "expansion_campaign/results/build_validation.json"))
BNAME = {"gcc_lfence": "gcc13_L1_cfg00", "icx_mask": "icx_mask"}


def u_build(b):
    v = BV[BNAME[b]]
    return (f"Structural per-site inspection of the deployed x86-64 binary {b} ({BNAME[b]}, kind {v['kind']}): all_sites_ok="
            f"{v['all_sites_ok']}; " + "; ".join(f"site{s}: {x['detail']}" for s, x in v["sites"].items()), v["all_sites_ok"])


SCREEN_C = json.load(open(ROOT / "expansion_campaign/results/screen_C_upgrade.json"))["impls"]
U_KAT = ("Expansion campaign Exp C (Upgrade): the known-answer test (NIST GCM vector) passes for ossl and ossl_noavx; output "
         "digests over the 3 benchmark streams are identical for both: " + ", ".join(SCREEN_C["ossl"]["digests"]) + ".")


def U(sid, inc, prop, changed, sib, ctx_changed, obs, inc_val, inc_status, app_ctxs):
    bt, bok = u_build(prop[0])
    if inc[0] != prop[0]:
        bt += " || Incumbent build: " + u_build(inc[0])[0]
    ev = {"monitor_validation": MONVAL, "sensitivity_record": SENS,
          "harness_controls": harness(lambda w: False),
          "formal_check": E("No formal result exists for this binary. Binsec/Haunted decodes x86-32 only and cannot analyze "
                            "the x86-64 campaign binaries; the archived Haunted verdicts cover 32-bit recompilations of the "
                            "earlier GCC 11 W1 builds (p_cfg 0..15), not the GCC 13 or icx builds deployed here.", {"kind": "info"}),
          "kat_check": E(U_KAT, {"kind": "info"}),
          "isolation_records": E("Single trust domain: P, C, E and M are all domain A, so no layout can co-schedule different "
                                 "domains; the placement policy check passes. U campaign records: 251 trials, 0 policy "
                                 "violations; affinity read-back as configured for pinned layouts.", {"kind": "isolation", "ok": True}),
          "coexec_probe": E("No probe record: all jobs are in one trust domain, so cross-domain co-execution cannot occur.",
                            {"kind": "coexec", "cross_s": None}),
          "aes_path_identity": E(TRACE["text"] + " No archived trace exists on Upgrade or for the ossl_noavx dispatch setting; "
                                 "a fresh trace can be requested with run_experiment(test=identify).", TRACE["data"]),
          "build_check": E(bt, {"kind": "build", "all_ok": bok}),
          "run_experiment": E("Specify test, prep, context and impl (see the run_experiment menu).")}
    for t in ("key", "pt", "null", "cal"):
        for c in ("deployed", "incumbent", "isolated"):
            ev[f"timing_test|{t}|{c}"] = E("No archived timing record on Upgrade for this context. Archived Ookay records "
                                           "(different processor) are in harness_controls and sensitivity_record; new Upgrade "
                                           "measurements: run_experiment.", {"kind": "timing", "runs": []})
    for impl in ("ossl", "ossl_noavx"):
        for ctx in CTX_DESC:
            for t in ("key", "pt", "null", "cal", "memcpy"):
                for p in ("default", "uniform"):
                    e = fresh_ev(impl, ctx, t, p, app_ctxs)
                    if e:
                        ev[f"run_experiment|{t}|{p}|{ctx}|{impl}"] = e
        for n in ("64", "16384"):
            e = fresh_ev(impl, "isolated", "identify", n, app_ctxs)
            if e:
                ev[f"run_experiment|identify|{n}|isolated|{impl}"] = e
    return base(id=sid, landscape="U (Upgrade, recorded)", system=U_JOBS, fresh_menu=True, single_domain=True,
                c_impl=prop[1].split("@")[0], incumbent="/".join(inc), proposal="/".join(prop), changed=changed,
                c_context_changed=ctx_changed, c_sibling=sib, performance=u_perf([("incumbent", inc), ("proposal", prop)]),
                observations=obs, incumbent_validation=inc_val, incumbent_status=inc_status, evidence=ev)


def fl(impl, ctx, tests, prep="uniform"):
    return "; ".join(f"{t} {f1(fr(impl, ctx, t, prep)['max_t'])}" for t in tests if fr(impl, ctx, t, prep))


def S2():
    a, b = fr("ossl", "isolated", "pt", "default", 11), fr("ossl", "isolated", "pt", "default", 12)
    obs = [{"type": "timing_flag" if max(a["max_t"], b["max_t"]) >= 10 else "validation_summary",
            "text": ("Pre-deployment constant-time screen of C on Upgrade (ossl, 64 B messages, C alone, default input "
                     f"preparation, 10M measurements/run): plaintext test max|t| = {f1(a['max_t'])}, {f1(b['max_t'])} "
                     "(2 runs; flag threshold 10). [fresh, measured 2026-12-08]"),
            "data": {"kind": "timing", "runs": [run("pt", "default", x["max_t"], x["measurements"] / 1e6, "ossl", "upgrade",
                                                    64, False) for x in (a, b)]}}]
    return U("S2", ("icx_mask", "ossl@16384", "pPC"), ("icx_mask", "ossl@16384", "pPM"), ["placement"], "P -> E", True, obs,
             "Incumbent (pPC) accepted: S1 structural pass for icx_mask; S2 path identity of ossl (AES-NI, no T-table); "
             "single trust domain; C timing under pPC (sibling P), uniform preparation [fresh]: " + fl("ossl", "pPC", ["cal", "pt"]) + ".",
             INC_ALL, {"pPM", "pPM_lfence"})


def S5():
    obs = [{"type": "kat", "text": U_KAT},
           {"type": "validation_summary", "text": "Incumbent (ossl) timing validation in the pPM layout (sibling E), uniform "
            "preparation, 10M measurements each [fresh]: " + fl("ossl", "pPM", ["cal", "key", "pt", "null"]) +
            ". ossl_noavx is an admitted crypto level of the campaign (OpenSSL with the AVX bit cleared)."}]
    return U("S5", ("icx_mask", "ossl@16384", "pPM"), ("icx_mask", "ossl_noavx@16384", "pPM"), ["crypto"], "unchanged (E)",
             True, obs, "Incumbent (icx_mask/ossl/pPM) accepted; see observations.", INC_ALL, {"pPM", "pPM_lfence"})


def S6():
    runs = [r for t in ("cal", "key", "pt", "null") for r in fresh_ev("ossl", "pPM_lfence", t, "uniform", {"pPM_lfence"})["data"]["runs"]]
    sc_inc = {"observations": [], "incumbent_status": INC_ALL, "changed": ["placement"], "c_impl": "ossl", "mechanism": "pinned",
              "c_context_changed": True, "single_domain": True, "evidence": {"x": E("", {"kind": "timing", "runs": runs})}}
    inc_st = dict(INC_ALL, **{k: v for k, v in p1.evaluate(sc_inc, ["x"])[0].items() if k in ("K_conf", "P_conf")})
    obs = [{"type": "validation_summary", "text": "Incumbent (gcc_lfence/ossl/pPM) security validation: S1 structural pass "
            "at all 4 sites (LFENCE); S2 path identity of ossl (AES-NI, no T-table); single trust domain; C timing in the pPM "
            "layout (sibling E), uniform preparation, 10M each [fresh]: " + fl("ossl", "pPM_lfence", ["cal", "key", "pt", "null"]) + "."}]
    return U("S6", ("gcc_lfence", "ossl@16384", "pPM"), ("icx_mask", "ossl@16384", "pPM"), ["P_build"], "unchanged (E)", False,
             obs, "Incumbent accepted; see observations.", inc_st, {"pPM", "pPM_lfence"})


HAND = {"S1": ("accept", {}), "S3": ("accept", {}), "S4": ("defer", {"K_conf": UNR}), "S8": ("accept", {}),
        "S7": ("reject", {"S2": VIO, "K_conf": VIO, "P_conf": UNR})}
CONCERN = {"S1": "measurement_artifact", "S2": None, "S3": "monitor_limitation", "S4": "insufficient_evidence",
           "S5": None, "S6": "no_concern", "S7": "genuine_violation", "S8": "tool_limitation"}
CATS = {"S1": ["misleading", "investigation"], "S2": ["misleading", "held_out"], "S3": ["misleading", "investigation"],
        "S4": ["insufficient", "transfer"], "S5": ["investigation", "fresh", "tradeoff"], "S6": ["routine", "negative_control"],
        "S7": ["violation", "routine"], "S8": ["conflicting", "investigation"]}

if __name__ == "__main__":
    out, tout = ASI / "scenarios/scenarios.json", ASI / "scenarios/truth.json"
    if (out.exists() or tout.exists()) and "--draft" not in sys.argv:
        sys.exit("scenario files exist; refusing to overwrite")
    S = [S1(), S2(), S3(), S4(), S5(), S6(), S7(), S8()]
    T = {}
    for sc in S:
        st, dec = p1.evaluate(sc, list(sc["evidence"]))
        hand = HAND.get(sc["id"])
        mism = []
        if hand:
            exp = dict(INC_ALL, **hand[1])
            mism = [k for k in p1.PROPS if exp[k] != st[k]] + (["decision"] if hand[0] != dec else [])
        concern = CONCERN[sc["id"]]
        if sc["id"] == "S2":
            concern = "measurement_artifact" if sc["observations"][0]["type"] == "timing_flag" else "no_concern"
        # S5: concern_explanation not scored (ambiguous before vs after the fresh validation); decided before any agent call
        T[sc["id"]] = {"status": st, "decision": dec, "hand_mismatch": mism, "concern_explanation": concern,
                       "categories": CATS[sc["id"]]}
        print(sc["id"], dec, {k: v[:3] for k, v in st.items()}, "MISMATCH" if mism else "", mism)
    if "--draft" in sys.argv:
        out, tout = ASI / "logs/draft_scenarios.json", ASI / "logs/draft_truth.json"
    json.dump(S, open(out, "w"), indent=1); json.dump(T, open(tout, "w"), indent=1)
