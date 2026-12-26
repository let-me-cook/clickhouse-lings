def check(c):
    t = c.need_table("trips_feb")
    c.expect(t["engine"].endswith("MergeTree"), f"Expected a MergeTree table; found {t['engine']}.")
    mine = [(x["name"], x["type"]) for x in c.columns("trips_feb")]
    src = [(x["name"], x["type"]) for x in c.columns("nyc_taxi", db="lings_data")]
    c.expect(mine == src, "Columns (names, types and order) should be exactly those of lings_data.nyc_taxi.",
             ok="columns match lings_data.nyc_taxi")
    pk = (t["partition_key"] or "").replace(" ", "")
    c.expect(pk in ("toDate(pickup_datetime)", "toYYYYMMDD(pickup_datetime)", "toStartOfDay(pickup_datetime)", "toDate32(pickup_datetime)"),
             f"Expected one partition per pickup day; partition key is `{t['partition_key'] or '(none)'}`.", ok="partitioned by pickup day")
    n, s = c.q("SELECT count(), sum(trip_id % 1000003) FROM ex26.trips_feb")[0]
    en, es = c.q("SELECT count(), sum(trip_id % 1000003) FROM lings_data.nyc_taxi WHERE pickup_datetime >= '2009-02-01' AND pickup_datetime < '2009-03-01'")[0]
    c.expect(n == en and s == es, f"Expected the {en:,} February 2009 trips; found {n:,} rows" + (" (different trips)" if n == en else "") + ".",
             ok=f"contains exactly the {en:,} February trips")
    parts = c.scalar("SELECT uniqExact(partition_id) FROM system.parts WHERE active AND database = 'ex26' AND table = 'trips_feb'")
    c.expect(parts == 28, f"Expected 28 daily partitions; found {parts}.", ok="28 daily partitions")
