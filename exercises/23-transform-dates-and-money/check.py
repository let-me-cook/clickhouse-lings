def check(c):
    t = c.need_table("payments")
    n = c.scalar("SELECT count() FROM ex23.payments")
    c.expect(n > 0, "`ex23.payments` is empty: nothing has been loaded yet.")
    mine = c.q("""SELECT count(), sum(toUnixTimestamp(paid_at)), toFloat64(sum(amount)), sum(cityHash64(payment_id, toString(country))) FROM ex23.payments""")[0]
    want = c.q(c.solution_sql("expected"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows in `ex23.payments`; found {mine[0]:,}.", ok=f"row count is {want[0]:,}")
    for i, label in enumerate(['paid_at timestamps', 'amounts', 'countries'], 1):
        a, b = mine[i], want[i]
        same = abs(a - b) <= 0.001 if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b
        c.expect(same, f"Row count is right but {label} differ from the source data.")
    c.ok("loaded values match the source (paid_at timestamps, amounts, countries)")
