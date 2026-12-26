def check(c):
    t = c.need_table("events_v2")
    n = c.scalar("SELECT count() FROM ex27.events_v2")
    c.expect(n > 0, "`ex27.events_v2` is empty: nothing has been loaded yet.")
    mine = c.q("""SELECT count(), sum(cityHash64(id, ts)), sum(cityHash64(id, user_id)), sum(cityHash64(id, toString(action))) FROM ex27.events_v2""")[0]
    want = c.q(c.solution_sql("expected"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows in `ex27.events_v2`; found {mine[0]:,}.", ok=f"row count is {want[0]:,}")
    for i, label in enumerate(['timestamps', 'user ids', 'actions'], 1):
        a, b = mine[i], want[i]
        same = abs(a - b) <= 0 if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b
        c.expect(same, f"Row count is right but {label} differ from the source data.")
    c.ok("loaded values match the source (timestamps, user ids, actions)")
