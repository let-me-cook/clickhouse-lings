def check(c):
    t = c.need_table("events")
    n = c.scalar("SELECT count() FROM ex14.events")
    c.expect(n > 0, "`ex14.events` is empty: nothing has been loaded yet.")
    mine = c.q("""SELECT count(), sum(cityHash64(user_id, toString(event_type), ts)), round(sum(value), 2), countIf(ingested_at < toDateTime('2020-01-01')) FROM ex14.events""")[0]
    want = c.q(c.solution_sql("expected"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows in `ex14.events`; found {mine[0]:,}.", ok=f"row count is {want[0]:,}")
    for i, label in enumerate(['user_id/event_type/ts combinations', 'values', 'ingested_at defaults'], 1):
        a, b = mine[i], want[i]
        same = abs(a - b) <= 0.01 if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b
        c.expect(same, f"Row count is right but {label} differ from the source data.")
    c.ok("loaded values match the source (user_id/event_type/ts combinations, values, ingested_at defaults)")
