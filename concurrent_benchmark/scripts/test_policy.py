"""Self-check for worker.check_policy (run: python3 scripts/test_policy.py)."""
import sys; sys.path.insert(0, __import__("os").path.dirname(__file__))
from worker import check_policy
# 2 L3 domains x 2 cores x 2 SMT threads (non-adjacent sibling ids, like ookay)
topo = {"allowed": list(range(8)), "domains": [[[0, 4], [1, 5]], [[2, 6], [3, 7]]]}
T = lambda n, d, c: {"name": n, "domain": d, "cpu": c}
assert check_policy([T("a", "A", 0), T("b", "A", 4)], topo, "smt") == []            # same-domain SMT ok
assert check_policy([T("a", "A", 0), T("b", "B", 4)], topo, "smt")                  # cross-domain SMT bad
assert check_policy([T("a", "A", 0), T("b", "B", 1)], topo, "smt") == []            # diff cores, same LLC ok under smt
assert check_policy([T("a", "A", 0), T("b", "B", 1)], topo, "llc")                  # same LLC bad under llc
assert check_policy([T("a", "A", 0), T("b", "B", 2)], topo, "llc") == []
assert check_policy([T("a", "A", 0), T("b", "A", 0)], topo, "llc")                  # same logical cpu
assert check_policy([T("a", "A", 9)], topo, "llc")                                  # outside allocation
print("policy checks pass")
