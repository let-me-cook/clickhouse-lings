from chlings.checks import fmt_n, split_key

Q = ("SELECT count(), sum(amount) FROM ex49.orders "
     "WHERE created_at >= '2023-02-10 00:00:00' AND created_at < '2023-02-11 00:00:00'")
LIMIT = 0.08

def check(c):
    t = c.need_engine("orders", "MergeTree")
    c.expect(split_key(t["sorting_key"]) == ["order_id"], f"The sorting key must stay (order_id); found ({t['sorting_key']}).")
    n = c.scalar("SELECT count() FROM ex49.orders")
    c.expect(n == 10_000_000, f"`ex49.orders` should still hold 10,000,000 rows; found {n:,}.")
    c.expect(not c.defined_projections("orders"), "Solve this with a skipping index, not a projection.")
    idx = c.skipping_indices("orders")
    c.expect(idx, "`ex49.orders` has no skipping index yet.")
    c.expect(any(i["type"] == "minmax" for i in idx), f"Expected a skipping index of type minmax; found: {', '.join(i['type'] for i in idx)}.", ok="a minmax skipping index exists")
    c.no_pending_mutations("orders")
    m = c.measure(Q)
    c.expect(m["read_rows"] <= LIMIT * n, f"The query read {fmt_n(m['read_rows'])} rows ({m['read_rows']/n:.1%} of the table); target is at most {LIMIT:.0%}. "
             "Is the index materialized for the existing data and does it cover the column used in the filter?",
             ok=f"the query reads {m['read_rows']/n:.2%} of the rows (limit {LIMIT:.0%})")
