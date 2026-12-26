def check(c):
    c.need_table("inventory")
    parts = c.scalar("SELECT count() FROM system.parts WHERE database='ex55' AND table='inventory' AND active")
    c.compare_answer_view(ordered=False, columns=["warehouse", "total_qty"])
    # behaviour: push a newer version of one key, the view must follow; then restore the original value
    k = c.q("SELECT argMax(qty, version), max(version) FROM ex55.inventory WHERE warehouse = 'north' AND sku = 1")[0]
    base = c.scalar("SELECT total_qty FROM ex55.answer WHERE warehouse = 'north'")
    c.run(f"INSERT INTO ex55.inventory VALUES ('north', 1, {k[0] + 1000}, {k[1] + 1})")
    try:
        got = c.scalar("SELECT total_qty FROM ex55.answer WHERE warehouse = 'north'")
        c.expect(got == base + 1000, "The view does not reflect newly arriving versions: after inserting a newer "
                 "version of one sku (+1000 units) the warehouse total should have grown by exactly 1000; "
                 f"it changed by {got - base:+d}.")
        c.ok("view stays correct for newly inserted versions")
    finally:
        c.run(f"INSERT INTO ex55.inventory VALUES ('north', 1, {k[0]}, {k[1] + 2})")
