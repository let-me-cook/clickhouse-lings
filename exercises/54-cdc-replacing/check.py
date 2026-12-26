import re

def check(c):
    t = c.need_engine("accounts", "ReplacingMergeTree")
    c.need_columns("accounts", ["id", "name", "balance"])
    m = re.search(r"ReplacingMergeTree\(\s*`?(\w+)`?\s*(?:,\s*`?(\w+)`?\s*)?\)", t["engine_full"] or "")
    c.expect(m is not None and m.group(1), "The engine needs a version column so that the highest log sequence number wins.")
    c.expect(m.group(2), "The engine has a version column but no is_deleted column: deleted accounts cannot be hidden.")
    types = c.coltypes("accounts")
    c.expect(types.get(m.group(2)) == "UInt8", f"The is_deleted column `{m.group(2)}` must be UInt8; found {types.get(m.group(2))}.")
    c.ok(f"engine uses a version column and an is_deleted column")
    c.expect(t["sorting_key"].replace("`", "").strip() == "id", f"Rows of one account must be deduplicated by id; sorting key is {t['sorting_key']}.")
    c.compare_query("SELECT id, name, balance FROM ex54.accounts FINAL", c.solution_sql("expected"),
                    what="`ex54.accounts FINAL`", abs_tol=0.001)
