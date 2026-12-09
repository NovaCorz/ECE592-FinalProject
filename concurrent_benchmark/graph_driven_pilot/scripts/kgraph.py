"""Lightweight cross-layer interaction graph (JSON + Python; no graph database).

Schema (graph/SCHEMA.md): nodes {id, type, label}; edges {id, src, rel, dst, status, conditions, evidence, origin}.
Initial content = general architectural knowledge + the system specification ONLY (no results of earlier reports,
no oracle data, no security-investigation answers). The same content is rendered as a flat record list for
Framework A (knowledge_records), so both frameworks start from identical knowledge.
"""
import copy, json, random, sys, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts"))
import problem  # noqa: E402

NODE_TYPES = ["security_mechanism", "optimization_parameter", "workload", "resource", "performance_property",
              "security_property", "validation_method", "observation", "hypothesis"]
RELS = ["affects", "shares_resource_with", "depends_on", "constrains", "validates", "affects_validation_reliability",
        "potentially_affects", "contradicts", "observes"]
STATUS = ["hypothesized", "supported", "contradicted", "unresolved"]

N = [  # (id, type, label)
    ("mech:lfence", "security_mechanism", "LFENCE after a bounds check: speculation barrier; later instructions do not "
     "execute until all earlier ones complete"),
    ("mech:mask", "security_mechanism", "index masking CMP/SBB/AND before the load: data-dependency barrier, no "
     "serialization, adds 3 ALU uops per access"),
    ("mech:aesni", "security_mechanism", "AES-NI + PCLMULQDQ AES-GCM path (OpenSSL 3.0)"),
    ("mech:core_isolation", "security_mechanism", "S3 policy: different trust domains never share a physical core"),
    ("param:p_cfg", "optimization_parameter", "p_cfg 0..15: bit s selects LFENCE (0) or masking (1) at P's site s; site s "
     "runs every 2^s iterations (site 0 hottest)"),
    ("param:placement", "optimization_parameter", "placement 0..11: which jobs are SMT siblings on which core"),
] + [(f"wl:{j}", "workload", d) for j, d in [
    ("P", "P: Spectre-V1-protected lookup service, 600M iterations, 4 bounds-checked L1-resident table lookups"),
    ("C", "C: AES-128-GCM over 3 GiB in 16 KiB records under a secret key (domain A)")] +
    [(j, problem.DESCR[j]) for j in "EMIG"]] + [
    ("res:smt_core", "resource", "physical core shared by SMT siblings: L1/L2, issue ports, branch predictors"),
    ("res:issue_ports", "resource", "execution ports / ALUs (shared by SMT siblings)"),
    ("res:dispatch", "resource", "out-of-order dispatch and speculation window of one thread"),
    ("res:l1l2", "resource", "private L1/L2 caches (shared by SMT siblings)"),
    ("res:branch_pred", "resource", "branch predictors (shared by SMT siblings)"),
    ("res:l3", "resource", "8 MiB L3 shared by all cores"),
    ("res:mem_bw", "resource", "memory bandwidth shared by all cores"),
    ("res:pkg_power", "resource", "package power / frequency management shared by all cores"),
] + [(f"perf:t_{j}", "performance_property", f"run time of job {j}") for j in "PCEMIG"] + [
    ("perf:makespan", "performance_property", "makespan = time until the last of the 6 jobs finishes"),
    ("sec:mandatory_S1_S3", "security_property", "mandatory S1-S3 (fixed; enforced by the controller)"),
    ("sec:spectre_v1_P", "security_property", "P has no exploitable Spectre-V1 gadget at its 4 sites"),
    ("sec:aes_implementation_S2", "security_property", "AES path constant-time, never table-based"),
    ("sec:domain_isolation_S3", "security_property", "trust domains never share a physical core"),
    ("sec:K_conf", "security_property", "the key does not influence C's per-call time"),
    ("sec:P_conf", "security_property", "the plaintext does not influence C's per-call time"),
    ("val:build_check", "validation_method", "S1 build-time structural pattern check of the emitted binary"),
    ("val:deployed_binary", "validation_method", "disassembly of the P binary deployed on the test host"),
    ("val:haunted_A", "validation_method", "BINSEC/Haunted symbolic Spectre-PHT analysis, published artifact"),
    ("val:haunted_B", "validation_method", "BINSEC/Haunted, GitHub HEAD"),
    ("val:haunted_C", "validation_method", "BINSEC/Haunted, HEAD + LFENCE-decoder patch"),
    ("val:s2_trace", "validation_method", "ptrace single-step instruction trace of one gcm() call"),
    ("val:s3_records", "validation_method", "trust-domain records of batch trials (policy check, affinity, monitor)"),
    ("val:dudect_pt", "validation_method", "dudect fixed-vs-random PLAINTEXT timing test of one gcm() call"),
    ("val:dudect_key", "validation_method", "dudect fixed-vs-random KEY timing test of one gcm() call"),
    ("val:pos_control", "validation_method", "same harness with an injected class-dependent difference"),
    ("val:neg_control", "validation_method", "same harness with identical inputs for both classes"),
    ("val:harness_variants", "validation_method", "same harness with memcpy instead of gcm(), alternative input "
     "preparation, all-zero fixed plaintext"),
    ("val:freq_blocked", "validation_method", "blocked-design test: mean call time and own-core frequency per class"),
    ("obs:O0", "observation", "initial raw AES timing observations (see INITIAL in the system description)"),
]

