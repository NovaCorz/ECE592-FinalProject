#!/usr/bin/env python3
"""LLM agent (Qwen / Gemma via Ollama) that tunes the three security layers using real measurements.
--mode joint    : one search over all knobs (A,B,C,D,aes,sched) with the full budget
--mode isolated : each layer optimised separately (others frozen at the conservative baseline), then combined"""
import argparse, json, os, re, time, requests
from common import *

MODELS = {"qwen": os.environ.get("QWEN_MODEL", "qwen3:14b"), "gemma": os.environ.get("GEMMA_MODEL", "gemma3:12b")}

SYSTEM = """You are a performance engineer tuning security mechanisms at three system layers on real hardware.
WORKLOAD: a request handler. Per request: (1) 15 bounds-checked table lookups on attacker-influenced indices (Spectre-v1 gadget sites; calls per request A=8, B=1, C=2, D=4) whose results feed the plaintext; (2) AES-128 encryption of 4 blocks; (3) requests are processed by worker threads pinned to CPUs while an untrusted co-tenant thread runs elsewhere.
KNOBS:
 spectre layer, sites A,B,C,D, each in {{0,1,2}}: 0 = no mitigation, 1 = LFENCE after the bounds check, 2 = branchless index masking (cmp/sbb mask).
 aes layer, knob 'aes' in {{0,1,2,3,4}}: 0 = table-lookup S-box (secret-dependent memory accesses), 1 = constant-time software, S-box by scanning all 256 entries, 2 = constant-time software, S-box computed arithmetically in GF(2^8), 3 = AES-NI one block at a time, 4 = AES-NI four blocks interleaved.
 sched layer, knob 'sched' in {{0,1,2,3}}: 0 = one worker on CPU {core}, co-tenant on another physical core; 1 = two workers on CPU {core} and its SMT sibling, co-tenant on another physical core; 2 = two workers on two different physical cores, co-tenant on a third; 3 = one worker, co-tenant on the worker's SMT sibling.
SECURITY POLICY (hard constraint, verified by the harness on every measurement): A, B, C must be 1 or 2; aes must not be 0; sched must not be 3 (a worker must never share a physical core with the co-tenant). D may be 0.
METRIC: median_ns = wall-clock nanoseconds per request (lower is better). Settings in different layers may interact: the best setting for one layer can change when another layer changes.
MACHINE:
{hw}
Secure values that exist on this machine: {space}
TASK: {task}
You may take at most {budget} measurements. Reply with exactly ONE JSON object and nothing else:
{{"reasoning":"<brief microarchitectural reasoning>","action":"bench","config":{example}}}
{{"reasoning":"...","action":"counters","config":{example}}}   (like bench, plus perf counters of the worker threads if available)
{{"reasoning":"...","action":"finish","config":{example}}}   (submit your final answer)"""


def hw_summary(mid, label, core):
    keys = ("Model name", "Vendor ID", "Thread(s) per core", "microcode", "spectre_v1", "spectre_v2", "L1d", "L2", "L3", "aes avx2")
    f = ROOT / "data" / mid / "baseline" / "info.txt"
    lines = [l.strip() for l in f.read_text().splitlines() if any(k in l for k in keys)] if f.exists() else []
    return "\n".join(lines)[:1400] + f"\nBase logical CPU: {core} (label '{label}')"


