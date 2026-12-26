from chlings.checks import fmt_n, split_key

Q = "SELECT count() FROM ex50.logs WHERE error_code = 503"
LIMIT = 0.06

def check(c):
    t = c.need_engine("logs", "MergeTree")
    c.expect(split_key(t["sorting_key"]) == ["service", "ts"], f"The sorting key must stay (service, ts); found ({t['sorting_key']}).")
    n = c.scalar("SELECT count() FROM ex50.logs")
    c.expect(n == 10_000_000, f"`ex50.logs` should still hold 10,000,000 rows; found {n:,}.")
    c.expect(not c.defined_projections("logs"), "Solve this with a skipping index, not a projection.")
    idx = c.skipping_indices("logs")
    c.expect(idx, "`ex50.logs` has no skipping index yet.")
    c.expect(any(i["type"] == "set" for i in idx), f"Expected a skipping index of type set; found: {', '.join(i['type'] for i in idx)}.", ok="a set skipping index exists")
    c.no_pending_mutations("logs")
    m = c.measure(Q)
    c.expect(m["read_rows"] <= LIMIT * n, f"The query read {fmt_n(m['read_rows'])} rows ({m['read_rows']/n:.1%} of the table); target is at most {LIMIT:.0%}. "
             "Is the index materialized for the existing data, and can it hold the values that occur in a block?",
             ok=f"the query reads {m['read_rows']/n:.2%} of the rows (limit {LIMIT:.0%})")
