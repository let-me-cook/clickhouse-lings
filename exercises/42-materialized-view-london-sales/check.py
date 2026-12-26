SENT = "date = '2099-01-01'"

def cleanup(c):
    for t in ("sales", "london_sales"):
        if c.table(t):
            c.run(f"ALTER TABLE ex42.{t} DELETE WHERE {SENT} SETTINGS mutations_sync = 2")

def check(c):
    t = c.need_engine("london_sales", ("MergeTree", "ReplacingMergeTree", "SummingMergeTree"))
    types = c.need_columns("london_sales", ["date", "price", "district", "street", "type"])
    src = c.coltypes("sales")
    for col in ("date", "price", "type"):
        c.expect(types[col] == src[col], f"Column `{col}` should have the same type as in ex42.sales ({src[col]}); found {types[col]}.")
    from chlings.checks import split_key
    c.expect(split_key(t["sorting_key"]) == ["district", "date"],
             f"`ex42.london_sales` should be ordered by (district, date); its sorting key is ({t['sorting_key']}).",
             ok="ordered by (district, date)")
    mvs = c.materialized_views_into("london_sales")
    c.expect(mvs, "No materialized view writes into `ex42.london_sales` (use the TO clause).")
    c.expect(any(m["name"] == "london_sales_mv" for m in mvs), "The materialized view should be named `ex42.london_sales_mv`.", ok="materialized view london_sales_mv writes into london_sales")
    cleanup(c)
    n, s = c.q("SELECT count(), sum(price) FROM ex42.london_sales")[0]
    en, es = c.q("SELECT count(), sum(price) FROM ex42.sales WHERE town = 'LONDON'")[0]
    c.expect(n == en, f"`ex42.london_sales` should contain all {en:,} London sales from `ex42.sales`; it has {n:,} rows"
             + (" (existing rows are not backfilled?)." if n < en else "."))
    c.expect(s == es, "Row count is right but the prices differ from the London sales in the source.", ok=f"all {en:,} existing London sales present")
    try:
        c.run("INSERT INTO ex42.sales (price, date, town, district, street, type) VALUES "
              "(111, '2099-01-01', 'LONDON', 'TESTDISTRICT', 'TEST ROAD', 'flat'), "
              "(222, '2099-01-01', 'LONDON', 'TESTDISTRICT', 'TEST LANE', 'detached'), "
              "(333, '2099-01-01', 'MANCHESTER', 'TESTDISTRICT', 'TEST WAY', 'flat')")
        got = c.q(f"SELECT price, street, toString(type) FROM ex42.london_sales WHERE {SENT} ORDER BY price")
        c.expect(len(got) == 2, f"After inserting 2 London rows and 1 non-London row into `ex42.sales`, "
                 f"`ex42.london_sales` received {len(got)} new row(s); expected exactly 2.")
        c.expect([r[0] for r in got] == [111, 222] and got[0][1] == "TEST ROAD" and got[1][2] == "detached",
                 "New London rows arrived in `ex42.london_sales` but with wrong values.",
                 ok="new London inserts are copied, other towns are not")
    finally:
        cleanup(c)
