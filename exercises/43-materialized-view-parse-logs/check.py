FP = ("SELECT count(), sum(cityHash64(toUnixTimestamp(ts), toString(method), path, toUInt32(status), toUInt32(duration_ms)))")

def cleanup(c):
    c.run("ALTER TABLE ex43.raw_logs DELETE WHERE line LIKE '2099-%' SETTINGS mutations_sync = 2")
    c.run("ALTER TABLE ex43.requests DELETE WHERE ts >= '2099-01-01 00:00:00' SETTINGS mutations_sync = 2")

def check(c):
    c.need_table("requests")
    types = c.need_columns("requests", ["ts", "method", "path", "status", "duration_ms"])
    c.expect(c.materialized_views_into("requests"), "No materialized view writes into `ex43.requests`.", ok="a materialized view writes into requests")
    cleanup(c)
    n, h = c.q(FP + " FROM ex43.requests")[0]
    en, eh = c.q(c.solution_sql("expected"))[0]
    c.expect(n > 0, "`ex43.requests` is empty: the existing log lines have not been loaded.")
    c.expect(n == en, f"Expected {en:,} parsed requests; found {n:,}.")
    c.expect(h == eh, "Row count is right but some parsed values (timestamp, method, path, status or duration) differ from the raw lines.",
             ok=f"all {en:,} existing lines are parsed correctly")
    try:
        c.run("INSERT INTO ex43.raw_logs VALUES ('2099-01-01T00:00:05Z POST /api/orders 201 77ms'), "
              "('2099-01-01T00:00:06Z GET /api/users/9 404 1234ms')")
        got = c.q("SELECT toString(ts), toString(method), path, toUInt32(status), toUInt32(duration_ms) "
                  "FROM ex43.requests WHERE ts >= '2099-01-01 00:00:00' ORDER BY ts")
        c.expect(len(got) == 2, f"After inserting 2 new lines into `ex43.raw_logs`, `ex43.requests` received {len(got)} new row(s); expected 2.")
        c.expect(got == [["2099-01-01 00:00:05", "POST", "/api/orders", 201, 77],
                         ["2099-01-01 00:00:06", "GET", "/api/users/9", 404, 1234]],
                 "New lines arrived in `ex43.requests` but were parsed wrongly.",
                 ok="newly inserted lines are parsed on arrival")
    finally:
        cleanup(c)
