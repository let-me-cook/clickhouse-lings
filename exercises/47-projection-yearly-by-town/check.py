from chlings.checks import fmt_n, split_key

Q = "SELECT toYear(date) AS y, count(), avg(price) FROM ex47.sales WHERE town = 'LIVERPOOL' GROUP BY y"
LIMIT = 0.03

def check(c):
    t = c.need_engine("sales", "MergeTree")
    c.expect(split_key(t["sorting_key"]) == ["postcode1", "postcode2", "date"],
             f"The sorting key must stay (postcode1, postcode2, date); found ({t['sorting_key']}).")
    n = c.scalar("SELECT count() FROM ex47.sales")
    en = c.scalar("SELECT count() FROM lings_data.uk_prices WHERE date >= '2010-01-01'")
    c.expect(n == en, f"`ex47.sales` should still hold its {en:,} rows; found {n:,}.")
    c.expect(c.defined_projections("sales"), "`ex47.sales` has no projection yet.", ok="a projection is defined")
    c.no_pending_mutations("sales")
    m = c.measure(Q)
    c.expect(m["projections"], f"The query was not answered from a projection (it read {fmt_n(m['read_rows'])} rows, {m['read_rows']/n:.0%} of the table). "
             "If you added one, make sure it is materialized for all existing parts and that it can answer this query.")
    c.expect(m["read_rows"] <= LIMIT * n, f"The query read {fmt_n(m['read_rows'])} rows ({m['read_rows']/n:.2%} of the table); target is at most {LIMIT:.0%}.",
             ok=f"query uses a projection and reads {m['read_rows']/n:.3%} of the rows (limit {LIMIT:.0%})")
