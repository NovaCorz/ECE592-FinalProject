#!/usr/bin/env python3
"""Intersect co-execution probe intervals: simultaneous execution on SMT siblings, per domain pair.
usage: coexec_analyze.py RAWDIR PREFIX [SIBLINGS]   (SIBLINGS default Ookay: 0-4,1-5,2-6,3-7)
Prints total sibling co-execution seconds for same-domain pairs (positive control) and cross-domain pairs."""
import glob, os, sys


def load(path):
    out = {}
    for line in open(path):
        c, a, b = map(int, line.split())
        out.setdefault(c, []).append((a, b))
    return out


def overlap(x, y):
    """total overlap of two sorted interval lists"""
    i = j = tot = 0
    while i < len(x) and j < len(y):
        lo, hi = max(x[i][0], y[j][0]), min(x[i][1], y[j][1])
        if hi > lo:
            tot += hi - lo
        if x[i][1] < y[j][1]:
            i += 1
        else:
            j += 1
    return tot


def analyze(rawdir, prefix, sib, hz=3.6e9):
    probes = {os.path.basename(p)[len(prefix) + 1:]: load(p) for p in glob.glob(os.path.join(rawdir, prefix + "_*"))}
    res = {"same_domain_s": 0.0, "cross_domain_s": 0.0, "cross_pairs_with_overlap": 0, "probes": len(probes)}
    names = sorted(probes)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ov = 0
            for ca, ia in probes[a].items():
                cb = sib.get(ca)
                if cb is not None and cb in probes[b]:
                    ov += overlap(sorted(ia), sorted(probes[b][cb]))
            key = "same_domain_s" if a[0] == b[0] else "cross_domain_s"
            res[key] += ov / hz
            if a[0] != b[0] and ov:
                res["cross_pairs_with_overlap"] += 1
    return res


if __name__ == "__main__":
    sib = {}
    for p in (sys.argv[3] if len(sys.argv) > 3 else "0-4,1-5,2-6,3-7").split(","):
        a, b = map(int, p.split("-"))
        sib[a], sib[b] = b, a
    print(sys.argv[2], analyze(sys.argv[1], sys.argv[2], sib))
