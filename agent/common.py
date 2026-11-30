"""Shared helpers: machine inventory, knob definitions, SSH (shared connection), measurement, grid loading."""
import json, os, pathlib, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
KEYS = ["A", "B", "C", "D", "aes", "sched"]
LAYERS = {"spectre": ["A", "B", "C", "D"], "aes": ["aes"], "sched": ["sched"]}
ALLVALS = {"A": [0, 1, 2], "B": [0, 1, 2], "C": [0, 1, 2], "D": [0, 1, 2], "aes": [0, 1, 2, 3, 4], "sched": [0, 1, 2, 3]}
SECURE = {"A": [1, 2], "B": [1, 2], "C": [1, 2], "D": [0, 1, 2], "aes": [1, 2, 3, 4], "sched": [0, 1, 2]}
SSH_DIR = pathlib.Path.home() / ".ssh" / "cm"
ALLOW_MISMATCH = bool(os.environ.get("ALLOW_PLACEMENT_MISMATCH"))      # dry-runs only


def machines():
    out = {}
    for line in (ROOT / "machines.txt").read_text().splitlines():
        p = line.split("#")[0].split()
        if len(p) < 4: continue
        out[p[0]] = {"target": p[1], "runs": [tuple(r.split(":")) for r in p[2].split(",")], "sgx": p[3]}
    return out


def cfg_str(cfg): return ",".join(f"{k}={cfg[k]}" for k in KEYS)
def cfg_parse(s): return {k: int(v) for k, v in (kv.split("=") for kv in s.split(","))}
def parse_kv(s): return dict(kv.split("=", 1) for kv in s.split() if "=" in kv)


def load_space(mid, label):
    d = {"aesni": "1", "sched0": "1", "sched1": "1", "sched2": "1", "sched3": "1"}
    f = ROOT / "data" / mid / "baseline" / f"space_{label}.txt"
    if f.exists(): d.update(parse_kv(f.read_text()))
    return d


def space(mid, label):
    """Secure values that exist on this machine/core (AES-NI present? which scheduling placements exist?)."""
    d = load_space(mid, label); sp = {k: list(v) for k, v in SECURE.items()}
    if d["aesni"] != "1": sp["aes"] = [1, 2]
    sp["sched"] = [s for s in sp["sched"] if d.get(f"sched{s}", "1") == "1"]
    return sp


def baseline(mid, label):
    """Conservative baseline: every attacker-reachable site fenced (LFENCE), hardware AES-NI one block at a time
    (portable software AES if there is no AES-NI), one worker on a core isolated from the co-tenant."""
    return {"A": 1, "B": 1, "C": 1, "D": 1, "aes": 3 if load_space(mid, label)["aesni"] == "1" else 1, "sched": 0}


def baseline_sw(mid, label): return dict(baseline(mid, label), aes=1)     # portable constant-time software AES


# ---------------- SSH: reuse the shared master connection opened by scripts/01_ssh_open.sh ----------------
def ssh_argv(target, cmd):
    return ["ssh", "-n", "-o", f"ControlPath={SSH_DIR}/%C", "-o", "ControlMaster=no", "-o", "BatchMode=yes",
            "-o", "ConnectTimeout=20", "-o", "ServerAliveInterval=30", "-o", "ServerAliveCountMax=6", target, cmd]


def rexec(target, cmd, timeout=900):
    argv = ["bash", "-c", cmd] if target == "local" else ssh_argv(target, cmd)
    p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if p.returncode == 255 and target != "local":
        raise ConnectionError(f"SSH to {target} failed. Re-open the shared connection with scripts/01_ssh_open.sh. {p.stderr.strip()[-200:]}")
    return p


def measure(target, label, core, cfg, perf=False):
    """One real measurement on the target machine. Returns a dict; {'unavailable': reason} if the config cannot run there."""
    p = rexec(target, f"bash ~/spectre_work/measure.sh {label} {core} {cfg_str(cfg)} {int(perf)}")
    res, counters, unav = None, "", None
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "): res = parse_kv(line[7:])
        elif line.startswith("UNAVAILABLE"): unav = parse_kv(line)
        elif line.startswith("COUNTERS"): counters = line
    if res is None:
        if unav: return {"unavailable": unav.get("reason", "?"), "security": "UNAVAILABLE", "config": cfg_str(cfg)}
        raise RuntimeError(f"measure failed on {target}: {(p.stdout + p.stderr)[-400:]}")
    if res.get("placement") != "OK" and not ALLOW_MISMATCH:
        raise RuntimeError(f"placement mismatch on {target} ({res.get('workers')} vs {res.get('ran_on')}); is another cpuset/cgroup restricting you?")
    for k in ("median_ns", "min_ns", "mad_ns"): res[k] = float(res[k])
    res["counters"] = counters
    return res


# ---------------- grid data (exhaustive baseline measurements) ----------------
def load_grid(mid, label):
    f = ROOT / "data" / mid / "baseline" / f"grid_{label}.txt"; g = {}
    if not f.exists(): return g
    for line in f.read_text().splitlines():
        if not line.startswith("RESULT "): continue
        r = parse_kv(line[7:])
        if r.get("placement") != "OK" and not ALLOW_MISMATCH: continue
        e = g.setdefault(r["config"], {"t": [], "security": r["security"], "layers": (r["sec_spectre"], r["sec_aes"], r["sec_sched"])})
        e["t"].append(float(r["median_ns"]))
    return g
