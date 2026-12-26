def check(c):
    t = c.need_table("sales")
    n = c.scalar("SELECT count() FROM ex22.sales")
    c.expect(n > 0, "`ex22.sales` is empty: nothing has been loaded yet.")
    mine = c.q("""SELECT count(), sum(price), sum(toUInt32(date)), sum(cityHash64(toString(id))), sum(cityHash64(toString(id), toString(postcode1), toString(postcode2))), sum(cityHash64(toString(id), toString(type))), sum(cityHash64(toString(id), is_new)), sum(cityHash64(toString(id), toString(duration))), sum(cityHash64(toString(id), toString(town))) FROM ex22.sales""")[0]
    want = c.q(c.solution_sql("expected"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows in `ex22.sales`; found {mine[0]:,}.", ok=f"row count is {want[0]:,}")
    for i, label in enumerate(['prices', 'dates', 'ids', 'postcodes', 'property types', 'is_new flags', 'durations', 'towns'], 1):
        a, b = mine[i], want[i]
        same = abs(a - b) <= 0 if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b
        c.expect(same, f"Row count is right but {label} differ from the source data.")
    c.ok("loaded values match the source (prices, dates, ids, postcodes, property types, is_new flags, durations, towns)")
