def lw_check(c, table):
    rows = c.q(f"SELECT command FROM system.mutations WHERE database = '{c.db}' AND table = '{table}'")
    cmds = [r[0] for r in rows]
    c.expect(cmds, "The data looks right, but no delete mutation was recorded for the table: the task requires "
             "a lightweight DELETE on the existing table (not a rebuild or truncate).")
    c.expect(any("_row_exists" in x for x in cmds),
             "A heavy mutation (ALTER TABLE ... DELETE) was used. The task requires a lightweight delete.")
    c.ok("a lightweight delete was used")

def check(c):
    c.need_table("orders")
    g = c.scalar("SELECT count() FROM ex52.gdpr_requests")
    c.expect(g == 593, f"`ex52.gdpr_requests` was modified: it should still have its original rows, found {g}.")
    left = c.scalar("SELECT count() FROM ex52.orders WHERE customer_id IN (SELECT customer_id FROM ex52.gdpr_requests)")
    c.expect(left == 0, f"{left:,} order(s) of customers who requested erasure are still present.")
    c.ok("no orders of erased customers remain")
    mine = c.q("SELECT count(), sum(cityHash64(order_id, customer_id, order_date, amount)) FROM ex52.orders")[0]
    want = c.q(c.solution_sql("expected"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} orders to remain; found {mine[0]:,}.")
    c.expect(mine[1] == want[1], "The row count is right, but the remaining orders differ from the original data.")
    c.ok(f"all {want[0]:,} other orders are intact")
    lw_check(c, "orders")
