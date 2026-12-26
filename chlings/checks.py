"""Helpers used by every exercise's check.py.

A checker is a function `check(c: Ctx)`. It calls `c.ok(...)` for each passed
requirement and `c.fail(...)` (or `c.expect(False, ...)`) on the first failed
one. Failure messages must describe expected-vs-found *without* revealing the
solution (no expected values from the reference answer, no SQL).
"""
from __future__ import annotations

import math
import re
import time
import uuid
from pathlib import Path

from . import ch, engine


class CheckFailed(Exception):
    pass


# ---------------------------------------------------------------- type helpers

def base_type(t: str) -> str:
    """Strip LowCardinality(...) and Nullable(...) wrappers."""
    changed = True
    while changed:
        changed = False
        for w in ("LowCardinality(", "Nullable("):
            if t.startswith(w) and t.endswith(")"):
                t = t[len(w):-1]
                changed = True
    return t


def type_name(t: str) -> str:
    """'Decimal(9, 2)' -> 'Decimal', 'DateTime64(3, 'UTC')' -> 'DateTime64'."""
    return base_type(t).split("(", 1)[0]


INT_BYTES = {"UInt8": 1, "Int8": 1, "UInt16": 2, "Int16": 2, "UInt32": 4, "Int32": 4,
             "UInt64": 8, "Int64": 8, "UInt128": 16, "Int128": 16, "UInt256": 32, "Int256": 32}


def is_nullable(t: str) -> bool:
    return "Nullable(" in t


def is_lowcard(t: str) -> bool:
    return t.startswith("LowCardinality(")


def is_int(t: str) -> bool:
    return type_name(t) in INT_BYTES


def int_bytes(t: str) -> int:
    return INT_BYTES.get(type_name(t), 99)


def is_string_like(t: str) -> bool:
    return type_name(t) in ("String", "FixedString")


def is_enum(t: str) -> bool:
    return type_name(t) in ("Enum8", "Enum16", "Enum")


def is_compact_text(t: str) -> bool:
    """LowCardinality(String) or an Enum: an efficient type for a low-cardinality text column."""
    return is_enum(t) or (is_lowcard(t) and is_string_like(base_type(t)))


def is_date_like(t: str) -> bool:
    return type_name(t) in ("Date", "Date32", "DateTime", "DateTime64")


def is_numeric(t: str) -> bool:
    return is_int(t) or type_name(t) in ("Float32", "Float64", "Decimal", "Decimal32", "Decimal64",
                                         "Decimal128", "Decimal256", "BFloat16")


def fmt_n(n) -> str:
    try:
        return f"{int(n):,}"
    except (TypeError, ValueError):
        return str(n)


def split_key(expr: str) -> list[str]:
    """Split a sorting/primary key expression list on top-level commas."""
    out, depth, cur = [], 0, ""
    for ch_ in expr or "":
        if ch_ == "(":
            depth += 1
        elif ch_ == ")":
            depth -= 1
        if ch_ == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch_
    if cur.strip():
        out.append(cur.strip())
    return out


def plain_engine(e: str) -> str:
    """Undo Cloud's renaming: SharedReplacingMergeTree -> ReplacingMergeTree (also in engine_full)."""
    e = re.sub(r"^Shared(\w*MergeTree)\('[^']*', '[^']*'(?:, )?", r"\1(", e or "")
    e = re.sub(r"^Shared(?=\w*MergeTree)", "", e)
    return re.sub(r"^(\w*MergeTree)\(\)", r"\1", e)


# ---------------------------------------------------------------- the context

