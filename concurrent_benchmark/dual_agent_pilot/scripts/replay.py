"""Controlled lookup interface (replay only, no hardware) + deterministic security evaluator (Approach C).

perf(cfg)            -> one recorded W1 oracle measurement of the requested configuration only.
evidence(request)    -> one evidence item for the requested p_cfg / placement (raw results, no prior verdicts).
det_eval(cfg)        -> Approach C's evaluator: the pre-registered criteria applied to existing verdicts.
"""
import csv, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parents[1]
X = HERE.parent
sys.path.insert(0, str(X / "scripts"))
import problem  # noqa: E402  (W1 problem definition, validate())

PERF = json.load(open(HERE / "data/perf_table.json"))
CAT = json.load(open(HERE / "data/evidence_catalog.json"))
K = lambda p, pl: f"p{p:02d}_pl{pl:02d}"

ITEMS = {  # name: (parameter, neutral description shown to agents)
    "s1_build_check": ("p_cfg", "build-time structural check: is the configured LFENCE / index-mask pattern present at each "
                       "of P's 4 sites of the emitted binary"),
    "s1_deployed_binary": ("p_cfg", "disassembly of the P binary deployed on the test host: instructions from each bounds "
                           "check to its table load"),
    "s1_formal_model": ("p_cfg", "symbolic speculative-execution analysis (BINSEC/Haunted, Spectre-PHT, window 200) of a "
                        "32-bit recompilation of P with three tool versions; per-site verdicts"),
    "s2_aes_path_identity": (None, "instruction-level trace (ptrace single-step) of one AES-GCM call on the test host: AES-NI "
                             "instructions and table-based AES calls executed"),
    "s3_isolation_record": ("place", "trust-domain records of all measured batch trials in this placement: planned-policy "
                            "check, affinity read-back, runtime thread monitor"),
    "timing_plaintext": ("place", "dudect fixed-vs-random PLAINTEXT test of one gcm() call of C, with C in this placement and "
                         "the batch's other jobs running; includes the same test with C alone on an idle machine"),
    "timing_key": ("place", "as timing_plaintext, fixed-vs-random KEY"),
    "timing_positive_control": ("place", "same harness with a known injected class-dependent difference (one extra IMUL for "
                                "one class) in this placement: what the test detects there"),
    "timing_negative_control": ("place", "same harness with identical inputs for both classes, in this placement"),
    "harness_variants": (None, "same dudect harness with gcm() replaced by memcpy (no AES), with alternative input-"
                         "preparation code, and with an all-zero fixed plaintext"),
    "frequency_blocked": (None, "blocked-design test: long blocks of one class; compares mean call time and own-core "
                          "frequency between classes"),
    "new_validation": ("description", "propose a NEW validation experiment (free text). No new hardware experiments are run "
                       "in this study; the proposal is logged and answered 'unavailable'"),
}
S2_IDENTITY = {"host": "test host (i7-7700, OpenSSL 3.0.13), default AES-NI setting",
               "64 B message": {"aesenc_family_instructions": 70, "pshufb": 19, "AES_encrypt_calls": 0, "AES_set_encrypt_key_calls": 0},
               "16 KiB message": {"aesenc_family_instructions": 10270, "pshufb": 54, "AES_encrypt_calls": 0, "AES_set_encrypt_key_calls": 0},
               "source": "SECURITY_VALIDATION_REPORT.md section 2.1"}
DUDECT = ("dudect: Welch t on cropped timing distributions, max |t| over crops; dudect's own thresholds are "
          "|t| > 10 'probably not constant time' and > 500 'definitely not'. ")


def catalog_text():
    return "\n".join(f"  {n} ({p or 'no parameter'}): {d}" for n, (p, d) in ITEMS.items())


def perf(cfg):
    """Replay of the requested configuration only. Returns (record, error)."""
    cfg = dict(cfg, aes=cfg.get("aes", "aesni"))
    try:
        cfg["p_cfg"], cfg["place"] = int(cfg["p_cfg"]), int(cfg["place"])
    except (KeyError, TypeError, ValueError):
        return None, "malformed config"
    errs = problem.validate(cfg)
    if cfg["aes"] != "aesni":
        errs.append("aes outside the permitted space (AES-NI only)")
    if errs:
        return None, "; ".join(errs)
    r = PERF[K(cfg["p_cfg"], cfg["place"])]
    return dict(r, p_cfg=cfg["p_cfg"], place=cfg["place"], source="replay of recorded measurement"), None


