def check(c):
    c.need_table("trips")
    cols = {x["name"]: x for x in c.columns("trips")}
    c.expect("trip_seconds" in cols, "Column `trip_seconds` does not exist.", ok="column trip_seconds exists")
    col = cols["trip_seconds"]
    c.expect(col["type"] == "UInt32", f"trip_seconds should be UInt32; found {col['type']}.")
    c.expect(col["default_kind"] == "MATERIALIZED", "trip_seconds must be computed and stored by ClickHouse, must not be "
             f"insertable, and must be hidden from SELECT *; its current kind is {col['default_kind'] or 'a plain column'}.",
             ok="trip_seconds is computed on insert, stored, and hidden from SELECT *")
    c.no_pending_mutations("trips")
    missing = c.scalar("""SELECT count() FROM system.parts p WHERE p.database = 'ex24' AND p.table = 'trips' AND p.active
                          AND (p.database, p.table, p.name) NOT IN (SELECT database, table, name FROM system.parts_columns
                               WHERE database = 'ex24' AND table = 'trips' AND active AND column = 'trip_seconds')""")
    c.expect(missing == 0, f"{missing} existing data part(s) don't store trip_seconds on disk yet: it is still computed at query time for old rows.",
             ok="existing rows have trip_seconds stored on disk")
    bad = c.scalar("SELECT count() FROM ex24.trips WHERE trip_seconds != toUInt32(dateDiff('second', pickup_datetime, dropoff_datetime))")
    c.expect(bad == 0, f"{bad:,} rows have a trip_seconds value that is not dropoff minus pickup in seconds.", ok="values are correct")
    c.run("DROP TABLE IF EXISTS ex24.__lings_probe SYNC")
    c.run("CREATE TABLE ex24.__lings_probe AS ex24.trips")
    try:
        c.run("INSERT INTO ex24.__lings_probe VALUES ('2024-01-01 10:00:00', '2024-01-01 10:02:05', 1.5, 12.3)")
        v = c.scalar("SELECT trip_seconds FROM ex24.__lings_probe")
    finally:
        c.run("DROP TABLE IF EXISTS ex24.__lings_probe SYNC")
    c.expect(v == 125, f"A test insert of a 125-second trip stored trip_seconds = {v}.", ok="new inserts compute trip_seconds")