class Ctx:
    def __init__(self, exercise, solutions_dir: Path):
        self.ex = exercise
        self.db = exercise.db
        self.solutions_dir = solutions_dir
        self.passed: list[str] = []
        self.cloud = bool(engine.CLOUD)

    # -- reporting
    def ok(self, msg: str):
        self.passed.append(msg)

    def fail(self, msg: str):
        raise CheckFailed(msg)

    def expect(self, cond, msg: str, ok: str | None = None):
        if not cond:
            raise CheckFailed(msg)
        if ok:
            self.ok(ok)

    # -- raw access
    def run(self, sql: str, **kw) -> str:
        try:
            return ch.run(sql, **kw)
        except ch.CHError as e:
            raise CheckFailed(f"A ClickHouse query run by the checker failed: {e.short}") from e

    def q(self, sql: str, **kw) -> list[list]:
        try:
            return ch.rows(sql, **kw)
        except ch.CHError as e:
            raise CheckFailed(f"A ClickHouse query run by the checker failed: {e.short}") from e

    def scalar(self, sql: str, **kw):
        r = self.q(sql, **kw)
        return r[0][0] if r and r[0] else None

    def try_scalar(self, sql: str, what: str, **kw):
        """Run a query against the user's objects; turn errors into a friendly failure."""
        try:
            return ch.scalar(sql, **kw)
        except ch.CHError as e:
            raise CheckFailed(f"Querying {what} failed: {e.short}") from e

    def solution_sql(self, name: str = "expected") -> str:
        p = self.solutions_dir / f"{name}.sql"
        if not p.exists():
            raise CheckFailed(f"[internal] missing {p.relative_to(p.parents[2])}")
        return p.read_text(encoding="utf-8")

    # -- structure
    def database_exists(self, db: str) -> bool:
        return bool(self.scalar(f"SELECT count() FROM system.databases WHERE name = {ch.quote(db)}"))

    def table(self, name: str, db: str | None = None) -> dict | None:
        db = db or self.db
        cols = ["name", "engine", "engine_full", "sorting_key", "primary_key", "partition_key",
                "sampling_key", "total_rows", "total_bytes", "create_table_query", "as_select",
                "comment", "is_temporary"]
        r = self.q(f"SELECT {', '.join(cols)} FROM system.tables "
                   f"WHERE database = {ch.quote(db)} AND name = {ch.quote(name)}")
        if not r:
            return None
        t = dict(zip(cols, r[0]))
        t["engine"], t["engine_full"] = plain_engine(t["engine"]), plain_engine(t["engine_full"])
        return t

    def need_table(self, name: str, db: str | None = None, what: str = "table") -> dict:
        db = db or self.db
        t = self.table(name, db)
        if not t:
            raise CheckFailed(f"Expected a {what} `{db}.{name}`, but it does not exist.")
        return t

    def need_engine(self, name: str, family: str | tuple, db: str | None = None) -> dict:
        t = self.need_table(name, db)
        fams = (family,) if isinstance(family, str) else family
        if t["engine"] not in fams:
            raise CheckFailed(f"`{db or self.db}.{name}`: expected engine {' or '.join(fams)}, "
                              f"found {t['engine']}.")
        return t

    def columns(self, name: str, db: str | None = None) -> list[dict]:
        db = db or self.db
        cols = ["name", "type", "default_kind", "default_expression", "compression_codec", "position"]
        r = self.q(f"SELECT {', '.join(cols)} FROM system.columns WHERE database = {ch.quote(db)} "
                   f"AND table = {ch.quote(name)} ORDER BY position")
        return [dict(zip(cols, x)) for x in r]

    def coltypes(self, name: str, db: str | None = None) -> dict[str, str]:
        return {c["name"]: c["type"] for c in self.columns(name, db)}

    def need_columns(self, name: str, wanted: list[str], db: str | None = None) -> dict[str, str]:
        types = self.coltypes(name, db)
        missing = [w for w in wanted if w not in types]
        if missing:
            raise CheckFailed(f"`{db or self.db}.{name}` is missing column(s): {', '.join(missing)}. "
                              f"Found: {', '.join(types) or '(none)'}.")
        return types

    def no_pending_mutations(self, name: str, db: str | None = None):
        db = db or self.db
        n = self.scalar(f"SELECT count() FROM system.mutations WHERE database = {ch.quote(db)} "
                        f"AND table = {ch.quote(name)} AND NOT is_done")
        if n:
            raise CheckFailed(f"`{db}.{name}` still has {n} unfinished mutation(s) "
                              "(see system.mutations). Wait for them to finish, then check again.")

    def dictionary(self, name: str, db: str | None = None, reload: bool = False) -> dict | None:
        db = db or self.db
        cols = ["name", "status", "type", "key.names", "key.types", "attribute.names",
                "attribute.types", "element_count", "source", "lifetime_min", "lifetime_max",
                "last_exception"]
        first = f"SYSTEM RELOAD DICTIONARY `{db}`.`{name}`;\n" if reload else ""
        r = self.q(f"{first}SELECT {', '.join('`' + c + '`' for c in cols)} FROM system.dictionaries "
                   f"WHERE database = {ch.quote(db)} AND name = {ch.quote(name)}")
        return dict(zip(cols, r[0])) if r else None

    def need_dictionary(self, name: str, db: str | None = None) -> dict:
        db = db or self.db
        d = self.dictionary(name, db)
        if not d:
            raise CheckFailed(f"Expected a dictionary `{db}.{name}`, but it does not exist.")
        if self.cloud:
            # Each replica loads dictionaries separately, so load and look on the same connection.
            d = self.dictionary(name, db, reload=True)
        if d["status"] not in ("LOADED", "LOADED_AND_RELOADING"):
            # Dictionaries load lazily; poke it once.
            try:
                ch.run(f"SYSTEM RELOAD DICTIONARY `{db}`.`{name}`")
            except ch.CHError as e:
                raise CheckFailed(f"Dictionary `{db}.{name}` fails to load: {e.short}") from e
            d = self.dictionary(name, db)
            if d["status"] not in ("LOADED", "LOADED_AND_RELOADING"):
                raise CheckFailed(f"Dictionary `{db}.{name}` has status {d['status']}: "
                                  f"{(d['last_exception'] or '')[:300]}")
        return d

    def materialized_views_into(self, target: str, db: str | None = None) -> list[dict]:
        """Materialized views (in any database) that write into db.target."""
        db = db or self.db
        r = self.q(f"""
            SELECT database, name, as_select, create_table_query
            FROM system.tables
            WHERE engine = 'MaterializedView'
              AND (has(dependencies_table, {ch.quote(target)}) OR create_table_query ILIKE {ch.quote('% TO ' + db + '.' + target + ' %')}
                   OR create_table_query ILIKE {ch.quote('% TO `' + db + '`.`' + target + '`%')})""")
        out = []
        for database, name, as_select, ddl in r:
            m = re.search(r"\bTO\s+`?([\w]+)`?\.`?([\w]+)`?", ddl)
            if m and m.group(1) == db and m.group(2) == target:
                out.append({"database": database, "name": name, "as_select": as_select, "ddl": ddl})
        return out

    def skipping_indices(self, name: str, db: str | None = None) -> list[dict]:
        db = db or self.db
        cols = ["name", "type", "expr", "granularity"]
        r = self.q(f"SELECT {', '.join(cols)} FROM system.data_skipping_indices "
                   f"WHERE database = {ch.quote(db)} AND table = {ch.quote(name)}")
        return [dict(zip(cols, x)) for x in r]

    def projections(self, name: str, db: str | None = None) -> list[str]:
        db = db or self.db
        r = self.q(f"SELECT DISTINCT name FROM system.projection_parts WHERE database = {ch.quote(db)} "
                   f"AND table = {ch.quote(name)} AND active")
        return [x[0] for x in r]

    def defined_projections(self, name: str, db: str | None = None) -> list[str]:
        ddl = self.need_table(name, db)["create_table_query"]
        return re.findall(r"PROJECTION\s+`?(\w+)`?", ddl)

    # -- measurements
    def measure(self, sql: str, db: str | None = None, settings: dict | None = None) -> dict:
        """Run a query and return read_rows / read_bytes / projections from system.query_log."""
        tag = f"lings-check-{uuid.uuid4().hex}"
        s = {"log_comment": tag, "use_query_cache": 0, "log_queries": 1}
        if self.cloud:
            s["enable_parallel_replicas"] = 0       # keep read_rows comparable
        s.update(settings or {})
        try:
            ch.run(sql.rstrip().rstrip(";") + "\nFORMAT Null", database=db or self.db, settings=s)
        except ch.CHError as e:
            raise CheckFailed(f"The benchmark query failed against your schema: {e.short}") from e
        # On Cloud every replica has its own query_log, and the query ran on any one of them.
        log = "clusterAllReplicas('default', system.query_log)" if self.cloud else "system.query_log"
        try:
            ch.run("SYSTEM FLUSH LOGS" + (" ON CLUSTER default" if self.cloud else ""))
        except ch.CHError:
            if not self.cloud:
                raise                               # on Cloud: just wait for the periodic flush
        lookup = f"""SELECT read_rows, read_bytes, projections, query_duration_ms,
                               ProfileEvents['SelectedMarks'], ProfileEvents['SelectedParts']
                        FROM {log}
                        WHERE log_comment = {ch.quote(tag)} AND type = 'QueryFinish' AND is_initial_query
                          AND event_date >= today() - 1
                        ORDER BY event_time_microseconds DESC LIMIT 1"""
        r = ch.rows(lookup)
        deadline = time.time() + (30 if self.cloud else 0)
        while not r and time.time() < deadline:
            time.sleep(2)
            r = ch.rows(lookup)
        if not r:
            raise CheckFailed("[internal] could not find the benchmark query in system.query_log")
        rr, rb, proj, ms, marks, parts = r[0]
        return {"read_rows": int(rr), "read_bytes": int(rb), "projections": proj,
                "ms": int(ms), "marks": int(marks), "parts": int(parts)}

    def compressed_bytes(self, name: str, db: str | None = None) -> int:
        db = db or self.db
        return int(self.scalar(f"SELECT sum(data_compressed_bytes) FROM system.parts WHERE active "
                               f"AND database = {ch.quote(db)} AND table = {ch.quote(name)}") or 0)

    # -- result-set comparison
    def compare_query(self, mine_sql: str, expected_sql: str, *, ordered: bool = False,
                      columns: list[str] | None = None, abs_tol: float = 1e-6,
                      rel_tol: float = 1e-6, what: str = "your result", db: str | None = None):
        try:
            mcols, mrows = ch.named(mine_sql, database=db or self.db)
        except ch.CHError as e:
            raise CheckFailed(f"Running {what} failed: {e.short}") from e
        try:
            ecols, erows = ch.named(expected_sql, database=db or self.db)
        except ch.CHError as e:
            raise CheckFailed(f"[internal] reference query failed: {e.short}") from e
        if not mcols and not mrows:
            # JSONCompactEachRowWithNames emits the header even for empty results.
            pass
        want = columns or ecols
        if columns is not None and [c for c in mcols] != list(columns):
            raise CheckFailed(f"{what.capitalize()} should have exactly these columns, in this order: "
                              f"{', '.join(columns)}. Found: {', '.join(mcols) or '(none)'}.")
        if len(mcols) != len(ecols):
            raise CheckFailed(f"{what.capitalize()} has {len(mcols)} column(s); expected {len(ecols)} "
                              f"({', '.join(want)}).")
        if len(mrows) != len(erows):
            raise CheckFailed(f"{what.capitalize()} returned {len(mrows):,} row(s); "
                              f"expected {len(erows):,}.")

        def eq(a, b):
            if isinstance(a, bool) or isinstance(b, bool):
                return a == b
            if isinstance(a, (int, float)) and isinstance(b, (int, float)):
                if isinstance(a, float) and math.isnan(a):
                    return isinstance(b, float) and math.isnan(b)
                return abs(a - b) <= max(abs_tol, rel_tol * abs(b))
            if isinstance(a, list) and isinstance(b, list):
                return len(a) == len(b) and all(eq(x, y) for x, y in zip(a, b))
            if isinstance(a, str) and isinstance(b, (int, float)):
                try:
                    return eq(float(a), b)
                except ValueError:
                    return False
            return a == b

        def norm(v):
            if isinstance(v, float):
                return ("n", round(v, 4))
            if isinstance(v, int) and not isinstance(v, bool):
                return ("n", float(v))
            return ("s", str(v))

        def check_rows(m, e):
            for i, (mr, er) in enumerate(zip(m, e), 1):
                for j, (a, b) in enumerate(zip(mr, er)):
                    if not eq(a, b):
                        return i, j, a
            return None

        bad = check_rows(mrows, erows)
        if bad and not ordered:
            ms = sorted(mrows, key=lambda r: [norm(x) for x in r])
            es = sorted(erows, key=lambda r: [norm(x) for x in r])
            bad = check_rows(ms, es)
            if bad:
                i, j, a = bad
                raise CheckFailed(f"{what.capitalize()} has the right shape ({len(mrows):,} rows) but "
                                  f"values differ: e.g. column `{want[j]}` value {a!r} "
                                  "does not match the expected result.")
        elif bad:
            # Same multiset but wrong order?
            ms = sorted(mrows, key=lambda r: [norm(x) for x in r])
            es = sorted(erows, key=lambda r: [norm(x) for x in r])
            if check_rows(ms, es) is None:
                raise CheckFailed(f"{what.capitalize()} contains the right rows but in the wrong order.")
            i, j, a = bad
            raise CheckFailed(f"{what.capitalize()}: row {i}, column `{want[j]}` is {a!r}, which does not "
                              "match the expected result.")
        self.ok(f"{what} matches the expected result ({len(mrows):,} rows)")

    def compare_answer_view(self, view: str = "answer", *, expected: str = "expected", **kw):
        t = self.need_table(view, what="view")
        if t["engine"] not in ("View", "MaterializedView"):
            self.fail(f"`{self.db}.{view}` should be a view; found engine {t['engine']}.")
        self.ok(f"view `{self.db}.{view}` exists")
        self.compare_query(f"SELECT * FROM `{self.db}`.`{view}`", self.solution_sql(expected),
                           what=f"`{view}`", **kw)
