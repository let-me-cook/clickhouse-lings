def check(c):
    t = c.need_table("orders")
    n = c.scalar("SELECT count() FROM ex15.orders")
    c.expect(n > 0, "`ex15.orders` is empty: nothing has been loaded yet.")
    mine = c.q("""SELECT count(), sum(cityHash64(order_id, customer_id, toString(country))), toFloat64(sum(total)), sum(toUnixTimestamp(created_at)) FROM ex15.orders""")[0]
    want = c.q(c.solution_sql("expected"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows in `ex15.orders`; found {mine[0]:,}.", ok=f"row count is {want[0]:,}")
    for i, label in enumerate(['customer ids/countries', 'totals', 'created_at timestamps'], 1):
        a, b = mine[i], want[i]
        same = abs(a - b) <= 0.001 if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b
        c.expect(same, f"Row count is right but {label} differ from the source data.")
    c.ok("loaded values match the source (customer ids/countries, totals, created_at timestamps)")