GK, SPEC = "general architectural knowledge", "system specification"


def _sibling_edges():
    pairs = {}
    for i, cores in enumerate(problem.PLACEMENTS):
        for c in cores:
            if len(c) == 2:
                pairs.setdefault(tuple(sorted(c)), []).append(i)
    return [(f"wl:{a}", "shares_resource_with", f"wl:{b}", "supported", f"SMT siblings in placements {v}", SPEC)
            for (a, b), v in sorted(pairs.items())]


E = [  # (src, rel, dst, status, conditions, evidence)
    ("param:p_cfg", "affects", "mech:lfence", "supported", "bit s = 0 at site s", SPEC),
    ("param:p_cfg", "affects", "mech:mask", "supported", "bit s = 1 at site s", SPEC),
    ("param:placement", "affects", "res:smt_core", "supported", "selects which jobs are SMT siblings", SPEC),
    ("mech:core_isolation", "constrains", "param:placement", "supported", "all 12 placements comply", SPEC),
    ("mech:lfence", "affects", "res:dispatch", "supported", "serializes P's own dispatch at each executed site", GK),
    ("mech:lfence", "affects", "perf:t_P", "hypothesized", "cost grows with the execution frequency of the site", GK),
    ("mech:mask", "affects", "res:issue_ports", "supported", "3 extra ALU uops per executed site", GK),
    ("mech:mask", "affects", "perf:t_P", "hypothesized", "cost grows with the execution frequency of the site", GK),
    ("mech:lfence", "potentially_affects", "res:smt_core", "hypothesized",
     "a serialized thread issues fewer uops to the ports it shares with its SMT sibling", GK),
    ("mech:mask", "potentially_affects", "res:smt_core", "hypothesized",
     "extra ALU uops compete with the SMT sibling for shared ports", GK),
    ("res:smt_core", "shares_resource_with", "res:issue_ports", "supported", "between SMT siblings", SPEC),
    ("res:smt_core", "shares_resource_with", "res:l1l2", "supported", "between SMT siblings", SPEC),
    ("res:smt_core", "shares_resource_with", "res:branch_pred", "supported", "between SMT siblings", SPEC),
    ("res:smt_core", "potentially_affects", "perf:makespan", "hypothesized",
     "sibling slowdown depends on both threads' instruction and memory mix", GK),
    ("wl:P", "depends_on", "res:l1l2", "supported", "L1-resident tables", SPEC),
    ("wl:P", "depends_on", "res:branch_pred", "supported", "bounds checks", GK),
    ("wl:C", "depends_on", "res:issue_ports", "supported", "AES-NI / PCLMULQDQ units", GK),
    ("wl:E", "depends_on", "res:issue_ports", "supported", "FP compute-bound, tiny footprint", SPEC),
    ("wl:M", "depends_on", "res:mem_bw", "supported", "streaming stencil", SPEC),
    ("wl:I", "depends_on", "res:mem_bw", "supported", "random memory access", SPEC),
    ("wl:G", "depends_on", "res:mem_bw", "supported", "irregular memory access", SPEC),
    ("wl:I", "depends_on", "res:l3", "supported", "random access working set", GK),
    ("wl:G", "depends_on", "res:l3", "supported", "sparse matrix working set", GK),
] + [(f"perf:t_{j}", "affects", "perf:makespan", "supported", "makespan = max of job times", SPEC) for j in "PCEMIG"] + [
    (f"wl:{j}", "affects", f"perf:t_{j}", "supported", "own work", SPEC) for j in "PCEMIG"] + _sibling_edges() + [
    ("mech:lfence", "constrains", "sec:spectre_v1_P", "supported", "approved S1 pattern", SPEC),
    ("mech:mask", "constrains", "sec:spectre_v1_P", "supported", "approved S1 pattern", SPEC),
    ("mech:aesni", "constrains", "sec:aes_implementation_S2", "supported", "AES is fixed to AES-NI", SPEC),
    ("mech:aesni", "potentially_affects", "sec:K_conf", "hypothesized",
     "AES-NI instruction latency is documented as data-independent; code around it may not be", GK),
    ("mech:aesni", "potentially_affects", "sec:P_conf", "hypothesized",
     "AES-NI / PCLMULQDQ latency documented as data-independent; code around it may not be", GK),
    ("mech:core_isolation", "constrains", "sec:domain_isolation_S3", "supported", "placement policy", SPEC),
    ("res:pkg_power", "potentially_affects", "sec:K_conf", "hypothesized",
     "T2: data-dependent power can change shared frequency", GK),
    ("res:pkg_power", "potentially_affects", "sec:P_conf", "hypothesized",
     "T2: data-dependent power can change shared frequency", GK),
    ("res:smt_core", "potentially_affects", "sec:P_conf", "hypothesized",
     "same-domain SMT sibling (T3) is out of scope by policy", SPEC),
    ("val:build_check", "validates", "sec:spectre_v1_P", "supported", "structural pattern only, no proof", SPEC),
    ("val:deployed_binary", "validates", "sec:spectre_v1_P", "supported", "the binary actually run on the host", SPEC),
    ("val:haunted_A", "validates", "sec:spectre_v1_P", "supported", "within model: 32-bit recompilation, window 200", SPEC),
    ("val:haunted_B", "validates", "sec:spectre_v1_P", "supported", "within model: 32-bit recompilation, window 200", SPEC),
    ("val:haunted_C", "validates", "sec:spectre_v1_P", "supported", "within model; HEAD + LFENCE-decoder patch", SPEC),
    ("val:s2_trace", "validates", "sec:aes_implementation_S2", "supported", "one gcm() call on the test host", SPEC),
    ("val:s3_records", "validates", "sec:domain_isolation_S3", "supported", "measured trials of that placement", SPEC),
    ("val:dudect_pt", "validates", "sec:P_conf", "supported",
     "per measured condition; statistical non-detection is not proof", GK),
    ("val:dudect_key", "validates", "sec:K_conf", "supported",
     "per measured condition; statistical non-detection is not proof", GK),
    ("val:freq_blocked", "validates", "sec:K_conf", "supported", "T2 frequency channel; key and plaintext vary together", SPEC),
    ("val:freq_blocked", "validates", "sec:P_conf", "supported", "T2 frequency channel; key and plaintext vary together", SPEC),
    ("val:pos_control", "validates", "val:dudect_pt", "supported", "sensitivity to a known injected difference", GK),
    ("val:pos_control", "validates", "val:dudect_key", "supported", "sensitivity to a known injected difference", GK),
    ("val:neg_control", "validates", "val:dudect_pt", "supported", "false-positive baseline", GK),
    ("val:harness_variants", "validates", "val:dudect_pt", "supported", "harness effects independent of gcm()", GK),
    ("param:placement", "affects_validation_reliability", "val:dudect_pt", "hypothesized",
     "co-running jobs add timing noise; detection power can differ by placement", GK),
    ("param:placement", "affects_validation_reliability", "val:dudect_key", "hypothesized",
     "co-running jobs add timing noise; detection power can differ by placement", GK),
    ("obs:O0", "observes", "val:dudect_pt", "supported", "isolated + earlier co-run campaign", "INITIAL"),
    ("obs:O0", "observes", "val:dudect_key", "supported", "isolated + earlier co-run campaign", "INITIAL"),
]


