def check(c):
    t = c.need_table("customers")
    n = c.scalar("SELECT count() FROM ex13.customers")
    c.expect(n > 0, "`ex13.customers` is empty: nothing has been loaded yet.")
    mine = c.q("""SELECT count(), toFloat64(sum(lifetime_value)), sum(cityHash64(email, country, signup_date)) FROM ex13.customers""")[0]
    want = c.q(c.solution_sql("expected"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows in `ex13.customers`; found {mine[0]:,}.", ok=f"row count is {want[0]:,}")
    for i, label in enumerate(['lifetime values', 'emails/countries/dates'], 1):
        a, b = mine[i], want[i]
        same = abs(a - b) <= 0.001 if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b
        c.expect(same, f"Row count is right but {label} differ from the source data.")
    c.ok("loaded values match the source (lifetime values, emails/countries/dates)")
