#!/usr/bin/env python3
"""Expansion-campaign worker (runs on the lab host as ~/xl/camp/scripts/cworker.py).

Uses extended_experiment/scripts/xworker.py UNCHANGED for everything that matters for security and measurement:
pre-launch S3 policy check + independent checker, affinity sets, core-scheduling cookies, runtime monitor,
affinity/cookie read-back, per-job verification. It only adds two workload kinds:
  spec2:NAME:ITERS            campaign Spectre-V1 builds (camp/build/spectre/NAME, e.g. icx SLH variants)
  aead:IMPL:MiB:REQ:THREADS   camp/build/aead_bench (AES-128-GCM via OpenSSL / IPP-Crypto / BearSSL)
usage: cworker.py eval < request.json   (same protocol as xworker.py eval)
"""
import json, os, pathlib, sys

CAMP = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CAMP.parent / "ext/scripts"))
import xworker as X  # noqa: E402

_orig = X.command
AEAD_CAP = {"ossl_noavx": "~0x1000000000000000"}  # clears the AVX bit only (same mask as xworker gcm_noavx)


def command(w):
    kind, _, arg = w.partition(":")
    if kind == "spec2":
        name, iters = arg.split(":")
        argv = [str(CAMP / "build/spectre" / name), "--iterations", iters, "--warmup", str(int(iters) // 10), "--seed", "1"]
        return argv, dict(os.environ, OMP_NUM_THREADS="1"), lambda out: '"checksum"' in out
    if kind == "aead":
        impl, mib, req, thr = arg.split(":")
        env = dict(os.environ)
        env.pop("OPENSSL_ia32cap", None)  # never empty (an empty value disables AES-NI)
        if impl in AEAD_CAP:
            env["OPENSSL_ia32cap"] = AEAD_CAP[impl]
        return [str(CAMP / "build/aead_bench"), impl, mib, req, thr], env, lambda out: "kat=pass" in out
    return _orig(w)


X.command = command


def main():
    if sys.argv[1] != "eval":
        sys.exit("usage: cworker.py eval < request.json")
    X.W.guard()
    topo = X.W.topology()
    req = json.load(sys.stdin)
    out = []
    for trial in req["trials"]:
        rec = X.run_trial(trial, topo, [], CAMP / "work" / trial["id"])
        rec["trial"] = trial
        out.append(rec)
    json.dump({"topology": topo, "results": out}, sys.stdout)


if __name__ == "__main__":
    main()
