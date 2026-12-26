#!/usr/bin/env python3
"""Regenerate the objective -> exercises table in README.md (between the markers)."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from chlings.exercises import ROOT, load_all  # noqa: E402
from chlings.objectives import GROUPS, OBJECTIVES  # noqa: E402

exs = load_all()
lines = ["| Objective | Exercises |", "|---|---|"]
for g, gname in GROUPS.items():
    lines.append(f"| **{g}. {gname}** | |")
    for oid, text in OBJECTIVES.items():
        if oid.split(".")[0] != g:
            continue
        ids = [f"{e.id} {e.title} ({'★' * e.difficulty})" for e in exs if e.objective == oid]
        lines.append(f"| {oid} {text} | " + ("<br>".join(ids) if ids else "**none**") + " |")
lines.append("")
lines.append(f"Total: {len(exs)} exercises.")
table = "\n".join(lines)
readme = ROOT / "README.md"
s = readme.read_text(encoding="utf-8")
# Works whether the markers are empty or already hold a table.
s = re.sub(r"<!-- OBJECTIVES:BEGIN -->.*?<!-- OBJECTIVES:END -->",
           lambda m: "<!-- OBJECTIVES:BEGIN -->\n" + table + "\n<!-- OBJECTIVES:END -->", s, flags=re.S)
with open(readme, "w", encoding="utf-8", newline="\n") as f:   # keep LF on Windows too
    f.write(s)
print(f"README.md objective table updated ({len(exs)} exercises).")
