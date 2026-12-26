def check(c):
    c.expect(c.database_exists("ex02_archive"), "Database `ex02_archive` does not exist.",
             ok="database ex02_archive exists")
    t = c.q("SELECT uuid, total_rows FROM system.tables WHERE database = 'ex02_archive' AND name = 'orders_2023'")
    c.expect(t, "Table `ex02_archive.orders_2023` does not exist.", ok="ex02_archive.orders_2023 exists")
    left = c.scalar("SELECT count() FROM system.tables WHERE database = 'ex02_staging' AND name = 'orders_2023'")
    c.expect(left == 0, "`ex02_staging.orders_2023` still exists; the table should have been moved.",
             ok="table is gone from ex02_staging")
    c.expect(c.scalar("SELECT count() FROM system.tables WHERE database = 'ex02_staging' AND name = 'setup_info'"),
             "`ex02_staging.setup_info` was removed; leave the other staging tables alone (reset to retry).")
    n = c.scalar("SELECT count() FROM ex02_archive.orders_2023")
    c.expect(n == 1000, f"Expected 1,000 rows in the archived table; found {n:,}.", ok="all 1,000 rows present")
    orig = c.scalar("SELECT toString(original_uuid) FROM ex02_staging.setup_info")
    c.expect(str(t[0][0]) == orig, "The archived table has a different UUID than the original: it was "
             "copied or recreated rather than moved.", ok="same table (UUID unchanged)")
