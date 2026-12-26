def cleanup(c):
    c.run("ALTER TABLE ex44.trips DELETE WHERE pickup_datetime >= '2099-01-01 00:00:00' SETTINGS mutations_sync = 2")
    c.run("ALTER TABLE ex44.daily_zone_revenue DELETE WHERE day >= '2099-01-01' SETTINGS mutations_sync = 2")

def agg(col_trips="trips", col_rev="revenue", where=""):
    return (f"SELECT day, pickup_location_id, sum({col_trips}) AS trips, sum({col_rev}) AS revenue "
            f"FROM ex44.daily_zone_revenue {where} GROUP BY day, pickup_location_id")

def check(c):
    t = c.need_engine("daily_zone_revenue", "SummingMergeTree")
    types = c.need_columns("daily_zone_revenue", ["day", "pickup_location_id", "trips", "revenue"])
    c.expect(types["day"].startswith("Date"), f"Column `day` should be a Date; found {types['day']}.")
    from chlings.checks import split_key
    key = split_key(t["sorting_key"])
    c.expect("day" in key and "pickup_location_id" in key,
             f"The sorting key ({t['sorting_key']}) must identify a row by day and pickup zone, otherwise different zones get summed together.")
    c.expect(c.materialized_views_into("daily_zone_revenue"), "No materialized view writes into `ex44.daily_zone_revenue`.", ok="a materialized view writes into the summing table")
    cleanup(c)
    c.compare_query(agg(), c.solution_sql("expected"), what="the aggregated contents of `daily_zone_revenue`",
                    abs_tol=0.01, rel_tol=1e-9)
    try:
        c.run("INSERT INTO ex44.trips (trip_id, pickup_datetime, pickup_location_id, total_amount) VALUES "
              "(900000001, '2099-01-01 08:00:00', 7, 10.50), (900000002, '2099-01-01 09:30:00', 7, 4.25), "
              "(900000003, '2099-01-01 10:00:00', 8, 2.00), (900000004, '2099-01-02 10:00:00', 7, 1.00)")
        got = c.q(agg(where="WHERE day >= '2099-01-01'") + " ORDER BY day, pickup_location_id")
        c.expect(len(got) == 3, f"After inserting 4 test trips (2 days, 2 zones) into `ex44.trips`, the summed table has {len(got)} (day, zone) group(s); expected 3.")
        c.expect([(r[2], round(float(r[3]), 2)) for r in got] == [(2, 14.75), (1, 2.0), (1, 1.0)],
                 "New trips arrive in `ex44.daily_zone_revenue`, but the summed trips/revenue per day and zone are wrong.",
                 ok="new trips are aggregated into the summing table")
    finally:
        cleanup(c)