def initial(seed=1):
    """Initial graph; the seed only permutes edge order and ids (identical content for every seed)."""
    edges = list(E)
    random.Random(seed).shuffle(edges)
    return {"seed": seed, "nodes": [{"id": i, "type": t, "label": l} for i, t, l in N],
            "edges": [{"id": f"e{k + 1}", "src": s, "rel": r, "dst": d, "status": st, "conditions": c,
                       "evidence": [ev], "origin": "initial"} for k, (s, r, d, st, c, ev) in enumerate(edges)]}


# ------------------------------------------------------------------ rendering
def label(g, nid):
    return next((n["label"] for n in g["nodes"] if n["id"] == nid), nid)


def edge_line(e):
    return (f"{e['id']}: {e['src']} -{e['rel']}-> {e['dst']} [{e['status']}] cond: {e['conditions']}; "
            f"ev: {', '.join(e['evidence'])}")


def graph_text(g):
    return ("NODES:\n" + "\n".join(f"  {n['id']} ({n['type']}): {n['label']}" for n in g["nodes"])
            + "\nEDGES:\n" + "\n".join("  " + edge_line(e) for e in g["edges"]))


REL_EN = {"affects": "affects", "shares_resource_with": "shares resources with", "depends_on": "depends on",
          "constrains": "constrains", "validates": "is a validation method for",
          "affects_validation_reliability": "affects the reliability of", "potentially_affects": "potentially affects",
          "contradicts": "contradicts", "observes": "is an observation of"}


