def check(c):
    t = c.need_table("operating_budget")
    n = c.scalar("SELECT count() FROM ex17.operating_budget")
    c.expect(n > 0, "`ex17.operating_budget` is empty: nothing has been loaded yet.")
    mine = c.q("""SELECT count(), sum(approved_amount), sum(recommended_amount), round(toFloat64(sum(actual_amount)), 0), sum(cityHash64(trimBoth(toString(program)), trimBoth(toString(program_code)))), sum(cityHash64(toString(fund_type), toString(fiscal_year))) FROM ex17.operating_budget""")[0]
    want = c.q(c.solution_sql("expected"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows in `ex17.operating_budget`; found {mine[0]:,}.", ok=f"row count is {want[0]:,}")
    for i, label in enumerate(['approved amounts', 'recommended amounts', 'actual amounts', 'program names/codes', 'fund types/fiscal years'], 1):
        a, b = mine[i], want[i]
        same = abs(a - b) <= 1 if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b
        c.expect(same, f"Row count is right but {label} differ from the source data.")
    c.ok("loaded values match the source (approved amounts, recommended amounts, actual amounts, program names/codes, fund types/fiscal years)")
