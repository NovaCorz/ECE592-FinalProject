#!/usr/bin/env python3
"""Amendment 3: optional W2 timing validation at p07/pl11 (existing dudect histogram harness, lab host only).
usage: XL_WORKLOAD=W2 w2_timing.py    -> ../hardware/dudect_W2/{trials.jsonl, <name>.json}"""
import json, random, re, subprocess
import mx  # noqa: E402  (W2 problem via XL_WORKLOAD)
from evaluator import remote, HOST  # noqa: E402

assert mx.WL == "W2"
problem = mx.problem
OUT = mx.ME / "hardware/dudect_W2"
SEED0 = {"pt": 70000, "key": 71000, "null": 72000, "cal": 73000}
B = 30000000


def make(test, run, impl="aesni", param=None):
    name = f"MX_W2_p07pl11_{test}_r{run}_{impl}" + (f"_{param}" if param is not None else "")
    spec = f"dudecth:{impl}:{test}:{B}:{SEED0[test] + run}:{name}" + (f":{param}" if param is not None else "")
    tr = problem.trial({"p_cfg": 7, "aes": "aesni", "place": 11}, "mxw2t", rot=run % 4)
    for x in tr["tasks"]:
        if x["name"] == "C":
            x.update(workload=spec, count=1, mode="fixed", delay=3.0)
        else:
            x["mode"] = "loop"
    tr.update(id=name, rot_mod=1, timeout=2400)
    return tr, {"test": test, "run": run, "impl": impl, "param": param, "name": name}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plan = ([make("cal", r, param=1) for r in range(3)] + [make("key", r) for r in range(3)]
            + [make("pt", r, "aesni_v2", "uniform") for r in range(3)] + [make("null", r) for r in range(2)])
    random.Random("mx-w2-timing").shuffle(plan)
    f = OUT / "trials.jsonl"
    done = {json.loads(l)["meta"]["name"] for l in open(f)} if f.exists() else set()
    for tr, meta in plan:
        if meta["name"] in done:
            continue
        rec = remote([tr], timeout=3000)[0]
        tail = rec.get("instances", {}).get("C", [{}])[0].get("tail", "")
        ts = [float(x) for x in re.findall(r"max t:\s+([+-][\d.]+)", tail)]
        meta["final_max_t"] = ts[-1] if ts else None
        subprocess.run(["rsync", "-a", f"{HOST}:xl/security_interactions/results/raw/hist/{meta['name']}.json", str(OUT) + "/"])
        for L in rec.get("instances", {}).values():
            for i in L:
                if "tail" in i and "DUDECT" not in i["tail"]:
                    i["tail"] = i["tail"][-200:]
        iso = rec.get("isolation") or {}
        open(f, "a").write(json.dumps({"meta": meta, "record": rec}) + "\n")
        print(meta["name"], rec.get("status"), rec.get("all_ok"), "viol", rec.get("violations"), "x-dom", iso.get("n_cross_domain"),
              "max_t", meta["final_max_t"], flush=True)


if __name__ == "__main__":
    main()