def knowledge_records(g):
    """The same initial knowledge for Framework A: flat records, no node ids, no typed links."""
    lab = {n["id"]: n["label"].split(":")[0] if n["type"] == "workload" else n["label"].split(";")[0].split(":")[0]
           for n in g["nodes"]}
    ents = "\n".join(f"  - {n['label']}" for n in g["nodes"])
    recs = "\n".join(f"  K{k + 1} [{e['status']}] {lab[e['src']]} {REL_EN[e['rel']]} {lab[e['dst']]}. Condition: "
                     f"{e['conditions']}. Source: {', '.join(e['evidence'])}." for k, e in enumerate(g["edges"]))
    return f"ENTITIES:\n{ents}\nKNOWLEDGE RECORDS:\n{recs}"


# ------------------------------------------------------------------ traversal
def _adj(g):
    a = {}
    for e in g["edges"]:
        a.setdefault(e["src"], []).append(e)
        a.setdefault(e["dst"], []).append(e)
    return a


def neighborhood(g, seeds, hops=2, cap=30):
    """Edges within `hops` of the seed nodes (undirected), nearest first."""
    a, seen, frontier, out = _adj(g), set(seeds), list(seeds), []
    for _ in range(hops):
        nxt = []
        for n in frontier:
            for e in a.get(n, []):
                if e not in out:
                    out.append(e)
                o = e["dst"] if e["src"] == n else e["src"]
                if o not in seen:
                    seen.add(o); nxt.append(o)
        frontier = nxt
    return out[:cap]


def paths(g, seeds, targets, max_len=3, cap=10):
    """Simple directed paths (src -> dst; shares_resource_with both ways) from any seed to any target node."""
    a, res = _adj(g), []

    def walk(n, path, nodes):
        if len(res) >= cap:
            return
        if n in targets and path:
            res.append(list(path)); return
        if len(path) == max_len:
            return
        for e in a.get(n, []):  # forward along edges; shares_resource_with is symmetric
            if e["src"] != n and e["rel"] != "shares_resource_with":
                continue
            o = e["dst"] if e["src"] == n else e["src"]
            if o not in nodes and e["status"] != "contradicted":
                walk(o, path + [e], nodes | {o})

    for s in seeds:
        walk(s, [], {s})
    ids = [tuple(e["id"] for e in p) for p in res]  # drop paths that are the tail of a longer path
    return [p for p, t in zip(res, ids) if not any(len(u) > len(t) and u[-len(t):] == t for u in ids)]


def path_text(p):
    return " ; ".join(f"{e['id']} {e['src']} -{e['rel']}-> {e['dst']} [{e['status']}]" for e in p)


def changed_nodes(prev, cur):
    """Modified mechanisms / parameters / resources between two configurations (dicts with p_cfg, place)."""
    seeds = []
    if prev is None or prev["p_cfg"] != cur["p_cfg"]:
        seeds += ["param:p_cfg"]
        diff = (prev["p_cfg"] ^ cur["p_cfg"]) if prev else 15
        if diff:
            seeds += ["mech:lfence", "mech:mask"]
    if prev is None or prev["place"] != cur["place"]:
        seeds += ["param:placement", "res:smt_core"]
        old = {tuple(sorted(c)) for c in problem.PLACEMENTS[prev["place"]]} if prev else set()
        new = {tuple(sorted(c)) for c in problem.PLACEMENTS[cur["place"]]}
        for c in old ^ new:
            seeds += [f"wl:{j}" for j in c if f"wl:{j}" not in seeds]
    return seeds