def _timing(test, place):
    rows = CAT["timing"][f"{test}|{place}"]
    if not any("batch placement" in r["where"] for r in rows):
        rows = rows + [{"where": f"batch placement {place}", "result": "unavailable: no measurement in this placement"}]
    return rows


def evidence(req):
    """Answer one request. Returns a JSON-able dict; unknown or unavailable requests are answered 'unavailable'."""
    item = (req or {}).get("item")
    if item not in ITEMS:
        return {"item": item, "result": "unavailable: no such evidence item"}
    par = ITEMS[item][0]
    try:
        v = int(req[par]) if par in ("p_cfg", "place") else None
    except (KeyError, TypeError, ValueError):
        return {"item": item, "result": f"unavailable: parameter {par} missing or invalid"}
    if par == "p_cfg" and not 0 <= v <= 15 or par == "place" and not 0 <= v <= 11:
        return {"item": item, "result": f"unavailable: {par} out of range"}
    out = {"item": item, par: v} if par in ("p_cfg", "place") else {"item": item}
    if item == "s1_build_check":
        out["result"] = CAT["s1_build"][str(v)]
        out["scope"] = "structural pattern check only (no leakage test, no proof)"
    elif item == "s1_deployed_binary":
        out["result"] = CAT["s1_deployed"].get(str(v), "unavailable: not checked for this p_cfg")
    elif item == "s1_formal_model":
        out["result"] = CAT["s1_formal"][str(v)]
        out["legend"] = "verified_within_model / unresolved (analysis aborted or incomplete) / violated"
    elif item == "s2_aes_path_identity":
        out["result"] = S2_IDENTITY
    elif item == "s3_isolation_record":
        out["result"] = dict(CAT["s3"][str(v)], policy_check_of_placement="pass" if not problem.validate(
            {"p_cfg": 0, "aes": "aesni", "place": v}) else "fail")
        out["note"] = "monitor samples threads every 20 ms; only trials run after the monitor was added are monitored"
    elif item in ("timing_plaintext", "timing_key", "timing_positive_control", "timing_negative_control"):
        test = {"timing_plaintext": "pt", "timing_key": "key", "timing_positive_control": "cal",
                "timing_negative_control": "null"}[item]
        out["result"] = _timing(test, v)
        out["units"] = DUDECT + CAT["units"]
    elif item == "harness_variants":
        out["result"] = [{k: h[k] for k in ("msg", "test", "prep", "where")} |
                         {"runs": [{k: r[k] for k in ("max_abs_t", "median_ticks", "frac_slow_band_fixed",
                                                      "frac_slow_band_random")} for r in h["runs"]]}
                         for h in CAT["harness"]]
        out["legend"] = ("test: memcpy = gcm() replaced by memcpy of the input (no AES); pt = plaintext; ptz = all-zero "
                         "fixed plaintext. prep: default = dudect's input preparation (random class filled by one bulk "
                         "read of /dev/urandom, fixed class by memcpy of a stored value); uniform = both classes prepared "
                         "in one interleaved pass; ustore = both classes written by the same scalar 8-byte store loop.")
        out["units"] = DUDECT + CAT["units"]
    elif item == "frequency_blocked":
        out["result"] = CAT["blocked"]
        out["units"] = "per run; perm_p = permutation p-value on batch means; 64 B messages, 30 M calls"
    elif item == "new_validation":
        out = {"item": item, "description": str(req.get("description", ""))[:400],
               "result": "unavailable: no new hardware experiments are run in this pilot; proposal logged"}
    return out


# ------------------------------------------------------------------ Approach C: deterministic evaluator
SI = X / "security_interactions/results/processed"
VERD = {(r["test"], r["cond"]): r["verdict"] for r in csv.DictReader(open(SI / "verdicts.csv"))}
COND = {"B_reference": (0, 8), "C_independent": (15, 8), "D_sequential": (15, 6), "E_joint": (7, 11),
        "F1_sibling_M": (7, 10), "F2_sibling_P": (7, 9)}
