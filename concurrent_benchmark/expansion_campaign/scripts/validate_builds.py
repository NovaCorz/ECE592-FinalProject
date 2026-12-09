#!/usr/bin/env python3
"""Structural inspection of the Spectre-V1 mitigation binaries (Experiment B admission, static only).

For each binary and each of the 4 protected sites: locate the bounds compare + branch and the table load, then check
the mitigation-specific rule. SLH binaries are additionally checked for the interprocedural predicate state
(state taken from RSP high bits at entry, merged back into RSP before calls/returns) and for hardening in the caller.
Evidence level: structural pattern check of the emitted code. It is NOT a formal proof or a leakage test.
usage: validate_builds.py BINARY:KIND ... > results/build_validation.json      KIND in lfence|mask|slh|slhlf
"""
import json, re, subprocess, sys


def body(asm, fn):
    m = re.search(rf"^[0-9a-f]+ <{fn}>:\n(.*?)(?=^[0-9a-f]+ <|\Z)", asm, re.M | re.S)
    return [l.split("\t", 1)[-1].strip() for l in m.group(1).splitlines() if "\t" in l] if m else None


def site_check(ins, kind):
    idx = lambda pat, start=0: next((i for i in range(start, len(ins)) if re.search(pat, ins[i])), None)
    cmp_, br = idx(r"^cmp\s"), idx(r"^j(a|ae|b|be)\s")
    load = idx(r"^mov\s+eax,DWORD PTR \[")
    if None in (cmp_, br, load) or not cmp_ < br < load:
        return False, "bounds check / load not found in the expected order"
    between, after = ins[br + 1:load], ins[load + 1:]
    has = lambda L, p: any(re.search(p, x) for x in L)
    if kind == "lfence":
        ok = has(between, r"^lfence") and not has(ins, r"^(sbb|cmov)")
    elif kind == "mask":
        ok = has(between, r"^sbb\s") and has(between, r"^and\s") and not has(ins, r"^lfence")
    elif kind == "slhlf":
        ok = has(between, r"^lfence")
    elif kind == "slh":
        st = re.search(r"^sar\s+(\w+),0x3f", "\n".join(ins), re.M)  # predicate state from RSP
        if not st:
            return False, "no predicate-state load from RSP"
        s = st.group(1)
        s32 = {"rcx": "ecx", "rdx": "edx", "rax": "eax", "rsi": "esi", "r8": "r8d"}.get(s, s)
        cm = has(between, rf"^cmov\w*\s+{s},")
        val = has(after, rf"^or\s+eax,{s32}$")  # loaded value poisoned before any use
        addr = has(between, rf"^or\s+\w+,{s}$")  # or address hardened before the load
        merged = has(ins, rf"^or\s+rsp,{s}$")
        ok = cm and (val or addr) and merged
        return ok, f"cmov-on-edge={cm} value-hardened={val} address-hardened={addr} state-merged-into-rsp={merged}"
    else:
        return False, f"unknown kind {kind}"
    return ok, "pass" if ok else "rule not satisfied"


def main():
    out = {}
    for arg in sys.argv[1:]:
        path, kind = arg.rsplit(":", 1)
        asm = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "-M", "intel", path], capture_output=True, text=True).stdout
        sites = {}
        for s in range(4):
            ok, why = site_check(body(asm, f"protected_site{s}") or [], kind)
            sites[s] = {"ok": ok, "detail": why}
        rw = body(asm, "run_workload") or []
        caller = {"lfence": sum(x.startswith("lfence") for x in rw), "cmov": sum(x.startswith("cmov") for x in rw),
                  "or_rsp": sum(bool(re.match(r"or\s+rsp,", x)) for x in rw), "instructions": len(rw)}
        out[path.rsplit("/", 1)[-1]] = {"kind": kind, "all_sites_ok": all(v["ok"] for v in sites.values()),
                                       "sites": sites, "run_workload": caller}
    json.dump(out, sys.stdout, indent=1)
    print()
    sys.exit(0 if all(v["all_sites_ok"] for v in out.values()) else 1)


if __name__ == "__main__":
    main()