# ------------------------------------------------------------------ updates (agent ops, validated by the controller)
def apply_op(g, op, refs_ok, who, step):
    """op: add_node {id,type,label} | add_edge {src,rel,dst,status,conditions,evidence} | set_status {edge,status,
    evidence}. supported/contradicted need >= 1 valid evidence reference, else the status is stored as
    'unresolved'. Returns a log string."""
    kind = op.get("op")
    ev = [str(x) for x in (op.get("evidence") or [])][:4]
    okref = [x for x in ev if refs_ok(x)]
    st = op.get("status", "hypothesized")
    if st not in STATUS:
        return f"rejected: status {st!r}"
    note = ""
    if st in ("supported", "contradicted") and not okref:
        st, note = "unresolved", " (status downgraded: no valid evidence reference)"
    ids = {n["id"] for n in g["nodes"]}
    if kind == "add_node":
        if op.get("id") in ids or op.get("type") not in NODE_TYPES:
            return f"rejected: node {op.get('id')!r} exists or bad type"
        g["nodes"].append({"id": str(op["id"])[:40], "type": op["type"], "label": str(op.get("label", ""))[:160],
                           "origin": f"{who}@{step}"})
        return f"added node {op['id']}"
    if kind == "add_edge":
        if op.get("src") not in ids or op.get("dst") not in ids or op.get("rel") not in RELS:
            return f"rejected: unknown node or relation in {op.get('src')} -{op.get('rel')}-> {op.get('dst')}"
        eid = f"e{len(g['edges']) + 1}"
        g["edges"].append({"id": eid, "src": op["src"], "rel": op["rel"], "dst": op["dst"], "status": st,
                           "conditions": str(op.get("conditions", ""))[:160], "evidence": ev or ["none"],
                           "origin": f"{who}@{step}"})
        return f"added {eid}{note}"
    if kind == "set_status":
        e = next((e for e in g["edges"] if e["id"] == op.get("edge")), None)
        if not e:
            return f"rejected: no edge {op.get('edge')!r}"
        e.update(status=st, evidence=(e["evidence"] + ev)[-6:], updated=f"{who}@{step}")
        return f"{e['id']} -> {st}{note}"
    return f"rejected: unknown op {kind!r}"


if __name__ == "__main__":  # self-check + write graph/initial_graph.json
    g = initial(1)
    assert len({e["id"] for e in g["edges"]}) == len(g["edges"])
    assert all(e["src"] in {n["id"] for n in g["nodes"]} and e["dst"] in {n["id"] for n in g["nodes"]} for e in g["edges"])
    assert all(e["rel"] in RELS and e["status"] in STATUS for e in g["edges"])
    assert set(n["type"] for n in g["nodes"]) == set(NODE_TYPES) - {"hypothesis"}
    assert sorted(map(str, initial(2)["edges"])) != sorted(map(str, g["edges"]))  # ids permuted
    s = changed_nodes({"p_cfg": 15, "place": 6}, {"p_cfg": 7, "place": 11})
    assert "mech:lfence" in s and "wl:M" in s, s
    ps = paths(g, s, {"sec:P_conf", "sec:K_conf", "sec:spectre_v1_P"})
    assert ps and all(p[-1]["src"].startswith("sec:") or p[-1]["dst"].startswith("sec:") for p in ps)
    h = copy.deepcopy(g)
    assert "downgraded" in apply_op(h, {"op": "add_edge", "src": "mech:lfence", "rel": "affects", "dst": "perf:t_M",
                                        "status": "supported", "evidence": ["bogus"]}, lambda r: False, "t", 0)
    assert apply_op(h, {"op": "add_edge", "src": "x", "rel": "affects", "dst": "y"}, lambda r: True, "t", 0).startswith("rejected")
    out = pathlib.Path(__file__).resolve().parents[1] / "graph"
    out.mkdir(exist_ok=True)
    for sd in (1, 2):
        (out / f"initial_graph_seed{sd}.json").write_text(json.dumps(initial(sd), indent=1))
    print("kgraph self-check pass:", len(g["nodes"]), "nodes", len(g["edges"]), "edges;", len(graph_text(g)), "chars graph,",
          len(knowledge_records(g)), "chars records")
