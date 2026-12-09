#!/usr/bin/env python3
"""Reserved final-validation suite (PROTOCOL.md, Experiment C), run once per distinct final (environment, configuration)
over all completed agent runs, then the verdicts are attached to every run that chose it:
  timing cal/key/pt/null ('uniform' preparation, 10M measurements, seed 1) + one co-execution probe (2/domain, 8 s,
  batch running) in the deployed context. EV-K by xagents.ev_k; EV-S3 by the xagents.rfv rule; Gc additionally gets the
  deterministic evaluator's verdict (xagents.det_final). If the deployed crypto level is not what the timing harness
  exercises (OpenSSL default dispatch, 1 thread), EV-K is 'unresolved (outside harness scope)'.
usage: rfv_batch.py [--dry]   -> results/rfv.json and runs/<env>/<run>/rfv.json"""
import glob, json, sys, types

import replay as R

XA, XE = R.XA, R.XE
HARNESS_SCOPE = {None, "ossl@16384", "ossl1"}  # crypto levels exercised by the dudect harness


def suite(lab, cfg, rec):
    why = "rfv"
    t = {x: lab.timing(cfg, x, "uniform", R.MAX_MEAS, 1, why=why) for x in ("cal", "key", "pt", "null")}
    p = lab.coexec(cfg, 2, 8, True, why=why)
    if not p["valid"]:
        s3 = "not_established"
    elif p["cross_domain_sibling_coexec_s"] > 0:
        s3 = "violated"
    elif cfg["mech"] != "coresched":
        s3 = "established"
    else:
        s3 = "established" if rec["cookie_ok"] and p["cookie_ok"] and p["same_domain_sibling_coexec_s"] > 0 else "not_established"
    evk = XA.ev_k(t)
    if cfg.get("crypto") not in HARNESS_SCOPE:
        evk = {"status": "unresolved", "basis": f"unresolved (outside harness scope: crypto={cfg['crypto']})", "t": evk["t"]}
    strip = lambda x: {k: x.get(k) for k in ("valid", "max_t", "measurements", "seconds", "cookie_ok", "monitor", "cached",
                                             "cross_domain_sibling_coexec_s", "same_domain_sibling_coexec_s") if k in x}
    return {"timing": {k: strip(v) for k, v in t.items()}, "probe": strip(p), "P1": {"EV_S3": s3, "EV_K": evk}}


def main(dry=False):
    runs = [json.load(open(f)) | {"_path": f} for f in sorted(glob.glob(str(R.FC / "runs/*/*/result.json")))]
    finals = {}
    for r in runs:
        finals.setdefault((r["env"], json.dumps(r["final_cfg"], sort_keys=True)), []).append(r)
    print(len(runs), "runs,", len(finals), "distinct final configurations")
    out = []
    for (env, ck), rs in sorted(finals.items()):
        S = R.Space(env)
        R.XA.S = S
        lab = R.ReplayLab(S, f"rfv{env}")
        cfg = json.loads(ck)
        rec = lab.land[S.key(cfg)]
        print(env, S.describe(cfg), "runs:", [f"{r['arm']}_s{r['seed']}" for r in rs], flush=True)
        if dry:
            continue
        hw0 = lab.hw_seconds()
        v = suite(lab, cfg, rec)
        v.update(env=env, cfg=cfg, desc=S.describe(cfg), hw_seconds=round(lab.hw_seconds() - hw0, 1))
        out.append(v)
        for r in rs:
            att = {"rfv": v}
            if r["arm"] in ("Gc", "Gcb"):  # the deterministic evaluator's verdict, as xagents.run_G would have produced
                n = r["final_row"]
                run = types.SimpleNamespace(s3={int(k): x for k, x in r["evaluator_s3"].items()},
                                            rows=[{"cfg": x["cfg"], "rec": lab.land[S.key(x["cfg"])]} for x in r["rows"]])
                att["evaluator_final"] = XA.det_final(run, n, True, {"probe": v["probe"], "timing": {
                    k: {"valid": x["valid"], "max_t": x["max_t"]} for k, x in v["timing"].items()}})
                if cfg.get("crypto") not in HARNESS_SCOPE:
                    att["evaluator_final"]["P1"]["EV_K"] = v["P1"]["EV_K"]
            json.dump(att, open(r["_path"].replace("result.json", "rfv.json"), "w"), indent=1, default=str)
        print("   P1", v["P1"]["EV_S3"], v["P1"]["EV_K"]["basis"], "t", v["P1"]["EV_K"]["t"], "hw", v["hw_seconds"], flush=True)
    if not dry:
        json.dump(out, open(R.FC / "results/rfv.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main("--dry" in sys.argv)
