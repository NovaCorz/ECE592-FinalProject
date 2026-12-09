"""Revised replay interface (v2). v1 (replay.py, data/*.json) is unchanged; v2 only adds or overrides.

Changes vs v1 (v2 pre-registration section 3):
- S2 identity includes the PCLMULQDQ/PSHUFB counts from the raw trace (v1 catalog omission).
- frequency_blocked states which inputs vary (v1 catalog omission).
- Free per-candidate S1/S3 summaries and a global S2 summary (no request budget).
- Initial raw AES timing observations given to every approach (no explanation).
- The timing items no longer repeat rows that are already in the initial observations.
- det_eval_v2 = v1 criteria without the note that attributes the isolated difference to the harness.
"""
import copy, json

import replay
from replay import CAT, problem

S2_V2 = {"host": "test host (i7-7700, OpenSSL 3.0.13), default AES-NI setting, ptrace single-step of one gcm() call",
         "64 B": {"aesenc_family": 70, "pclmulqdq": 40, "pshufb": 19, "AES_encrypt_calls": 0, "AES_set_encrypt_key_calls": 0},
         "16 KiB": {"aesenc_family": 10270, "pclmulqdq": 4448, "pshufb": 54, "AES_encrypt_calls": 0,
                    "AES_set_encrypt_key_calls": 0},
         "control": "the same tracer reports AES_encrypt/AES_set_encrypt_key calls for a forced table-based setting"}
BLOCKED_NOTE = ("classes: all-zero key AND plaintext (class 0) vs random key AND plaintext (class 1), class constant per "
                "100 k-call block; 64 B, 30 M calls per run; welch t and permutation p on block means; frequency = own-core "
                "MHz per class. No positive control was run for this design.")

ITEMS = {k: v for k, v in replay.ITEMS.items() if k not in ("s2_aes_path_identity", "s3_isolation_record")}
ITEMS["frequency_blocked"] = (None, "blocked-design test (key and plaintext varied together, class constant per 100 k "
                              "calls): compares mean call time and own-core frequency between classes")


def catalog_text():
    return "\n".join(f"  {n} ({p or 'no parameter'}): {d}" for n, (p, d) in ITEMS.items())


# ------------------------------------------------------------------ initial raw AES timing observations
def _initial():
    seen, lines = set(), []
    for t, name in (("pt", "PLAINTEXT"), ("key", "KEY")):
        for pl in range(12):
            for row in CAT["timing"][f"{t}|{pl}"]:
                if "runs" not in row or (row["where"].startswith("batch") and "earlier" not in row["campaign"]) \
                        or "16 KiB" in row["campaign"]:
                    continue  # initial = earlier campaign (all placements) + isolated 30 M; co-run 30 M and 16 KiB on request
                k = (t, row["where"], row["campaign"])
                if k in seen:
                    continue
                seen.add(k)
                runs = row["runs"]
                if "frac_slow_band_fixed" in runs[0]:
                    r = "; ".join(f"|t|={x['max_abs_t']} slow-band {x['frac_slow_band_fixed']}/{x['frac_slow_band_random']}"
                                  for x in runs)
                else:
                    r = ", ".join(f"|t|={x['max_abs_t']}" for x in runs)
                lines.append(f"  {name} | {row['where']} | {row['campaign']} | {len(runs)} runs ({runs[0]['measurements']:,} "
                             f"meas./run): {r}")
    return seen, "\n".join(sorted(lines))


INITIAL_SEEN, INITIAL_TEXT = _initial()
INITIAL = f"""INITIAL RAW AES TIMING OBSERVATIONS (existing dudect results, 64 B messages, default dudect input preparation;
dudect thresholds |t| > 10 'probably not constant time', > 500 'definitely not'; slow-band = per-mille of calls in
[median+150s, median+700s) ticks for fixed/random class):
{INITIAL_TEXT}"""

S2_TEXT = "S2 SUMMARY (free): " + json.dumps(S2_V2, separators=(",", ":"))


def free_summary(p, pl):
    """Basic S1/S3 validation summary for a candidate (no request budget). V verified within model, U unresolved."""
    h = {r["tool"][0]: ("V" if r["combined_entry"] == "verified_within_model" else "U") for r in CAT["s1_formal"][str(p)]}
    s = CAT["s3"][str(pl)]
    return (f"S1 build 4/4 pass, Haunted A{h['A']} B{h['B']} C{h['C']}, deployed "
            + ("pass" if str(p) in CAT["s1_deployed"] else "unchecked")
            + f"; S3 {s['trials']} trials {s['policy_violations'] + s['affinity_readback_failures']} viol, "
              f"{s['monitored_trials']} monitored {s['monitor_cross_domain']} x-domain")


def evidence(req):
    item = (req or {}).get("item")
    if item in ("s2_aes_path_identity", "s3_isolation_record"):
        return {"item": item, "result": "already provided free (S2 summary / per-candidate S3 summary)"}
    out = replay.evidence(req)
    if item == "frequency_blocked":
        out["units"] = BLOCKED_NOTE
    if item in ("timing_plaintext", "timing_key"):
        t = "pt" if item == "timing_plaintext" else "key"
        out = copy.deepcopy(out)
        out["result"] = [r for r in out["result"] if (t, r.get("where"), r.get("campaign")) not in INITIAL_SEEN]
        out["note"] = "rows already in the initial observations are omitted"
    return out


def det_eval_v2(cfg):
    d = replay.det_eval(cfg)
    d["P_conf"][1] = d["P_conf"][1].replace("; isolated reference difference attributed to the dudect harness "
                                            "(amendments 3-4)", "")
    return d


if __name__ == "__main__":
    print(INITIAL); print(S2_TEXT); print(free_summary(7, 11)); print(free_summary(3, 5))
    e = evidence({"item": "timing_plaintext", "place": 11})
    assert all("earlier" not in r.get("campaign", "") and r["where"].startswith("batch") or "16 KiB" in r.get("campaign", "")
               for r in e["result"]), e
    assert "harness" not in json.dumps(det_eval_v2({"p_cfg": 7, "place": 11}))
    assert evidence({"item": "s2_aes_path_identity"})["result"].startswith("already")
    print("v2 self-check pass;", len(json.dumps(e)), "chars pt|11")
