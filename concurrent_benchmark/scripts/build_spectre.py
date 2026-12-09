#!/usr/bin/env python3
"""Build + structurally validate Spectre V1 benchmark variants (login node: compile only).

Reuses the structural checks of ../SpectrePoC/scripts/experiment.py (mitigation
marker before the protected load; no foreign marker) and adds a caller check:
run_workload's normalized instruction stream must be identical across configs of
a variant, so timing differences come from the protected sites only.
Functional checks (--check) are executed later on compute nodes by worker.py.
"""
import hashlib, json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "spectre_v1_bench.c"
OUT = ROOT / "build" / "spectre"
CFLAGS = ["-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-fno-lto", "-fno-pie", "-no-pie"]
# variant -> extra defines. L1: original sizes (15 KB tables). LLC: x4096 tables
# (1+2+4+8 MB = 15 MB) and 2^18-row index stream (8 MB): fits one 32 MB CCX L3.
VARIANTS = {"L1": [], "LLC": ["-DTABLE_SCALE=4096U", "-DWORKLOAD_SIZE=262144U"]}
# S3_k: only the cold site-3 table scaled (Phase C flip test, docs/PREDICTIONS.md P1)
VARIANTS.update({f"S3_{k}": [f"-DSITE3_SCALE={k}U", "-DWORKLOAD_SIZE=262144U"] for k in (64, 512, 4096)})
CONFIGS = [-1] + list(range(16))


def choices(cfg):
    return ["unprotected"] * 4 if cfg == -1 else ["mask" if cfg >> s & 1 else "lfence" for s in range(4)]


def body(asm, fn):
    m = re.search(rf"^[0-9a-f]+ <{fn}>:\n(.*?)(?=^[0-9a-f]+ <|\Z)", asm, re.M | re.S)
    if not m:
        raise ValueError(f"missing {fn}")
    return m.group(1)


def structural(asm, cfg):
    """Same rule as SpectrePoC validate(): marker strictly between bounds branch and load."""
    out = []
    for site, mit in enumerate(choices(cfg)):
        b = body(asm, f"protected_site{site}")
        load = re.search(r"\bmov\s+eax,DWORD PTR \[[^\n]+\]", b)
        branch = re.search(r"\bj(?:a|ae|b|be)\s", b)
        bounds = b.find("cmp")
        if not load or not branch or bounds < 0 or branch.start() < bounds or branch.start() > load.start():
            raise ValueError(f"cfg {cfg} site {site}: protected load not found")
        has_l, has_s = "lfence" in b, bool(re.search(r"\bsbb\b", b))
        if mit == "unprotected":
            ok = not has_l and not has_s
        elif mit == "lfence":
            ok = has_l and b.find("lfence") < load.start() and not has_s
        else:
            sbb = re.search(r"\bsbb\b", b)
            ok = has_s and sbb.start() < load.start() and not has_l
        if not ok:
            raise ValueError(f"cfg {cfg} site {site}: {mit} structural check failed")
        out.append({"site": site, "mitigation": mit, "status": "pass"})
    return out


def normalized_caller(asm):
    lines = []
    for ln in body(asm, "run_workload").splitlines():
        parts = ln.split("\t")
        if len(parts) >= 3:
            lines.append(re.sub(r"[0-9a-f]+ <", "<", re.sub(r"0x[0-9a-f]+", "X", parts[2].strip())))
    return lines


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {"source": str(SRC), "source_sha256": hashlib.sha256(SRC.read_bytes()).hexdigest(),
                "cflags": CFLAGS, "gcc": subprocess.run(["gcc", "--version"], capture_output=True, text=True).stdout.splitlines()[0],
                "binaries": {}}
    for var, defs in VARIANTS.items():
        ref_caller = None
        for cfg in CONFIGS:
            name = f"{var}_{'unprot' if cfg == -1 else f'cfg{cfg:02d}'}"
            exe = OUT / name
            cmd = ["gcc", *CFLAGS, f"-DCONFIG_ID={cfg}", *defs, str(SRC), "-o", str(exe)]
            subprocess.run(cmd, check=True)
            asm = subprocess.run(["objdump", "-d", "-M", "intel", str(exe)], capture_output=True, text=True, check=True).stdout
            (OUT / f"{name}.asm").write_text(asm)
            checks = structural(asm, cfg)
            caller = normalized_caller(asm)
            ref_caller = ref_caller or caller
            if caller != ref_caller:
                raise SystemExit(f"{name}: run_workload differs from reference build; timing would not isolate the sites")
            manifest["binaries"][name] = {
                "variant": var, "config_id": cfg, "choices": choices(cfg), "command": cmd,
                "sha256": hashlib.sha256(exe.read_bytes()).hexdigest(), "structural_checks": checks,
                "caller_identical_to_reference": True,
                "security_evidence": "unprotected_reference" if cfg == -1 else
                    "structural_pattern_check_only (no empirical leakage test, no formal proof)"}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(f"built {len(manifest['binaries'])} binaries -> {OUT}")


if __name__ == "__main__":
    sys.exit(main())
