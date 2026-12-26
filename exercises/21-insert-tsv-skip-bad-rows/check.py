def check(c):
    t = c.need_table("sales")
    n = c.scalar("SELECT count() FROM ex21.sales")
    c.expect(n > 0, "`ex21.sales` is empty: nothing has been loaded yet.")
    mine = c.q("""SELECT count(), sum(qty), sum(sale_id), toFloat64(sum(unit_price)), countIf(qty = 0) FROM ex21.sales""")[0]
    want = c.q(c.solution_sql("expected"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows in `ex21.sales`; found {mine[0]:,}.", ok=f"row count is {want[0]:,}")
    for i, label in enumerate(['quantities', 'sale ids (some corrupt rows were loaded, or valid ones skipped)', 'unit prices', 'zero quantities'], 1):
        a, b = mine[i], want[i]
        same = abs(a - b) <= 0.001 if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b
        c.expect(same, f"Row count is right but {label} differ from the source data.")
    c.ok("loaded values match the source (quantities, sale ids (some corrupt rows were loaded, or valid ones skipped), unit prices, zero quantities)")
