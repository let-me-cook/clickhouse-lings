from chlings.checks import fmt_n, split_key

Q = ("SELECT pickup_location_id, count(), sum(total_amount), avg(trip_distance) "
     "FROM ex48.trips GROUP BY pickup_location_id")
LIMIT = 0.02

def check(c):
    t = c.need_engine("trips", "MergeTree")
    c.expect(split_key(t["sorting_key"]) == ["pickup_datetime"], f"The sorting key must stay (pickup_datetime); found ({t['sorting_key']}).")
    n = c.scalar("SELECT count() FROM ex48.trips")
    en = c.scalar("SELECT count() FROM lings_data.nyc_taxi WHERE toYYYYMM(pickup_datetime) BETWEEN 200901 AND 200903")
    c.expect(n == en, f"`ex48.trips` should still hold its {en:,} rows; found {n:,}.")
    c.expect(c.defined_projections("trips"), "`ex48.trips` has no projection yet.", ok="a projection is defined")
    c.no_pending_mutations("trips")
    m = c.measure(Q)
    c.expect(m["projections"], f"The dashboard query was not answered from a projection (it read {fmt_n(m['read_rows'])} rows, {m['read_rows']/n:.0%} of the table). "
             "Is the projection materialized for all existing parts, and can it answer this query?")
    c.expect(m["read_rows"] <= LIMIT * n, f"The query read {fmt_n(m['read_rows'])} rows ({m['read_rows']/n:.2%} of the table); target is at most {LIMIT:.0%}.",
             ok=f"query uses a projection and reads {m['read_rows']/n:.3%} of the rows (limit {LIMIT:.0%})")
