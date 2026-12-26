def check(c):
    t = c.need_table("london_recent")
    n = c.scalar("SELECT count() FROM ex25.london_recent")
    c.expect(n > 0, "`ex25.london_recent` is empty: nothing has been loaded yet.")
    mine = c.q("""SELECT count(), sum(price), sum(toUInt32(date)), sum(cityHash64(toString(district), toString(street), toString(type), price)) FROM ex25.london_recent""")[0]
    want = c.q(c.solution_sql("expected"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows in `ex25.london_recent`; found {mine[0]:,}.", ok=f"row count is {want[0]:,}")
    for i, label in enumerate(['prices', 'dates', 'districts/streets/types'], 1):
        a, b = mine[i], want[i]
        same = abs(a - b) <= 0 if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b
        c.expect(same, f"Row count is right but {label} differ from the source data.")
    c.ok("loaded values match the source (prices, dates, districts/streets/types)")
