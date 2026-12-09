#!/usr/bin/env python3
"""docs/REPORT_template.md + results/tables.md (+ results/confirm_section.md) -> REPORT.md"""
import camp
C = camp.CAMP
blocks, cur = {}, None
for l in open(C / "results/tables.md").read().splitlines():
    if l.startswith("#### Table "):
        cur = l.split()[2].rstrip(":"); blocks[cur] = []
    elif cur and l.startswith("|"):
        blocks[cur].append(l)
    else:
        cur = None
PH = {"ATABLE_ROWS": "A1", "ANOVA_ROWS": "A2", "A3_ROWS": "A3", "BTABLE_ROWS": "B1", "CTABLE_ROWS": "C1",
      "DTABLE": "D1", "D2TABLE": "D2", "HW1TABLE": "HW1", "HW2TABLE": "HW2", "CONFIRM_TABLE": "CF1"}
out = []
for l in open(C / "docs/REPORT_template.md").read().splitlines():
    k = l.strip()
    if k in PH:
        while out and out[-1].startswith("|"):  # template header -> replaced by the generated one
            out.pop()
        out += blocks[PH[k]]
    else:
        out.append(l)
open(C / "REPORT.md", "w").write("\n".join(out) + "\n")
left = [p for p in list(PH) + ["CONFIRM_SECTION"] if p in "\n".join(out)]
print("unfilled:", left)
