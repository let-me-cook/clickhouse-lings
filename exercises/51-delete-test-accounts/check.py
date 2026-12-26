def lw_check(c, table):
    rows = c.q(f"SELECT command FROM system.mutations WHERE database = '{c.db}' AND table = '{table}'")
    cmds = [r[0] for r in rows]
    c.expect(cmds, "The data looks right, but no delete mutation was recorded for the table: the task requires "
             "a lightweight DELETE on the existing table (not a rebuild or truncate).")
    c.expect(any("_row_exists" in x for x in cmds),
             "A heavy mutation (ALTER TABLE ... DELETE) was used. The task requires a lightweight delete.")
    c.ok("a lightweight delete was used")

def check(c):
    c.need_table("customers")
    left = c.scalar("SELECT countIf(email LIKE '%@example.test') FROM ex51.customers")
    c.expect(left == 0, f"{left:,} test account(s) (email ending in @example.test) are still present.")
    c.ok("no test accounts remain")
    mine = c.q("SELECT count(), sum(cityHash64(customer_id, email, toString(country), signup_date)) FROM ex51.customers")[0]
    want = c.q(c.solution_sql("expected"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows to remain; found {mine[0]:,}.")
    c.expect(mine[1] == want[1], "The row count is right, but the remaining rows differ from the original data.")
    c.ok(f"all {want[0]:,} other customers are intact")
    lw_check(c, "customers")
