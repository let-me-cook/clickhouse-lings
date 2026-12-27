"""clickhouse-lings command-line runner.

Never prints anything from solutions/. Reference solutions are only executed
(not printed) by tools/verify.py.
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import random
import re
import shutil
import subprocess
import sys
import textwrap
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chlings import ch, cloudapi, datasets, engine  # noqa: E402
from chlings.exercises import ROOT, Exercise, find, load_all  # noqa: E402
from chlings.objectives import GROUPS, OBJECTIVES  # noqa: E402

STATE_DIR = ROOT / ".lings"
STATE_FILE = STATE_DIR / "progress.json"
MOCK_MINUTES = 120

# ------------------------------------------------------------------ output

if os.name == "nt":
    os.system("")                      # turn on ANSI colours in the Windows console
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8")   # ✔ ✘ · … print instead of crashing on cp1252
        except (AttributeError, ValueError):
            pass

_COLOR = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def c(code: str, s: str) -> str:
    return f"\033[{code}m{s}\033[0m" if _COLOR else s


def green(s): return c("32", s)
def red(s): return c("31", s)
def yellow(s): return c("33", s)
def bold(s): return c("1", s)
def dim(s): return c("2", s)


def width() -> int:
    return min(shutil.get_terminal_size((100, 20)).columns, 100)


_BULLET = re.compile(r"^(\s*)([-*]|\d+\.)\s+")


def _fill(text: str, first: str, rest: str) -> str:
    return textwrap.fill(text, width() - 1, initial_indent=first, subsequent_indent=rest,
                         break_on_hyphens=False, break_long_words=False)


def wrap(text: str, indent: str = "", first: str | None = None) -> str:
    """Wrap text to the terminal width.

    `first` is a plain-text prefix for the very first line (e.g. "Hint 1/3: "); it is
    counted in the line length, so labelled lines don't overflow. Callers that want the
    prefix coloured replace it after wrapping. Bullet lists get a hanging indent; code
    blocks (indented lines that aren't bullets) are left exactly as written.
    """
    out = []
    pending_first = first
    for para in text.split("\n\n"):
        lines = para.splitlines()
        has_bullets = any(_BULLET.match(l) for l in lines)
        is_code = not has_bullets and any(l.startswith(("    ", "\t", "```", "|")) for l in lines)
        if is_code:
            block = "\n".join(indent + l for l in lines)
            if pending_first is not None:
                block = pending_first + "\n" + block
        elif has_bullets:
            items: list[list] = []      # [lead, marker, text]
            for l in lines:
                m = _BULLET.match(l)
                if m:
                    items.append([m.group(1), m.group(2), l[m.end():].strip()])
                elif items:             # continuation line of the previous bullet
                    items[-1][2] += " " + l.strip()
                else:
                    items.append(["", "", l.strip()])
            rendered = []
            for lead, marker, body in items:
                head = indent + lead + (marker + " " if marker else "")
                if pending_first is not None:
                    rendered.append(pending_first.rstrip())
                    pending_first = None
                rendered.append(_fill(body, head, indent + lead + " " * (len(marker) + 1 if marker else 0)))
            block = "\n".join(rendered)
        else:
            joined = " ".join(l.strip() for l in lines)
            block = _fill(joined, pending_first if pending_first is not None else indent, indent)
        pending_first = None
        out.append(block)
    return "\n\n".join(out)


def labelled(label: str, styled_label: str, text: str, indent: str) -> str:
    """Wrap `text` after a label, then colour the label."""
    s = wrap(text, indent, first=label)
    return styled_label + s[len(label):] if s.startswith(label) else s


def fit(s: str, n: int) -> str:
    """Pad or truncate to exactly n display columns."""
    return s.ljust(n) if len(s) <= n else s[: max(1, n - 1)] + "…"


def print_items(items: list[str], sep: str = "  ·  ") -> None:
    """Print short items joined by a separator, wrapping between items (never inside one)."""
    line = ""
    for it in items:
        cand = it if not line else line + sep + it
        if line and len(cand) > width() - 1:
            print(dim(line))
            line = it
        else:
            line = cand
    if line:
        print(dim(line))


def stars(d: int) -> str:
    return "★" * d + "☆" * (3 - d)


# ------------------------------------------------------------------ state

def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            STATE_FILE.rename(STATE_FILE.with_suffix(".corrupt.json"))
    return {"exercises": {}, "current": None, "mock": None, "mock_history": []}


def save_state(st: dict) -> None:
    STATE_DIR.mkdir(exist_ok=True)
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(STATE_FILE)


def ex_state(st: dict, ex: Exercise) -> dict:
    return st["exercises"].setdefault(ex.id, {"status": "new", "attempts": 0, "hints": 0})


def setup_key() -> str:
    """Local and Cloud servers hold separate exercise databases, so track their setup separately."""
    return "setup_at_cloud" if engine.CLOUD else "setup_at"


def now() -> float:
    return time.time()


def iso(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")


# ------------------------------------------------------------------ helpers

def need_server() -> None:
    if ch.ping():
        return
    # Most common cause: the container is just stopped (after a reboot or `lings down`).
    # On Cloud: no client container yet, or the service is asleep.
    if (engine.CLOUD or engine.state() == "stopped") and engine.up(log=lambda m: print(dim(m))) and ch.ping():
        return
    if engine.CLOUD:
        print(red("ClickHouse Cloud is not reachable.") + " Fix the connection with " + bold("lings cloud login")
              + " or go back to the local server with " + bold("lings cloud off") + ".")
        sys.exit(2)
    if engine.NATIVE:
        print(red("Not connected.") + " " + engine.NO_LOCAL_SERVER)
        sys.exit(2)
    print(red("ClickHouse is not reachable.") + " Start it with " + bold("lings up")
          + " (first time: " + bold("lings setup") + ").")
    sys.exit(2)


def resolve(exs, key: str | None, st: dict) -> Exercise:
    if key is None:
        key = st.get("current")
        if key is None:
            print("No current exercise. Use " + bold("lings next") + " or give an id.")
            sys.exit(1)
    ex = find(exs, key)
    if not ex:
        print(red(f"Unknown exercise '{key}'.") + " See " + bold("lings list") + ".")
        sys.exit(1)
    return ex


def mock_ids(st: dict) -> set[str]:
    m = st.get("mock")
    return {t["id"] for t in m["tasks"]} if m else set()


def guard_mock(st: dict, ex: Exercise, action: str, force: bool) -> None:
    if ex.id in mock_ids(st) and not force:
        print(yellow(f"Exercise {ex.id} is part of the running mock exam; `{action}` is disabled "
                     "until you finish it (`lings mock finish`).") + dim(" Use --force to override."))
        sys.exit(1)


def mock_banner(st: dict) -> None:
    m = st.get("mock")
    if not m:
        return
    left = m["deadline"] - now()
    if left > 0:
        print(dim(f"[mock exam running: {fmt_dur(left)} left, `lings mock` for status]"))
    else:
        print(yellow("[mock exam time is up: run `lings mock finish` to score it]"))


def fmt_dur(sec: float) -> str:
    sec = max(0, int(sec))
    return f"{sec // 3600}h{(sec % 3600) // 60:02d}m" if sec >= 3600 else f"{sec // 60}m{sec % 60:02d}s"


def do_reset(ex: Exercise, st: dict, quiet: bool = False) -> bool:
    if not quiet:
        print(dim(f"Setting up exercise {ex.id} (databases: {', '.join(ex.databases)}) ..."), flush=True)
    t0 = now()
    try:
        ex.reset()
    except ch.CHError as e:
        print(red(f"Setup failed: {e.short}"))
        if "lings_data" in str(e):
            print("The shared datasets may not be loaded yet. Run " + bold("lings setup") + ".")
        return False
    es = ex_state(st, ex)
    es[setup_key()] = now()
    save_state(st)
    if not quiet:
        print(dim(f"Ready in {now() - t0:.1f}s."))
    return True


def print_task(ex: Exercise, st: dict, mock_label: str | None = None) -> None:
    es = ex_state(st, ex)
    head = f"{mock_label}  " if mock_label else f"Exercise {ex.id} · "
    print()
    print(bold(head + ex.title) + "   " + dim(stars(ex.difficulty)))
    if not mock_label:
        print(dim(f"Objective {ex.objective}: {OBJECTIVES[ex.objective]}"))
        status = {"passed": green("passed"), "attempted": yellow("attempted"), "new": "new"}[es["status"]]
        print(dim("Status: ") + status + dim(f"   Database: {ex.db}"))
    print("─" * width())
    print(wrap(ex.task))
    if engine.CLOUD:
        for note in ex.cloud_notes:
            print()
            print(labelled("On Cloud: ", yellow("On Cloud: "), note, ""))
    print("─" * width())
    if not mock_label:
        print_items([f"lings check {ex.id}", f"lings hint {ex.id}", f"lings reset {ex.id}", "lings client"])


# ------------------------------------------------------------------ commands

def cmd_list(args, exs, st):
    total = len(exs)
    passed = sum(1 for e in exs if ex_state(st, e)["status"] == "passed")
    bar_w = 30
    fill = int(bar_w * passed / total) if total else 0
    print(bold(f"Progress: {passed}/{total}") + "  [" + green("█" * fill) + "·" * (bar_w - fill) + "]"
          + f" {100 * passed // max(total, 1)}%")
    cur_group = None
    in_mock = mock_ids(st)
    title_w = max(16, min(52, width() - 24))
    for e in exs:
        if e.group != cur_group:
            cur_group = e.group
            g = [x for x in exs if x.group == cur_group]
            gp = sum(1 for x in g if ex_state(st, x)["status"] == "passed")
            print()
            print(bold(f"{cur_group}. {GROUPS[cur_group]}") + dim(f"  ({gp}/{len(g)})"))
        s = ex_state(st, e)["status"]
        mark = {"passed": green("✔"), "attempted": yellow("✗"), "new": dim("·")}[s]
        cur = bold(" ◀") if st.get("current") == e.id else ""
        mk = yellow(" [mock]") if e.id in in_mock else ""
        print(f"  {mark} {e.id}  {fit(e.title, title_w)} {dim(e.objective)}  {dim(stars(e.difficulty))}{cur}{mk}")


def cmd_next(args, exs, st):
    in_mock = mock_ids(st)
    for e in exs:
        if ex_state(st, e)["status"] != "passed" and e.id not in in_mock:
            st["current"] = e.id
            save_state(st)
            need_server()
            if not ex_state(st, e).get(setup_key()):
                if not do_reset(e, st):
                    sys.exit(1)
            print_task(e, st)
            return
    print(green("All exercises passed!") + " Try " + bold("lings mock") + " for a timed exam.")


def cmd_show(args, exs, st):
    ex = resolve(exs, args.id, st)
    guard_mock(st, ex, "show", args.force)
    st["current"] = ex.id
    save_state(st)
    if not ex_state(st, ex).get(setup_key()):
        need_server()
        if not do_reset(ex, st):
            sys.exit(1)
    print_task(ex, st)


def cmd_reset(args, exs, st):
    ex = resolve(exs, args.id, st)
    need_server()
    if do_reset(ex, st):
        st["current"] = ex.id
        save_state(st)
        print(green(f"Exercise {ex.id} reset to its starting state."))


def cmd_check(args, exs, st):
    ex = resolve(exs, args.id, st)
    guard_mock(st, ex, "check", args.force)
    need_server()
    st["current"] = ex.id
    print(dim(f"Checking exercise {ex.id}: {ex.title} ..."), flush=True)
    ok, passed, msg = ex.check()
    es = ex_state(st, ex)
    es["attempts"] += 1
    for p in passed:
        print(green("  ✔ ") + p)
    if ok:
        first = es["status"] != "passed"
        es["status"] = "passed"
        es.setdefault("passed_at", now())
        save_state(st)
        print(green(bold("PASS")) + (" (first time!)" if first else ""))
        nxt = next((e for e in exs if ex_state(st, e)["status"] != "passed"), None)
        if nxt:
            print(dim(f"Next up: {nxt.id} {nxt.title} (`lings next`)"))
    else:
        if es["status"] != "passed":
            es["status"] = "attempted"
        save_state(st)
        print(labelled("  ✘ ", red("  ✘ "), msg, "    "))
        print(red(bold("FAIL")) + dim(f"   (hints used: {es['hints']}/{len(ex.hints)}, `lings hint {ex.id}`)"))
        sys.exit(1)


def cmd_hint(args, exs, st):
    ex = resolve(exs, args.id, st)
    guard_mock(st, ex, "hint", args.force)
    es = ex_state(st, ex)
    if not ex.hints:
        print("This exercise has no hints.")
        return
    shown = es.get("hints", 0)
    if args.all:
        upto = len(ex.hints)
    else:
        upto = min(shown + 1, len(ex.hints))
    for i in range(upto):
        tag = bold(f"Hint {i + 1}/{len(ex.hints)}:") if i == upto - 1 else dim(f"Hint {i + 1}/{len(ex.hints)}:")
        label = f"Hint {i + 1}/{len(ex.hints)}: "
        print(labelled(label, tag + " ", ex.hint(i), "  "))
    es["hints"] = max(shown, upto)
    save_state(st)
    if upto < len(ex.hints):
        print(dim(f"(run `lings hint {ex.id}` again for the next hint)"))


def cmd_client(args, exs, st):
    # --multiline: Enter adds a new line; a query runs when a line ends with ';'.
    need_server()
    if engine.NATIVE:
        os.chdir(engine.USER_FILES)
    cmd = engine.client_cmd(tty=True) + ["--multiline"]
    if args.database:
        cmd += ["--database", args.database]
    run_interactive(cmd)


def cmd_local(args, exs, st):
    # clickhouse-local: reads the exercise files directly, without any server.
    need_server()
    if engine.NATIVE:
        os.chdir(engine.USER_FILES)
    run_interactive(engine.tool_cmd("clickhouse-local", tty=True, workdir=engine.USER_FILES) + ["--multiline"])


def run_interactive(cmd: list[str]) -> None:
    if os.name == "nt":
        # execvp on Windows spawns a child and returns at once, which breaks the prompt.
        try:
            sys.exit(subprocess.call(cmd))
        except KeyboardInterrupt:
            sys.exit(130)
    os.execvp(cmd[0], cmd)


def where() -> str:
    if engine.CLOUD:
        return f"  (ClickHouse Cloud: {engine.CLOUD['host']})"
    return f"  ({engine.NAME} container '{engine.CONTAINER}')"


def cloud_login_api(args) -> dict:
    """Set everything up with a Cloud API key: find the service and give `default` a new password."""
    conn = cloudapi.find_service(args.api_key_file, args.service)
    print(f"Service: {bold(conn['service'])}" + dim(f"  ({conn['host']})"))
    print(dim("Setting a new password for the `default` user ..."))
    conn.update(enabled=False, password=cloudapi.new_password())
    engine.save_cloud(conn)             # first, so that the new password can't get lost
    cloudapi.set_password(conn["api"], conn["password"])
    engine.PASSWORD_CHANGED = now()
    cloudapi.set_idle(conn["api"])
    print(dim(f"The service goes idle after {cloudapi.IDLE_MINUTES} minutes without queries."))
    return {**conn, "enabled": True}


def cloud_login(args) -> dict:
    if args.api_key_file:
        try:
            return cloud_login_api(args)
        except cloudapi.CloudAPIError as e:
            print(red(str(e)))
            sys.exit(1)
    print(wrap("In the Cloud console, open your service, click Connect and pick the native client: it shows the "
               "host, user and password. Use a practice service: lings creates and drops databases named "
               "exNN there, plus lings_data."))
    try:
        host = args.host or input("Host: ")
        user = args.user or input("User [default]: ").strip() or "default"
        password = os.environ.get("LINGS_CLOUD_PASSWORD") or getpass.getpass("Password (not shown): ")
    except EOFError:
        print(red("Run this in an interactive terminal, or pass --host, --user and set LINGS_CLOUD_PASSWORD."))
        sys.exit(1)
    host = re.sub(r"^\w+://", "", host.strip()).split("/")[0].split(":")[0]
    if not host:
        print(red("No host given."))
        sys.exit(1)
    return {"enabled": True, "host": host, "port": args.port, "secure": True, "user": user, "password": password}


def cmd_cloud(args, exs, st):
    sub = args.action or "status"
    saved = engine.load_cloud()
    if sub == "status":
        if not saved:
            print("ClickHouse Cloud is not set up. Connect with " + bold("lings cloud login") + ".")
        else:
            print(f"ClickHouse Cloud: {green('on') if engine.CLOUD else 'off'}" + dim(f"  ({saved['user']}@{saved['host']})"))
        return
    if st.get("mock"):
        print(yellow("A mock exam is running; finish or abandon it before switching servers."))
        sys.exit(1)
    if sub in ("login", "on"):
        if sub == "on" and not saved:
            print("No saved connection. Use " + bold("lings cloud login") + ".")
            sys.exit(1)
        conn = cloud_login(args) if sub == "login" else {**saved, "enabled": True}
        previous = engine.CLOUD
        engine.set_target(conn)
        if not engine.up(log=lambda m: print(dim(m))):
            print(red("Could not connect.") + (" The login is saved; retry with " + bold("lings cloud on") + "."
                                               if conn.get("api") else " Nothing was changed."))
            if previous:                            # put the working connection back
                engine.set_target(previous)
                engine.write_client_config()
            sys.exit(1)
        engine.save_cloud(conn)
        print(green(f"Connected: ClickHouse {ch.ping()}") + dim(where()))
        if engine.state(engine.LOCAL_CONTAINER) == "running":
            engine.down(container=engine.LOCAL_CONTAINER)
            print(dim("Stopped the local ClickHouse to free its memory (data is kept)."))
        if len(datasets.status()) < len(datasets.DATASETS):
            print("Next: " + bold("lings setup") + " loads the shared datasets into your service.")
    elif sub == "off":
        if saved:
            engine.save_cloud({**saved, "enabled": False})
        if engine.state(engine.CLIENT_CONTAINER) == "running":
            engine.down(container=engine.CLIENT_CONTAINER)
        engine.set_target(None)
        if engine.NATIVE:
            print(green("Cloud connection turned off.") + dim(" `lings cloud on` turns it back on."))
        else:
            print(green("Using the local ClickHouse again.") + dim(" It starts with the next command."))
    elif sub == "logout":
        engine.forget_client()
        engine.CLOUD_FILE.unlink(missing_ok=True)
        engine.set_target(None)
        print(green("Cloud connection and password removed.") + ("" if engine.NATIVE else " Using the local ClickHouse.")
              + dim(" Databases in your Cloud service are untouched."))


def cmd_up(args, exs, st):
    if args.recreate:
        ok = engine.recreate()
    else:
        ok = engine.up()
    v = ch.ping() if ok else None
    if v:
        print(green(f"ClickHouse {v} is up") + dim(where()))
    else:
        print(red("ClickHouse failed to start."))
    sys.exit(0 if v else 1)


def cmd_down(args, exs, st):
    if engine.CLOUD and engine.CLOUD.get("api"):
        if not engine.NATIVE:
            engine.down()
        print(dim("Stopping the Cloud service ..."), flush=True)
        try:
            s = cloudapi.stop(engine.CLOUD["api"])
        except cloudapi.CloudAPIError as e:
            print(red(str(e)))
            sys.exit(1)
        if s not in ("stopping", "stopped"):
            print(yellow(f"The Cloud service is still '{s}'; check it in the Cloud console."))
            sys.exit(1)
        print(green("Cloud service stopped." if s == "stopped" else "Cloud service is shutting down.") + dim(" Data is kept; `lings up` (or any command) starts it again."))
    elif engine.CLOUD:
        if engine.down() and not engine.NATIVE:
            print(green("Client container stopped.") + dim(" Your Cloud service idles by itself, per its settings."))
    elif engine.down():
        print(green("ClickHouse stopped.") + dim(" Data is kept; `lings up` (or any command) starts it again."))


def cmd_setup(args, exs, st):
    if not engine.up():
        print(red("ClickHouse failed to start."))
        sys.exit(1)
    print(green(f"ClickHouse {ch.ping()} is up") + dim(where()))
    print(bold("Loading shared datasets into `lings_data` (idempotent) ..."))
    ok = datasets.load(force=args.force, only=args.only or None)
    print(green("Datasets ready.") if ok else red("Some datasets failed to load (see above)."))
    sys.exit(0 if ok else 1)


def cmd_status(args, exs, st):
    v = ch.ping()
    print(f"Server: {green(v) if v else red('unreachable')}"
          + dim(where() if engine.CLOUD else f"  ({engine.NAME} container '{engine.CONTAINER}': {engine.state()})"))
    if v:
        have = datasets.status()
        for name, min_rows, desc, _ in datasets.DATASETS:
            n = have.get(name)
            mark = green("✔") if n and n >= min_rows else red("✘")
            print(f"  {mark} lings_data.{name:<22} {n or 0:>12,} rows   {dim(desc)}")
    p = sum(1 for e in exs if ex_state(st, e)["status"] == "passed")
    print(f"Exercises passed: {p}/{len(exs)}")
    for h in st.get("mock_history", [])[-5:]:
        print(dim(f"  mock {iso(h['started'])}: {h['score']}/{h['max']} ({h['pct']}%) "
                  f"{'PASS' if h['pct'] >= 70 else 'FAIL'}"))


# ------------------------------------------------------------------ mock exam

def pick_mock(exs: list[Exercise], n: int, rng: random.Random) -> list[Exercise]:
    groups = sorted(GROUPS)
    per = {g: 2 for g in groups}          # 5 groups x 2 = 10
    for g in rng.sample(groups, max(0, n - 2 * len(groups))):
        per[g] += 1
    chosen: list[Exercise] = []
    for g in groups:
        pool = [e for e in exs if e.group == g]
        rng.shuffle(pool)
        # Spread over distinct objectives first, prefer non-trivial tasks.
        pool.sort(key=lambda e: e.difficulty == 1)
        seen_obj, picks = set(), []
        for e in pool:
            if len(picks) < per[g] and e.objective not in seen_obj:
                picks.append(e)
                seen_obj.add(e.objective)
        for e in pool:
            if len(picks) < per[g] and e not in picks:
                picks.append(e)
        chosen += picks
    chosen.sort(key=lambda e: e.id)
    return chosen


def mock_grade(st: dict, exs: list[Exercise], reason: str) -> None:
    m = st["mock"]
    print(bold(f"Scoring mock exam ({reason}) ..."), flush=True)
    score = maxp = 0
    results = []
    for i, t in enumerate(m["tasks"], 1):
        ex = find(exs, t["id"])
        ok, passed, msg = ex.check()
        maxp += ex.points
        score += ex.points if ok else 0
        results.append({"id": ex.id, "ok": ok, "points": ex.points})
        mark = green("✔ PASS") if ok else red("✘ FAIL")
        print(f"  Task {i:>2}  {mark}  {ex.points}pt  {ex.id} {ex.title}  {dim('obj ' + ex.objective)}")
        if not ok:
            print(dim("            " + (msg or "")[:300]))
        es = ex_state(st, ex)
        es["attempts"] += 1
        if ok:
            es["status"] = "passed"
            es.setdefault("passed_at", now())
        elif es["status"] != "passed":
            es["status"] = "attempted"
    pct = round(100 * score / maxp) if maxp else 0
    used = min(now(), m["deadline"]) - m["started"]
    late = now() - m["deadline"]
    print("─" * width())
    verdict = green(bold("PASS")) if pct >= 70 else red(bold("FAIL"))
    print(bold(f"Score: {score}/{maxp} points ({pct}%)") + f"  →  {verdict}  (pass mark 70%)")
    print(dim(f"Time used: {fmt_dur(used)} of {fmt_dur(m['deadline'] - m['started'])}"
              + (f"; graded {fmt_dur(late)} after time ran out" if late > 0 else "")))
    by_group: dict[str, list] = {}
    for r in results:
        by_group.setdefault(find(exs, r["id"]).group, []).append(r["ok"])
    print(dim("By area: " + "  ".join(f"{g}.{GROUPS[g].split()[0]} {sum(v)}/{len(v)}"
                                       for g, v in sorted(by_group.items()))))
    st.setdefault("mock_history", []).append({
        "started": m["started"], "finished": now(), "score": score, "max": maxp, "pct": pct,
        "results": results, "reason": reason})
    st["mock"] = None
    save_state(st)


def cmd_mock(args, exs, st):
    sub = args.action or ("status" if st.get("mock") else "start")
    m = st.get("mock")

    if m and sub != "abandon" and now() > m["deadline"] and sub != "start":
        print(yellow(bold("Time is up!")))
        need_server()
        mock_grade(st, exs, "time expired")
        return

    if sub == "start":
        if m:
            print(yellow("A mock exam is already running.") + " Use `lings mock status`, "
                  "`lings mock finish` or `lings mock abandon`.")
            sys.exit(1)
        need_server()
        seed = args.seed if args.seed is not None else random.randrange(1 << 30)
        rng = random.Random(seed)
        n = args.count or rng.choice([10, 11, 12])
        if not 10 <= n <= 12 and not args.count:
            n = 11
        tasks = pick_mock(exs, n, rng)
        minutes = args.minutes or MOCK_MINUTES
        print(bold(f"Mock exam: {len(tasks)} tasks, {minutes} minutes.") + dim(f"  (seed {seed})"))
        print("Hints and per-task checks are disabled until you finish. "
              "Setting up the task databases ...", flush=True)
        for i, ex in enumerate(tasks, 1):
            print(dim(f"  [{i}/{len(tasks)}] {ex.db}"), flush=True)
            if not do_reset(ex, st, quiet=True):
                print(red("Setup failed; mock not started."))
                sys.exit(1)
        start = now()
        st["mock"] = {"started": start, "deadline": start + minutes * 60, "seed": seed,
                      "tasks": [{"id": e.id} for e in tasks]}
        save_state(st)
        print(green(bold(f"Timer started. Deadline: {iso(start + minutes * 60)}")))
        mock_list(st, exs)
        return

    if not m:
        print("No mock exam is running. Start one with " + bold("lings mock start") + ".")
        sys.exit(1)

    if sub == "status":
        mock_list(st, exs)
    elif sub == "show":
        i = mock_index(args, m)
        ex = find(exs, m["tasks"][i]["id"])
        print_task(ex, st, mock_label=f"Task {i + 1}/{len(m['tasks'])} ({ex.points} pt) · database {ex.db}")
        print(dim(f"Time left: {fmt_dur(m['deadline'] - now())}"))
    elif sub == "reset":
        i = mock_index(args, m)
        ex = find(exs, m["tasks"][i]["id"])
        need_server()
        if do_reset(ex, st):
            print(green(f"Task {i + 1} reset."))
    elif sub == "finish":
        need_server()
        mock_grade(st, exs, "finished early" if now() < m["deadline"] else "time expired")
    elif sub == "abandon":
        st["mock"] = None
        save_state(st)
        print("Mock exam abandoned (not scored).")


def mock_index(args, m) -> int:
    try:
        i = int(args.task) - 1
        assert 0 <= i < len(m["tasks"])
        return i
    except (TypeError, ValueError, AssertionError):
        print(red(f"Give a task number 1-{len(m['tasks'])}, e.g. `lings mock show 3`."))
        sys.exit(1)


def mock_list(st, exs):
    m = st["mock"]
    left = m["deadline"] - now()
    print(bold(f"Mock exam: {fmt_dur(left)} left") + dim(f" (deadline {iso(m['deadline'])})"))
    for i, t in enumerate(m["tasks"], 1):
        ex = find(exs, t["id"])
        print(f"  Task {i:>2}  {ex.points}pt  {fit(ex.title, max(16, min(52, width() - 26)))} {dim('db ' + ex.db)}")
    print_items(["lings mock show <n>", "lings mock reset <n>", "lings mock finish", "lings client"])


# ------------------------------------------------------------------ main

def main(argv=None):
    p = argparse.ArgumentParser(prog="lings", description="Rustlings-style practice for the "
                                "ClickHouse Certified Developer exam.")
    sp = p.add_subparsers(dest="cmd")
    sp.add_parser("list", help="list exercises with progress")
    sp.add_parser("next", help="show (and set up) the next unfinished exercise")
    for name, hlp in [("show", "show an exercise's task"), ("check", "check an exercise"),
                      ("hint", "show the next hint"), ("reset", "reset an exercise to its start state")]:
        x = sp.add_parser(name, help=hlp)
        x.add_argument("id", nargs="?", help="exercise id (default: current)")
        if name != "reset":
            x.add_argument("--force", action="store_true", help=argparse.SUPPRESS)
        if name == "hint":
            x.add_argument("--all", action="store_true", help="show all hints revealed so far plus the next")
    mk = sp.add_parser("mock", help="timed mock exam: start | status | show N | reset N | finish | abandon")
    mk.add_argument("action", nargs="?", choices=["start", "status", "show", "reset", "finish", "abandon"])
    mk.add_argument("task", nargs="?")
    mk.add_argument("--count", type=int, help="number of tasks (default: random 10-12)")
    mk.add_argument("--minutes", type=float, help=f"duration (default {MOCK_MINUTES})")
    mk.add_argument("--seed", type=int, help="random seed for task selection")
    cl = sp.add_parser("client", help="open clickhouse-client in the container")
    cl.add_argument("database", nargs="?")
    sp.add_parser("local", help="open clickhouse-local, to look at exercise files with file()")
    cd = sp.add_parser("cloud", help="use a ClickHouse Cloud service: login | on | off | logout | status")
    cd.add_argument("action", nargs="?", choices=["login", "on", "off", "logout", "status"])
    cd.add_argument("--host", help="e.g. abc123.eu-central-1.aws.clickhouse.cloud")
    cd.add_argument("--user")
    cd.add_argument("--api-key-file", help="log in with a Cloud API key: sets a new password for `default`, and "
                                           "lets `lings up` / `lings down` start and stop the service")
    cd.add_argument("--service", help="service name or id, if the API key can see more than one")
    cd.add_argument("--port", type=int, default=9440, help="secure native port (default 9440)")
    upp = sp.add_parser("up", help="start ClickHouse (creates the container the first time)")
    upp.add_argument("--recreate", action="store_true",
                     help="re-create the container, e.g. after editing config/ (data is kept)")
    sp.add_parser("down", help="stop ClickHouse to free its memory (data is kept)")
    su = sp.add_parser("setup", help="first-time setup: start ClickHouse and load the shared datasets")
    su.add_argument("--force", action="store_true")
    su.add_argument("only", nargs="*")
    sp.add_parser("status", help="server, dataset and progress summary")

    args = p.parse_args(argv)
    if not args.cmd:
        p.print_help()
        return
    exs = load_all()
    st = load_state()
    if args.cmd not in ("mock", "setup", "client", "local", "cloud", "up", "down"):
        mock_banner(st)
    {"list": cmd_list, "next": cmd_next, "show": cmd_show, "check": cmd_check, "hint": cmd_hint,
     "reset": cmd_reset, "mock": cmd_mock, "client": cmd_client, "local": cmd_local, "cloud": cmd_cloud, "setup": cmd_setup,
     "status": cmd_status, "up": cmd_up, "down": cmd_down}[args.cmd](args, exs, st)


def run() -> None:
    """Console-script entry point (`lings` after `pip install -e .`)."""
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)


if __name__ == "__main__":
    run()