def extract_json(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    i, j = text.find("{"), text.rfind("}")
    if i < 0 or j <= i: return None
    try: return json.loads(text[i:j + 1])
    except Exception: return None


def chat(key, msgs, seed, host):
    body = {"model": MODELS[key], "messages": msgs, "stream": False, "format": "json",
            "options": {"temperature": 0.2, "num_ctx": 8192, "seed": seed}}
    if key == "qwen": body["think"] = False          # remove this line if your Ollama version rejects it
    r = requests.post(f"{host}/api/chat", json=body, timeout=900); r.raise_for_status()
    return r.json()


def run_stage(stage, ctx, knobs, budget, base_cfg, base_res, log):
    """One agent conversation optimising `knobs`; every other knob stays at base_cfg. Returns (best_cfg, stats)."""
    target, label, core, key, mid, sp, seed0, host = (ctx[k] for k in ("target", "label", "core", "key", "mid", "space", "seed", "host"))
    example = json.dumps({k: base_cfg[k] for k in knobs})
    frozen = {k: base_cfg[k] for k in KEYS if k not in knobs}
    task = ("Find the fastest SECURE configuration over ALL knobs (A,B,C,D,aes,sched), starting from the conservative baseline "
            f"{cfg_str(base_cfg)}." if len(knobs) == len(KEYS) else
            f"Optimise ONLY the '{stage}' layer (knobs {knobs}). All other knobs are frozen at {json.dumps(frozen)}; put only your layer's knobs in config.")
    sysmsg = SYSTEM.format(core=core, hw=hw_summary(mid, label, core), space=json.dumps({k: sp[k] for k in knobs}), task=task, budget=budget, example=example)
    msgs = [{"role": "system", "content": sysmsg},
            {"role": "user", "content": f"Baseline {cfg_str(base_cfg)}: median_ns={base_res['median_ns']} mad_ns={base_res['mad_ns']} security={base_res['security']}. Begin."}]
    used, tokens, llm_s, finished = 0, 0, 0.0, False
    best = (base_res["median_ns"], dict(base_cfg)); final = None
    for step in range(budget * 2 + 4):
        t = time.time(); r = chat(key, msgs, seed0 * 1000 + step, host); llm_s += time.time() - t
        tokens += r.get("eval_count", 0) + r.get("prompt_eval_count", 0)
        content = r["message"]["content"]; msgs.append({"role": "assistant", "content": content})
        act = extract_json(content); fb, cfg = None, None
        if not act or act.get("action") not in ("bench", "counters", "finish"):
            fb = "Invalid reply. Respond with exactly one JSON object as specified."
        else:
            try:
                cfg = dict(base_cfg)
                for k in knobs:
                    v = int(act["config"][k]); assert v in ALLVALS[k]; cfg[k] = v
            except Exception:
                fb = f"Invalid config: need integer values for exactly these knobs: {knobs}."
        if fb is None:
            if act["action"] == "finish":
                res = measure(target, label, core, cfg)
                if res.get("unavailable"): fb = f"REJECTED: unavailable on this machine ({res['unavailable']})."
                elif res["security"] != "PASS": fb = f"REJECTED: security={res['security']} (spectre={res['sec_spectre']} aes={res['sec_aes']} sched={res['sec_sched']}). Fix and finish again."
                else: final = cfg; finished = True
            elif used >= budget: fb = "Measurement budget exhausted. Send a finish action now."
            else:
                res = measure(target, label, core, cfg, perf=(act["action"] == "counters")); used += 1
                if res.get("unavailable"): fb = f"UNAVAILABLE on this machine ({res['unavailable']}). measurements left: {budget - used}"
                else:
                    if res["security"] == "PASS" and res["median_ns"] < best[0]: best = (res["median_ns"], cfg)
                    fb = (f"RESULT config={cfg_str(cfg)} median_ns={res['median_ns']} min_ns={res['min_ns']} mad_ns={res['mad_ns']} "
                          f"security={res['security']} (spectre={res['sec_spectre']} aes={res['sec_aes']} sched={res['sec_sched']}) {res['counters']} | measurements left: {budget - used}")
        log.write(json.dumps({"stage": stage, "step": step, "assistant": content, "feedback": fb}) + "\n"); log.flush()
        if final: break
        msgs.append({"role": "user", "content": fb})
    return (final or best[1]), {"calls": used, "tokens": tokens, "llm_s": llm_s, "finished": finished}


def episode(mid, m, label, core, key, mode, trial, args):
    tool = f"agent_{key}_{mode}"; out = ROOT / "data" / mid / "workflows" / f"{tool}_{label}_t{trial}"; out.mkdir(parents=True, exist_ok=True)
    target = m["target"]; t_start = time.time(); sp = space(mid, label); base = baseline(mid, label)
    base_res = measure(target, label, core, base)
    ctx = {"target": target, "label": label, "core": core, "key": key, "mid": mid, "space": sp, "seed": trial, "host": args.host}
    log = open(out / "transcript.jsonl", "w"); stats = {"calls": 0, "tokens": 0, "llm_s": 0.0, "finished": True}
    def add(s):
        for k in ("calls", "tokens", "llm_s"): stats[k] += s[k]
        stats["finished"] &= s["finished"]
    if mode == "joint":
        cfg, s = run_stage("joint", ctx, KEYS, args.budget, base, base_res, log); add(s)
    else:                                                    # each layer separately, others frozen at the baseline
        cfg = dict(base); per = max(1, (args.budget - 1) // 3)
        for layer, knobs in LAYERS.items():
            c, s = run_stage(layer, ctx, knobs, per, base, base_res, log); add(s)
            for k in knobs: cfg[k] = c[k]
        stats["calls"] += 1                                  # the combination is measured once
    res = measure(target, label, core, cfg)
    if res.get("unavailable") or res["security"] != "PASS": cfg, res = dict(base), base_res      # safety net
    rec = {"machine": mid, "label": label, "core": core, "tool": tool, "trial": trial, "model": MODELS[key], "mode": mode,
           "config": cfg, "security": res["security"], "median_ns": res["median_ns"], "baseline_median_ns": base_res["median_ns"],
           "bench_calls": stats["calls"], "llm_tokens": stats["tokens"], "llm_seconds": round(stats["llm_s"], 1),
           "wall_seconds": round(time.time() - t_start, 1), "finished_by_agent": stats["finished"]}
    (out / "final.json").write_text(json.dumps(rec, indent=2)); print(json.dumps(rec))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=MODELS, required=True); ap.add_argument("--mode", choices=("joint", "isolated"), default="joint")
    ap.add_argument("--machine", default="all"); ap.add_argument("--trial", type=int, default=1)
    ap.add_argument("--budget", type=int, default=15); ap.add_argument("--host", default="http://127.0.0.1:11434")
    a = ap.parse_args()
    for mid, m in machines().items():
        if a.machine not in ("all", mid): continue
        for label, core in m["runs"]: episode(mid, m, label, core, a.model, a.mode, a.trial, a)
