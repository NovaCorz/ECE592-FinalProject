#!/usr/bin/env python3
"""LLM prediction quality vs a naive predictor (incumbent best measured makespan at decision time).
Writes results/processed/opt_predictions.csv and prints per-run summary."""
import glob, json, pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
rows = []
for dec in sorted(glob.glob(str(ROOT / "results/raw/opt_ookay/runs/*/decisions.jsonl"))):
    rd = pathlib.Path(dec).parent
    evs = {e["n"]: e for e in map(json.loads, open(rd / "evaluations.jsonl"))}
    for d in map(json.loads, open(dec)):
        dd = d.get("decision") or {}
        if "n_next" not in d or dd.get("action") not in ("evaluate", "repeat"):
            continue
        pred = dd.get("predicted_makespan") or (dd.get("prediction") or {}).get("makespan")
        e = evs.get(d["n_next"])
        if not isinstance(pred, (int, float)) or not e or e["kind"] != "eval" or not e["summary"]["valid"]:
            continue
        inc = min(x["summary"]["makespan"] for n, x in evs.items() if n < d["n_next"] and x["kind"] == "eval")
        y = e["summary"]["makespan"]
        rows.append(dict(run=rd.name, n=d["n_next"], action=dd["action"], pred=pred, actual=y, incumbent=inc,
                         ape_llm=abs(pred - y) / y * 100, ape_naive=abs(inc - y) / y * 100,
                         dir_ok=(pred < inc) == (y < inc)))
df = pd.DataFrame(rows)
df.to_csv(ROOT / "results/processed/opt_predictions.csv", index=False)
g = df.groupby("run").agg(n=("n", "size"), mape_llm=("ape_llm", "mean"), mape_naive=("ape_naive", "mean"),
                          median_ape_llm=("ape_llm", "median"), dir_acc=("dir_ok", "mean"))
print(g.round(2).to_string())
print("all:", df.ape_llm.mean().round(2), df.ape_naive.mean().round(2), df.dir_ok.mean().round(2))
