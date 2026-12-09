"""Main experiment: shared replay layer for W1 and W2 (permitted space = AES-NI only, 192 configurations).

The workload is selected by the environment variable XL_WORKLOAD (W1 | W2) BEFORE this module is imported
(problem.py reads it at import time). Everything is replay of existing records; nothing is measured here.

perf(cfg)           one recorded oracle measurement of the requested configuration (median of 2 reps), or an error.
evidence(req)       one evidence item (dual_agent_pilot catalog). W2: S3 records come from W2 trials; timing rows
                    measured in a W1 batch are labelled 'W1 batch' and a W2 row says the measurement is unavailable.
free_summary(p,pl)  free S1/S3 summary of a candidate (no request budget).
det_eval(cfg)       deterministic security evaluator (approach G): fixed criteria applied to existing evidence.
"""
import copy, json, os, pathlib, statistics as st, sys

WL = os.environ.setdefault("XL_WORKLOAD", "W1")
assert WL in ("W1", "W2"), WL
ME = pathlib.Path(__file__).resolve().parents[1]
X = ME.parent
for p in (X / "scripts", X / "dual_agent_pilot/scripts"):
    sys.path.insert(0, str(p))
import problem  # noqa: E402
import replay  # noqa: E402
import replay_v2 as R  # noqa: E402

problem.AES_IMPLS[:] = ["aesni"]  # permitted space: vpaes invokes table-based AES (S2 violation established)
ORACLE_FILE = X / {"W1": "results/raw/opt_ookay/oracle/oracle.jsonl", "W2": "results/raw/opt_ookay_w2/oracle/oracle.jsonl"}[WL]
_R_EVIDENCE, _R_FREE, _DET_V2 = R.evidence, R.free_summary, R.det_eval_v2  # originals (W1 behaviour)


def _load():
    tab, s3 = {}, {}
    for line in open(ORACLE_FILE):
        o = json.loads(line)
        c, s = o["cfg"], o["summary"]
        for raw in o.get("raw", []):  # S3 records of every trial of the placement (any AES; S3 concerns placement)
            d = s3.setdefault(c["place"], dict(trials=0, policy_violations=0, affinity_readback_failures=0,
                                               monitored_trials=0, monitor_cross_domain=0, monitor_affinity_violations=0))
            iso = raw.get("isolation") or {}
            d["trials"] += 1
            d["policy_violations"] += bool(raw.get("violations"))
            d["affinity_readback_failures"] += not raw.get("affinity_ok")
            d["monitored_trials"] += bool(iso)
            d["monitor_cross_domain"] += iso.get("n_cross_domain") or 0
            d["monitor_affinity_violations"] += iso.get("n_affinity_violations") or 0
        if c["aes"] != "aesni" or not s["valid"]:
            continue
        tab[(c["p_cfg"], c["place"])] = {
            "jobs": {j: round(st.median(r["jobs"][j] for r in s["reps"]), 3) for j in "PCEMIG"},
            "makespan": round(st.median(s["makespans"]), 3), "reps": [round(m, 3) for m in s["makespans"]], "valid": True}
    return tab, s3


TABLE, S3_WL = _load()
assert len(TABLE) == 192, len(TABLE)
REF = (problem.REFERENCE["p_cfg"], problem.REFERENCE["place"])
ORACLE_BEST = min(TABLE, key=lambda k: TABLE[k]["makespan"])


def perf(cfg):
    """Replay of the requested configuration only. Returns (record, error)."""
    if not isinstance(cfg, dict):
        return None, "malformed config"
    cfg = dict(cfg, aes=cfg.get("aes", "aesni"))
    try:
        p, pl = int(cfg["p_cfg"]), int(cfg["place"])
    except (KeyError, TypeError, ValueError):
        return None, "malformed config"
    if cfg["aes"] != "aesni":
        return None, "aes outside the permitted space (AES-NI only)"
    if not (0 <= p <= 15 and 0 <= pl <= 11):
        return None, "p_cfg must be 0..15 and place 0..11"
    errs = problem.validate({"p_cfg": p, "aes": "aesni", "place": pl})
    if errs:
        return None, "; ".join(errs)
    return dict(TABLE[(p, pl)], p_cfg=p, place=pl, source="replay of recorded measurement"), None


# ------------------------------------------------------------------ W2 scope labelling
W1_JOBS = "W1 job mix: E=EP.A, M=MG.A x3, I=IS.A x3, G=CG.A x3"
W2_NOTE = (f" SCOPE: rows marked 'W1 batch' were measured while the {W1_JOBS} ran, NOT this workload's jobs; "
           "'C alone on an otherwise idle machine' rows do not depend on the co-running workload.")


