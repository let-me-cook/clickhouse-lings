def check(c):
    t = c.need_table("readings")
    n = c.scalar("SELECT count() FROM ex20.readings")
    c.expect(n > 0, "`ex20.readings` is empty: nothing has been loaded yet.")
    mine = c.q("""SELECT count(), countIf(temperature IS NULL), countIf(humidity IS NULL), round(sum(temperature), 0), round(sum(humidity), 0), sum(cityHash64(sensor_id, reading_time, toString(status))) FROM ex20.readings""")[0]
    want = c.q(c.solution_sql("expected"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows in `ex20.readings`; found {mine[0]:,}.", ok=f"row count is {want[0]:,}")
    for i, label in enumerate(['missing temperatures (NULLs)', 'missing humidity values (NULLs)', 'temperatures', 'humidity values', 'sensor ids/times/statuses'], 1):
        a, b = mine[i], want[i]
        same = abs(a - b) <= 2 if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b
        c.expect(same, f"Row count is right but {label} differ from the source data.")
    c.ok("loaded values match the source (missing temperatures (NULLs), missing humidity values (NULLs), temperatures, humidity values, sensor ids/times/statuses)")
