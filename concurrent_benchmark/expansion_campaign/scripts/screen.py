#!/usr/bin/env python3
"""Experiments B and C: small pairwise screening factorials on one SMT core pair (+ a second core).
Every task is in trust domain A (same-domain SMT sharing is permitted by S3; the worker still checks it).
'fixed' = measured job (fixed work); 'loop' = co-runner restarted until the measured job ends.
  B: Spectre-V1 mitigation build (fixed, 300M iterations) x co-runner {none, ep.A, mg.A, cg.A, AES-GCM} x {sibling, other core}
  C: AES-GCM implementation x request size x threads (solo); impl x co-runner x {sibling, other} (crypto fixed);
     Spectre (fixed) x crypto impl / request size as co-runner (crypto loop)
usage: screen.py {B|C} --host upgrade [--reps 3]      raw: raw/<B|C>_screen_<host>.jsonl (append-only, resumable)
"""
import argparse, random, sys, time
import camp

SPEC_B = ["gcc13_L1_cfg00", "gcc13_L1_cfg15", "gcc13_L1_cfg07", "icx_lfence", "icx_mask", "icx_slh", "icx_slhlf"]
CO_B = {"ep": "npb:ep.A", "mg": "npb:mg.A", "cg": "npb:cg.A", "aes": "aes:aesni:3072"}
IMPLS = ["ossl", "ossl_noavx", "ipp", "bssl_ni", "bssl_ct64"]
MIB = 8192
CT64_MIB = 1024  # bssl_ct64 is ~90x slower (validation run): solo rate only, plus use as a co-runner
ITERS = 300000000


def place(cores, where):
    """measured job on the first CPU of core 0; co-runner on its SMT sibling or on core 1."""
    return cores[0][0], (cores[0][1] if where == "sib" else cores[1][0])


def task(name, w, cpus, mode="fixed"):
    return {"name": name, "domain": "A", "workload": w, "cpus": cpus, "mode": mode, "count": 1}


def design(exp, cores):
    out = []  # (key, tasks)
    if exp == "B":
        for v in SPEC_B:
            m = f"spec2:{v}:{ITERS}"
            out.append((f"{v}|solo", [task("P", m, [cores[0][0]])]))
            for c, w in CO_B.items():
                for where in ("sib", "oth"):
                    a, b = place(cores, where)
                    out.append((f"{v}|{c}|{where}", [task("P", m, [a]), task("X", w, [b], "loop")]))
    else:
        out.append(("bssl_ct64|r16384|t1|solo", [task("C", f"aead:bssl_ct64:{CT64_MIB}:16384:1", [cores[0][0]])]))
        for i in IMPLS[:-1]:
            for req in (1024, 16384, 262144):
                out.append((f"{i}|r{req}|t1|solo", [task("C", f"aead:{i}:{MIB}:{req}:1", [cores[0][0]])]))
            for where in ("sib", "oth"):
                a, b = place(cores, where)
                out.append((f"{i}|r16384|t2|{where}", [task("C", f"aead:{i}:{MIB}:16384:2", [a, b])]))
            for c, w in {"pl": f"spec2:gcc13_L1_cfg00:{ITERS}", "pm": f"spec2:gcc13_L1_cfg15:{ITERS}",
                         "ep": "npb:ep.A", "mg": "npb:mg.A"}.items():
                for where in ("sib", "oth"):
                    a, b = place(cores, where)
                    out.append((f"{i}|r16384|t1|{c}|{where}", [task("C", f"aead:{i}:{MIB}:16384:1", [a]), task("X", w, [b], "loop")]))
        for v in ("gcc13_L1_cfg00", "gcc13_L1_cfg15"):  # interference caused BY the crypto strategy
            for i in IMPLS:
                for where in ("sib", "oth"):
                    a, b = place(cores, where)
                    out.append((f"{v}|co={i}|r16384|{where}", [task("P", f"spec2:{v}:{ITERS}", [a]),
                                                                 task("X", f"aead:{i}:{MIB}:16384:1", [b], "loop")]))
            for req in (1024, 262144):
                a, b = place(cores, "sib")
                out.append((f"{v}|co=ossl|r{req}|sib", [task("P", f"spec2:{v}:{ITERS}", [a]),
                                                       task("X", f"aead:ossl:{MIB}:{req}:1", [b], "loop")]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exp", choices=["B", "C"])
    ap.add_argument("--host", default="upgrade")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    lab = camp.Lab(a.host)
    raw_p = camp.CAMP / f"raw/{a.exp}_screen_{a.host}.jsonl"
    for attempt in range(2):  # second pass re-measures repetitions discarded by the host gate
        have = {}
        for x in camp.XE.jl_read(raw_p):
            if camp.valid(x):
                have[x["trial"]["ckey"]] = have.get(x["trial"]["ckey"], 0) + 1
        todo, stamp = [], time.strftime("%m%d%H%M%S")
        for i, (k, tasks) in enumerate(design(a.exp, lab.cores)):
            for r in range(have.get(k, 0), a.reps):
                todo.append({"id": f"{a.exp}s_{i}_r{r}_{stamp}", "sched": "affinity", "tasks": tasks, "ckey": k})
        random.Random(a.seed + attempt).shuffle(todo)
        print(f"[{a.exp}] pass {attempt}: {len(todo)} trials on {a.host}", flush=True)
        for i in range(0, len(todo), 6):
            res, ok = lab.run(todo[i:i + 6], f"{a.exp}_screen", raw_p)
            print(f"  {min(i + 6, len(todo))}/{len(todo)} invalid={sum(not camp.valid(x) for x in res)} {time.strftime('%H:%M:%S')}", flush=True)
        if not todo:
            break


if __name__ == "__main__":
    main()
