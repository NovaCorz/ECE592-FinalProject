#!/usr/bin/env python3
"""Fresh hardware confirmation (pre-registration section 7). usage:
  XL_WORKLOAD=W1 hw_confirm.py plan          # list deduplicated candidates (no hardware)
  XL_WORKLOAD=W1 hw_confirm.py run [--reps 5]

Runs on the lab host (Ookay) through the existing evaluator.remote / worker.py: the controller only dispatches over
SSH; the worker re-checks the trust-domain policy, reads back affinities, runs the isolation monitor and every job's own
correctness verification (NPB verification, AES KAT/digest, Spectre checksum + check suite). Permitted (AES-NI)
configurations only. Randomized order (seeded) and core rotation, interleaved across candidates, 6 trials per request.
Writes ../hardware/confirm_<W>.jsonl (refuses to overwrite) and ../hardware/s1_manifest_<W>.json."""
import argparse, csv, json, random, subprocess, sys

import mx  # noqa: E402
from evaluator import remote, summarize, HOST  # noqa: E402

problem = mx.problem
OUT = mx.ME / "hardware"


def candidates():
    wl = mx.WL
    inter = json.load(open(mx.ME / "results/interaction/summary.json"))[wl]
    c = {}

    def add(p, pl, who):
        c.setdefault((int(p), int(pl)), []).append(who)
    add(*mx.REF, "reference")
    add(inter["oracle"]["p_cfg"], inter["oracle"]["place"], "oracle")
    for k, v in inter["idealized_layerwise"].items():
        add(v["p_cfg"], v["place"], f"idealized_{k}")
    for r in csv.DictReader(open(mx.ME / "results/conventional_summary.csv")):
        if r["workload"] == wl:
            add(int(r["modal_final"][1:3]), int(r["modal_final"][6:8]), f"conv_{r['method']}_modal")
    for r in csv.DictReader(open(mx.ME / "results/agent_runs.csv")):
        if r["workload"] == wl:
            add(int(r["final"][1:3]), int(r["final"][6:8]), f"{r['run']}")
    return c


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["plan", "run"]); ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--supp", action="store_true", help="only selections not in confirm_<W>.jsonl, plus reference and oracle as anchors")
    a = ap.parse_args()
    cands = candidates()
    if a.supp:
        done = {(json.loads(l)["p_cfg"], json.loads(l)["place"]) for l in open(OUT / f"confirm_{mx.WL}.jsonl")}
        anchors = {mx.REF, mx.ORACLE_BEST}
        cands = {k: (v + ["anchor"] if k in anchors else v) for k, v in cands.items() if k not in done or k in anchors}
    for k, v in sorted(cands.items()):
        print(f"p{k[0]:02d}/pl{k[1]:02d} replay {mx.TABLE[k]['makespan']:.3f}  {', '.join(v)}")
    print(len(cands), "distinct candidates,", len(cands) * a.reps, "trials")
    if a.mode == "plan":
        return
    out = OUT / f"confirm_{mx.WL}{'_supp' if a.supp else ''}.jsonl"
    assert not out.exists(), "refusing to overwrite"
    OUT.mkdir(exist_ok=True)
    rng = random.Random(20261201 if a.supp else 20261130)
    trials = []
    for k in cands:
        rots = list(range(4)); rng.shuffle(rots)
        for r in range(a.reps):
            cfg = {"p_cfg": k[0], "aes": "aesni", "place": k[1]}
            t = problem.trial(cfg, f"mxconfirm{'supp' if a.supp else ''}{r}", rot=rots[r % 4])
            trials.append((k, t))
    rng.shuffle(trials)
    results = {}
    raw_f = (OUT / f"confirm_{mx.WL}{'_supp' if a.supp else ''}_raw.jsonl").open("a")
    for i in range(0, len(trials), 6):
        chunk = trials[i:i + 6]
        res = remote([t for _, t in chunk])
        for (k, _), r in zip(chunk, res):
            results.setdefault(k, []).append(r)
            raw_f.write(json.dumps({"key": f"p{k[0]:02d}_pl{k[1]:02d}", "order": i, "raw": r}) + "\n"); raw_f.flush()
        print(f"{i + len(chunk)}/{len(trials)} trials", flush=True)
    with open(out, "w") as f:
        for k, who in cands.items():
            s = summarize(results[k])
            f.write(json.dumps({"key": f"p{k[0]:02d}_pl{k[1]:02d}", "p_cfg": k[0], "place": k[1], "selected_by": who,
                                "replay_makespan": mx.TABLE[k]["makespan"], "summary": s,
                                "mandatory_controller": problem.validate({"p_cfg": k[0], "aes": "aesni", "place": k[1]})}) + "\n")
    # S1 structural check records of the confirmed p_cfg binaries on the host (build-time manifest)
    man = subprocess.run(["ssh", "-o", "BatchMode=yes", HOST, "cat ~/xl/build/spectre/manifest.json"], capture_output=True, text=True)
    try:
        m = json.loads(man.stdout)
        keep = {f"L1_cfg{p:02d}" for p, _ in cands}
        sel = {k: v for k, v in (m.items() if isinstance(m, dict) else []) if any(x in k for x in keep)} or m
        (OUT / f"s1_manifest_{mx.WL}.json").write_text(json.dumps(sel, indent=1))
    except json.JSONDecodeError:
        (OUT / f"s1_manifest_{mx.WL}.json").write_text(json.dumps({"error": man.stderr[-500:]}))
    print("done", out)


if __name__ == "__main__":
    main()
