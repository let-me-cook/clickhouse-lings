from chlings.checks import fmt_n

QS = ["SELECT sum(total_amount) FROM ex08.trips WHERE payment_type = 3",
      "SELECT sum(total_amount) FROM ex08.trips WHERE payment_type = 1 AND pickup_location_id = 132",
      "SELECT sum(total_amount) FROM ex08.trips WHERE pickup_location_id = 132"]
# Calibration (20M rows): low-card first (payment_type, pickup_location_id[, time]) = 3-4%;
# (pickup_location_id, payment_type[, time]) = 25-35%; time-only = 300%.
LIMIT = 0.12

def check(c):
    t = c.need_table("trips")
    c.expect(t["engine"] == "MergeTree", f"Expected engine MergeTree; found {t['engine']}.")
    n = c.scalar("SELECT count() FROM ex08.trips")
    en = c.scalar("SELECT count() FROM lings_data.nyc_taxi")
    c.expect(n == en, f"Expected all {en:,} rows of lings_data.nyc_taxi; found {n:,}.", ok=f"contains all {en:,} rows")
    c.expect(not c.defined_projections("trips"), "Solve this with the primary key only (no projections).")
    c.expect(not c.skipping_indices("trips"), "Solve this with the primary key only (no skipping indexes).")
    reads = []
    for i, q in enumerate(QS, 1):
        m = c.measure(q)
        reads.append(m["read_rows"])
    total = sum(reads)
    detail = ", ".join(f"Q{i}: {r/n:.0%}" for i, r in enumerate(reads, 1))
    c.expect(total <= LIMIT * n, f"Total rows read was {fmt_n(total)} = {total/n:.0%} of the table size ({detail}); "
             f"target is at most {LIMIT:.0%}. Primary key is ({t['primary_key']}).",
             ok=f"total rows read {total/n:.0%} of table size ({detail})")
