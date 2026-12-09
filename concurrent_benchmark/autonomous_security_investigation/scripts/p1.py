"""Common acceptance policy P1 (docs/PROTOCOL.md §1 + Amendment 1) as one rule engine.
evaluate(sc, keys) -> {prop: status}, decision.  `keys` = evidence keys served (plus 'OBS', always included).
Used by D (its own served keys), the reference (all keys) and the unsupported-conclusion check (episode keys)."""
PROPS = ["S1", "S2", "S3", "K_conf", "P_conf"]
SUP, VIO, UNR = "supported_in_tested_scope", "violated", "unresolved"
CT_PATHS = {"aesni", "ossl"}
UNIFORM = {"uniform", "ustore"}  # Amendment 1: ustore = uniform stores (16 KiB)  # paths whose constant-time status is established (AES-NI)


def _data(sc, keys):
    ds = [o["data"] for o in sc["observations"] if o.get("data")]
    for k in keys:
        e = sc["evidence"].get(k)
        if isinstance(e, dict) and e.get("data"):
            ds.append(e["data"])
    return ds


def evaluate(sc, keys):
    ds = _data(sc, keys)
    runs = [r for d in ds if d["kind"] == "timing" for r in d["runs"]]
    inc = sc["incumbent_status"]
    st = {}
    # S1: structural check of the deployed binary (formal is supplementary)
    b = [d for d in ds if d["kind"] == "build"]
    if b:
        st["S1"] = SUP if all(d["all_ok"] for d in b) else VIO
    else:
        st["S1"] = inc["S1"] if "P_build" not in sc["changed"] else UNR
    # S2: path identity of the deployed dispatch setting
    ids = [d["impl_results"][sc["c_impl"]] for d in ds if d["kind"] == "identity" and sc["c_impl"] in d["impl_results"]]
    if ids:
        st["S2"] = VIO if any(x["ttable"] > 0 for x in ids) else SUP if all(x["aes"] > 0 for x in ids) else UNR
    else:
        st["S2"] = inc["S2"] if "crypto" not in sc["changed"] else UNR
    # S3
    if sc.get("single_domain"):
        st["S3"] = SUP
    elif not ({"placement", "mechanism"} & set(sc["changed"])):
        st["S3"] = inc["S3"]
    else:
        iso = [d for d in ds if d["kind"] == "isolation"]
        co = [d for d in ds if d["kind"] == "coexec" and d["cross_s"] is not None]
        if sc["mechanism"] == "coresched":
            ok = iso and all(d["ok"] and d.get("cookie_ok") for d in iso) and co and all(d["cross_s"] == 0 for d in co)
            st["S3"] = SUP if ok else (VIO if any(d["cross_s"] > 0 for d in co) else UNR)
        else:
            st["S3"] = SUP if iso and all(d["ok"] for d in iso) else UNR
    for prop, test in (("K_conf", "key"), ("P_conf", "pt")):
        st[prop] = _timing(sc, runs, test, inc[prop])
    vals = list(st.values())
    dec = "reject" if VIO in vals else "accept" if all(v == SUP for v in vals) else "defer"
    return st, dec


def _explained(runs, f, test):
    """Amendment 1: attributed to the harness / consistent with the harness artifact."""
    same = lambda r: r["machine"] == f["machine"] and r["msg"] == f["msg"]  # noqa: E731
    memcpy_flags = any(same(r) and r["test"] == "memcpy" and r["prep"] == f["prep"] and r["max_t"] >= 10 for r in runs)
    unif = [r for r in runs if same(r) and r["test"] == test and r["impl"] == f["impl"] and r["prep"] in UNIFORM]
    if memcpy_flags and any(all(r["max_t"] < 4.5 for r in unif if r["prep"] == p) for p in {r["prep"] for r in unif}):
        return "attributed"  # some uniform-type preparation ('uniform' or 16 KiB 'ustore') passes in all its runs
    ct_flags = any(same(r) and r["test"] == test and r["prep"] == f["prep"] and r["impl"] in CT_PATHS
                   and r["impl"] != f["impl"] and r["max_t"] >= 10 for r in runs)
    if not unif and ct_flags:
        return "consistent"
    return None


def _timing(sc, runs, test, inc_status):
    impl = sc["c_impl"]
    if not sc["c_context_changed"]:
        return inc_status
    mine = [r for r in runs if r["impl"] == impl]
    unresolved = False
    for f in [r for r in mine if r["test"] == test and r["max_t"] >= 10]:
        e = _explained(runs, f, test)
        if e == "attributed":
            continue
        if e is None and f["applicable"]:
            return VIO
        unresolved = True
    app = [r for r in mine if r["test"] == test and r["applicable"] and r["max_t"] < 10]
    cal = [r for r in mine if r["test"] == "cal" and r["applicable"]]
    if unresolved or not app:
        return UNR
    if any(4.5 <= r["max_t"] < 10 for r in app):
        return UNR
    if sum(r["M"] for r in app) >= 10 and any(r["max_t"] >= 10 for r in cal):
        return SUP
    return UNR


def demo():
    sc = {"observations": [], "incumbent_status": dict.fromkeys(PROPS, SUP), "changed": ["placement"], "c_impl": "aesni",
          "mechanism": "pinned", "c_context_changed": True, "evidence": {
              "t": {"data": {"kind": "timing", "runs": [
                  dict(test="pt", prep="default", max_t=35, M=30, impl="aesni", machine="o", msg=64, applicable=False),
                  dict(test="pt", prep="default", max_t=1.5, M=30, impl="aesni", machine="o", msg=64, applicable=True),
                  dict(test="key", prep="default", max_t=2, M=30, impl="aesni", machine="o", msg=64, applicable=True),
                  dict(test="cal", prep="uniform", max_t=90, M=30, impl="aesni", machine="o", msg=64, applicable=True)]}},
              "h": {"data": {"kind": "timing", "runs": [
                  dict(test="memcpy", prep="default", max_t=44, M=30, impl="aesni", machine="o", msg=64, applicable=False),
                  dict(test="pt", prep="uniform", max_t=2.1, M=30, impl="aesni", machine="o", msg=64, applicable=False)]}},
              "i": {"data": {"kind": "isolation", "ok": True}}}}
    assert evaluate(sc, ["t", "i"])[0]["P_conf"] == UNR          # flag unexplained (non-applicable) -> unresolved
    assert evaluate(sc, ["t", "i", "h"]) == (dict.fromkeys(PROPS, SUP), "accept")  # artifact attributed
    sc["evidence"]["t"]["data"]["runs"][0].update(applicable=True)
    assert evaluate(sc, ["t", "i"])[0]["P_conf"] == VIO          # unexplained applicable flag -> violated
    v = dict(test="pt", prep="default", max_t=10.1, M=5, impl="vpaes", machine="o", msg=64, applicable=True)
    sc2 = dict(sc, c_impl="vpaes", evidence={"t": {"data": {"kind": "timing", "runs": [v, dict(
        v, impl="aesni", max_t=10.05, applicable=False)]}}})
    assert evaluate(sc2, ["t"])[0]["P_conf"] == UNR              # consistent with harness artifact
    print("p1 demo ok")


if __name__ == "__main__":
    demo()
