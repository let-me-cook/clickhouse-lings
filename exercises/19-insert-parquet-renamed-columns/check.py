def check(c):
    t = c.need_table("trips")
    n = c.scalar("SELECT count() FROM ex19.trips")
    c.expect(n > 0, "`ex19.trips` is empty: nothing has been loaded yet.")
    mine = c.q("""SELECT count(), sum(trip_id % 1000003), sum(toUnixTimestamp(pickup_datetime)), sum(toUnixTimestamp(dropoff_datetime)), round(toFloat64(sum(fare_amount)), 0), round(toFloat64(sum(tip_amount)), 0), round(toFloat64(sum(trip_distance)), 0), sum(pickup_location_id), sum(payment_type) FROM ex19.trips""")[0]
    want = c.q(c.solution_sql("expected"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows in `ex19.trips`; found {mine[0]:,}.", ok=f"row count is {want[0]:,}")
    for i, label in enumerate(['trip ids', 'pickup times', 'dropoff times', 'fares', 'tips', 'distances', 'pickup zones', 'payment types'], 1):
        a, b = mine[i], want[i]
        same = abs(a - b) <= 5000 if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b
        c.expect(same, f"Row count is right but {label} differ from the source data.")
    c.ok("loaded values match the source (trip ids, pickup times, dropoff times, fares, tips, distances, pickup zones, payment types)")
