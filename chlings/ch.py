"""Thin wrapper around clickhouse-client running inside the ClickHouse container.

Every call is `<wslc|docker> exec -i <container> clickhouse-client ...` with the SQL
on stdin, so nothing but the container CLI and the Python standard library is
needed on the host. See engine.py for which CLI is used.
"""
from __future__ import annotations

import json
import os
import re
import subprocess

from . import engine

# Exercise files, as in file('ex13/customers.csv'). A Cloud server can't see them.
_EX_FILE = re.compile(r"\bfile\('ex\d\d/")


class CHError(Exception):
    """clickhouse-client returned a non-zero exit code."""

    def __init__(self, message: str, sql: str = ""):
        super().__init__(message)
        self.sql = sql

    @property
    def short(self) -> str:
        """First meaningful line of the server error, without the stack noise."""
        for line in str(self).splitlines():
            line = line.strip()
            if "DB::Exception" in line or line.startswith("Code:"):
                return line[:400]
        return str(self).strip().splitlines()[0][:400] if str(self).strip() else "unknown error"


def _base_cmd(database: str | None, settings: dict | None) -> list[str]:
    cmd = engine.client_cmd()
    if engine.CLOUD:
        # Each call is a new connection and may land on another replica: never read stale data.
        cmd.append("--select_sequential_consistency=1")
    if database:
        cmd += ["--database", database]
    for k, v in (settings or {}).items():
        cmd.append(f"--{k}={v}")
    return cmd


def _local_cmd(settings: dict | None) -> list[str]:
    """clickhouse-local next to the exercise files, so file('exNN/...') works without a server."""
    return (engine.tool_cmd("clickhouse-local", workdir=engine.USER_FILES)
            + [f"--{k}={v}" for k, v in (settings or {}).items()])


def run(sql: str, *, database: str | None = None, settings: dict | None = None,
        timeout: float | None = 1800) -> str:
    """Run one or more statements (sent on stdin) and return stdout."""
    sql = engine.use_public_files(sql)
    cwd = engine.USER_FILES if engine.NATIVE and os.path.isdir(engine.USER_FILES) else None
    if engine.CLOUD and _EX_FILE.search(sql):
        cmd = _local_cmd(settings) + ["--multiquery"]
    else:
        cmd = _base_cmd(database, settings) + ["--multiquery"]
    try:
        p = subprocess.run(cmd, input=sql, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout, cwd=cwd)
    except subprocess.TimeoutExpired as e:
        raise CHError(f"timed out after {timeout}s", sql) from e
    except FileNotFoundError as e:
        fix = "brew install --cask clickhouse" if engine.NATIVE else "wsl --update"
        raise CHError(f"`{engine.CLI[0]}` not found on PATH. Install it with `{fix}`.", sql) from e
    if p.returncode != 0:
        err = p.stderr.strip() or p.stdout.strip()
        low = err.lower()
        if not engine.NATIVE and ("no such container" in low or "is not running" in low or "not_running" in low
                or "not found" in low and engine.CONTAINER in err):
            err = f"ClickHouse container '{engine.CONTAINER}' is not running. Start it with: lings up"
        raise CHError(err, sql)
    return p.stdout


_FILE_INSERT = re.compile(r"INSERT INTO FUNCTION file\('(?P<path>[^']+)', '(?P<fmt>\w+)'(?:, '[^']*')?\)\s*"
                          r"(?P<body>.*?)\s*SETTINGS engine_file_truncate_on_insert = 1$", re.S)
_STOP_MERGES = re.compile(r"SYSTEM STOP MERGES ([\w.]+)$")


def run_setup(sql: str, timeout: float = 3600) -> None:
    """Run an exercise's setup.sql on the current target.

    On Cloud, statements that write an exercise file run in the client container, and
    SYSTEM STOP MERGES (unsupported there) becomes an equivalent table setting.
    """
    if not engine.CLOUD:
        run(sql, timeout=timeout)
        return
    pending: list[str] = []

    def flush() -> None:
        if pending:
            run(";\n".join(pending), timeout=timeout)
            pending.clear()

    for stmt in re.split(r";[ \t]*(?:\n|$)", sql):
        stmt = stmt.strip()
        if not stmt:
            continue
        f, stop = _FILE_INSERT.search(stmt), _STOP_MERGES.search(stmt)
        if f and engine.public_url(f["path"]):
            continue                      # already online; nothing to write
        if f:
            flush()
            path = f"{engine.USER_FILES}/{f['path']}"
            engine.make_dir(path.rsplit("/", 1)[0])
            if "lings_data." in stmt:     # the rows come from the server; the client writes the file
                stmt = f"{f['body']}\nINTO OUTFILE '{path}' TRUNCATE FORMAT {f['fmt']}"
            run(stmt, timeout=timeout)
        elif stop:
            flush()
            try:
                run(f"ALTER TABLE {stop[1]} MODIFY SETTING max_bytes_to_merge_at_max_space_in_pool = 1, "
                    "max_bytes_to_merge_at_min_space_in_pool = 1")
            except CHError:
                pass        # the task still works; background merges may just tidy some rows early
        else:
            pending.append(stmt)
    flush()


def rows(sql: str, *, database: str | None = None, settings: dict | None = None) -> list[list]:
    """Run a single SELECT and return rows as lists of JSON-decoded values."""
    s = {"output_format_json_quote_64bit_integers": 0,
         "output_format_json_quote_decimals": 0,
         "output_format_json_quote_denormals": 1,
         "output_format_decimal_trailing_zeros": 0}
    s.update(settings or {})
    out = run(sql.rstrip().rstrip(";") + "\nFORMAT JSONCompactEachRow", database=database, settings=s)
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def named(sql: str, *, database: str | None = None, settings: dict | None = None) -> tuple[list[str], list[list]]:
    """Run a SELECT and return (column_names, rows)."""
    s = {"output_format_json_quote_64bit_integers": 0,
         "output_format_json_quote_decimals": 0,
         "output_format_json_quote_denormals": 1,
         "output_format_decimal_trailing_zeros": 0}
    s.update(settings or {})
    out = run(sql.rstrip().rstrip(";") + "\nFORMAT JSONCompactEachRowWithNames", database=database, settings=s)
    lines = [json.loads(line) for line in out.splitlines() if line.strip()]
    if not lines:
        return [], []
    return lines[0], lines[1:]


def scalar(sql: str, **kw):
    r = rows(sql, **kw)
    return r[0][0] if r and r[0] else None


def quote(s: str) -> str:
    """Quote a string literal for ClickHouse SQL."""
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def ping() -> str | None:
    """Return server version, or None if unreachable."""
    try:
        return scalar("SELECT version()")
    except CHError:
        return None
