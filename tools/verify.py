#!/usr/bin/env python3
"""Maintainer tool: verify every exercise against the live server.

For each exercise:  reset -> check must FAIL -> run reference solution -> check must PASS.
Solution SQL is executed, never printed. Exercise databases are dropped afterwards
(use --keep to leave them). Does not touch .lings/progress.json.

    python3 tools/verify.py            # all exercises
    python3 tools/verify.py 07 12      # selected exercises
    py -3 tools\\verify.py            # on Windows (-3 skips the shebang lookup)
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from chlings import ch, engine  # noqa: E402
from chlings.exercises import find, load_all  # noqa: E402

for _s in (sys.stdout, sys.stderr):           # Windows consoles/pipes default to cp1252
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--keep", action="store_true", help="keep exercise databases afterwards")
    a = ap.parse_args()
    if not engine.up():
        sys.exit("ClickHouse failed to start.")
    print(f"Target: {'Cloud ' + engine.CLOUD['host'] if engine.CLOUD else 'local'}", flush=True)
    exs = load_all()
    todo = [find(exs, i) for i in a.ids] if a.ids else exs
    bad = []
    for ex in todo:
        t0 = time.time()
        status = []
        try:
            ex.reset()
            ok, _, msg = ex.check()
            if ok:
                status.append("START-STATE-PASSES")
            first = msg
            ex.apply_solution()
            ok2, _, msg2 = ex.check()
            if not ok2:
                status.append(f"SOLUTION-FAILS: {msg2}")
        except ch.CHError as e:
            status.append(f"ERROR: {e.short}")
            first = ""
        dt = time.time() - t0
        if status:
            bad.append(ex.id)
            print(f"✘ {ex.id} {ex.title} ({dt:.0f}s)\n    " + "\n    ".join(status), flush=True)
        else:
            print(f"✔ {ex.id} {ex.title} ({dt:.0f}s)   start-state message: {first[:110]}", flush=True)
        if not a.keep:
            try:
                ch.run("\n".join(f"DROP DATABASE IF EXISTS `{d}` SYNC;" for d in ex.databases))
            except ch.CHError:
                pass
    print(f"\n{len(todo) - len(bad)}/{len(todo)} exercises verified." + (f" Problems: {' '.join(bad)}" if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
