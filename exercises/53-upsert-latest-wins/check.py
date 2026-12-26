import re

def check(c):
    t = c.need_engine("products", "ReplacingMergeTree")
    c.need_columns("products", ["product_id", "name", "price", "updated_at"])
    m = re.search(r"ReplacingMergeTree\(\s*`?(\w+)`?\s*\)", t["engine_full"] or "")
    c.expect(m is not None, "The engine has no version parameter: with a plain ReplacingMergeTree the most "
             "recently inserted row wins, which is wrong when stale rows arrive late.")
    c.expect(m.group(1) == "updated_at", f"The version column should be the update timestamp (`updated_at`); found `{m.group(1)}`.")
    c.ok("engine is ReplacingMergeTree with updated_at as version")
    c.expect(t["sorting_key"].replace("`", "").strip() == "product_id",
             f"The sorting key should be product_id; found {t['sorting_key']}.", ok="sorting key is product_id")
    c.compare_query("SELECT product_id, name, price, updated_at FROM ex53.products FINAL",
                    c.solution_sql("expected"), what="`ex53.products FINAL`", abs_tol=0.001)
