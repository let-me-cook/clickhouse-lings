def check(c):
    t = c.need_table("crypto_prices")
    n = c.scalar("SELECT count() FROM ex16.crypto_prices")
    c.expect(n > 0, "`ex16.crypto_prices` is empty: nothing has been loaded yet.")
    mine = c.q("""SELECT count(), uniqExact(crypto_name), sum(toUInt32(trade_date)), round(sum(toFloat64(price)), 0) FROM ex16.crypto_prices""")[0]
    want = c.q(c.solution_sql("expected"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows in `ex16.crypto_prices`; found {mine[0]:,}.", ok=f"row count is {want[0]:,}")
    for i, label in enumerate(['coin names', 'trade dates', 'prices'], 1):
        a, b = mine[i], want[i]
        same = abs(a - b) <= 2 if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b
        c.expect(same, f"Row count is right but {label} differ from the source data.")
    c.ok("loaded values match the source (coin names, trade dates, prices)")