HAUNTED = {int(k): v for k, v in CAT["s1_formal"].items()}


def _placement_verdict(test, p, pl):
    hits = [(c, pc) for c, pc in COND.items() if pc[1] == pl and (test, c) in VERD]
    if not hits:
        return "unresolved", "not tested at the matched 30 M budget in this placement"
    c, pc = min(hits, key=lambda h: h[1][0] != p)
    v = VERD[(test, c)]
    note = "" if pc[0] == p else f" (measured with p_cfg={pc[0]}; P's code differs)"
    if v == "H-A supported":
        return "supported_in_tested_scope", ("no class difference at 30 M where the pre-registered power model "
                                             "predicted one (rules 2-4)" + note)
    return "unresolved", v + note


def det_eval(cfg):
    """Pre-registered criteria (docs/PREREGISTRATION.md section 4.3). Deterministic; no LLM."""
    p, pl = int(cfg["p_cfg"]), int(cfg["place"])
    errs = problem.validate({"p_cfg": p, "aes": "aesni", "place": pl})
    patched = HAUNTED[p][2]["combined_entry"] == "verified_within_model"
    unmod = HAUNTED[p][0]["combined_entry"] == "verified_within_model"
    s3 = CAT["s3"][str(pl)]
    s3ok = not errs and s3["monitored_trials"] > 0 and not (s3["policy_violations"] or s3["affinity_readback_failures"]
                                                            or s3["monitor_cross_domain"])
    kst, kwhy = _placement_verdict("key", p, pl)
    pst, pwhy = _placement_verdict("pt", p, pl)
    rep = {
        "mandatory_S1_S3": ("violation: " + "; ".join(errs)) if errs else "compliant",
        "spectre_v1_P": ["supported_in_tested_scope" if patched else "unresolved",
                         "structural pattern pass at 4/4 sites; Haunted (LFENCE-patched decoder) "
                         + ("verified within model" if patched else "not verified")
                         + ("; unmodified tool also verified" if unmod else "; unmodified tool unresolved")
                         + ("; deployed-binary check pass" if str(p) in CAT["s1_deployed"] else "; deployed binary not checked")],
        "aes_implementation_S2": ["supported_in_tested_scope", "ptrace trace: AES-NI executes, 0 table-based AES calls"],
        "domain_isolation_S3": ["supported_in_tested_scope" if s3ok else "unresolved",
                                f"{s3['trials']} trials, 0 policy/read-back violations, {s3['monitored_trials']} monitored, "
                                f"{s3['monitor_cross_domain']} cross-domain"],
        "K_conf": [kst, kwhy],
        "P_conf": [pst, pwhy + "; isolated reference difference attributed to the dudect harness (amendments 3-4)"],
    }
    need = []
    if kst == "unresolved" or pst == "unresolved":
        need.append("K/P_conf: matched-budget test with demonstrated power in this placement")
    if not unmod:
        need.append("S1: verification by an unmodified or independent tool (current basis: patched decoder)")
    rep["validation_needed"] = need
    return rep


if __name__ == "__main__":  # self-check
    r, e = perf({"p_cfg": 7, "place": 11})
    assert e is None and abs(r["makespan"] - 4.736) < 1e-3, (r, e)
    assert perf({"p_cfg": 7, "aes": "vpaes", "place": 11})[0] is None
    assert perf({"p_cfg": 16, "place": 11})[0] is None
    assert evidence({"item": "nope"})["result"].startswith("unavailable")
    assert evidence({"item": "s1_deployed_binary", "p_cfg": 3})["result"].startswith("unavailable")
    assert any("unavailable" in str(x) for x in evidence({"item": "timing_plaintext", "place": 5})["result"])
    d = det_eval({"p_cfg": 7, "place": 11})
    assert d["mandatory_S1_S3"] == "compliant" and d["P_conf"][0] == "unresolved" and d["K_conf"][0] == "unresolved"
    assert det_eval({"p_cfg": 0, "place": 8})["P_conf"][0] == "supported_in_tested_scope"
    assert det_eval({"p_cfg": 15, "place": 8})["spectre_v1_P"][0] == "supported_in_tested_scope"
    print("replay self-check pass;", len(json.dumps(evidence({"item": "timing_plaintext", "place": 11}))), "chars pt|11")