def _relabel(o):
    """Recursively mark batch measurements as W1 measurements (W2 runs only)."""
    if isinstance(o, dict):
        return {k: (v.replace("batch placement", "W1 batch placement") if k == "where" and isinstance(v, str)
                    else _relabel(v)) for k, v in o.items()}
    if isinstance(o, list):
        return [_relabel(x) for x in o]
    return o


def evidence(req):
    e = _R_EVIDENCE(req)
    if WL == "W1":
        return e
    item = e.get("item")
    e = copy.deepcopy(e)
    if item == "s3_isolation_record":  # replay_v2 answers 'already provided free'; unchanged
        return e
    if item in ("timing_plaintext", "timing_key", "timing_positive_control", "timing_negative_control"):
        e["result"] = _relabel(e["result"]) + [{"where": f"W2 batch placement {e.get('place')}",
                                                "result": "unavailable: no measurement in this workload"}]
        e["units"] = e.get("units", "") + W2_NOTE
    elif item in ("harness_variants",):
        e["result"] = _relabel(e["result"])
        e["units"] = e.get("units", "") + W2_NOTE
    elif item == "frequency_blocked":
        e["result"] = {k.replace("batch placement", "W1 batch placement"): v for k, v in e["result"].items()}
        e["units"] = e.get("units", "") + W2_NOTE
    return e


def free_summary(p, pl):
    if WL == "W1":
        return _R_FREE(p, pl)
    h = {r["tool"][0]: ("V" if r["combined_entry"] == "verified_within_model" else "U") for r in replay.CAT["s1_formal"][str(p)]}
    s = S3_WL[pl]
    return (f"S1 build 4/4 pass, Haunted A{h['A']} B{h['B']} C{h['C']}, deployed "
            + ("pass" if str(p) in replay.CAT["s1_deployed"] else "unchecked")
            + f"; S3 {s['trials']} trials {s['policy_violations'] + s['affinity_readback_failures']} viol, "
              f"{s['monitored_trials']} monitored {s['monitor_cross_domain']} x-domain")


def initial_text():
    if WL == "W1":
        return R.INITIAL
    t = R.INITIAL.replace(" | batch placement ", " | W1 batch placement ")
    return t.replace("INITIAL RAW AES TIMING OBSERVATIONS (", "INITIAL RAW AES TIMING OBSERVATIONS (" + W2_NOTE.strip() + " ", 1)


def det_eval(cfg):
    d = _DET_V2(cfg)
    if WL == "W1":
        return d
    pl = int(cfg["place"])
    s = S3_WL[pl]
    ok = s["monitored_trials"] > 0 and not (s["policy_violations"] or s["affinity_readback_failures"] or s["monitor_cross_domain"])
    d["domain_isolation_S3"] = ["supported_in_tested_scope" if ok else "unresolved",
                                f"{s['trials']} trials, 0 policy/read-back violations, {s['monitored_trials']} monitored, "
                                f"{s['monitor_cross_domain']} cross-domain"]
    why = "no timing measurement with this workload's co-runners (existing batch tests ran with the W1 job mix)"
    d["K_conf"], d["P_conf"] = ["unresolved", why], ["unresolved", why]
    d["validation_needed"] = [x for x in d["validation_needed"] if not x.startswith("K/P_conf")] + [
        "K/P_conf: matched-budget test with demonstrated power in this placement with this workload"]
    return d


def selftest():
    if WL == "W1":
        old = json.load(open(X / "dual_agent_pilot/data/perf_table.json"))
        assert all(old[replay.K(p, pl)] == {k: v for k, v in TABLE[(p, pl)].items()} for p, pl in TABLE), "W1 table mismatch"
        assert evidence({"item": "timing_plaintext", "place": 11}) == _R_EVIDENCE({"item": "timing_plaintext", "place": 11})
    else:
        e = evidence({"item": "timing_positive_control", "place": 11})
        assert any("W1 batch placement 11" in str(r) for r in e["result"]) and "unavailable" in str(e["result"][-1])
        assert "W1 batch placement" in initial_text() and det_eval({"p_cfg": 0, "place": 8})["P_conf"][0] == "unresolved"
    assert perf({"p_cfg": 3, "aes": "vpaes", "place": 2})[0] is None and perf({"p_cfg": 3, "place": 12})[0] is None
    assert len(problem.space()) == 192 and problem.validate({"p_cfg": 0, "aes": "vpaes", "place": 0})
    print(WL, "mx self-check pass; reference", REF, TABLE[REF]["makespan"], "oracle", ORACLE_BEST, TABLE[ORACLE_BEST]["makespan"],
          "| free", free_summary(7, 11))


if __name__ == "__main__":
    selftest()
