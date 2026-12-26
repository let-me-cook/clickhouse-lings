import re

COLS = ["sales", "avg_price", "max_price", "unique_postcodes"]

def reader(col, typ):
    m = re.match(r"^(Simple)?AggregateFunction\(\s*(?:\d+\s*,\s*)?(\w+)", typ)
    if not m:
        return None
    f = m.group(2)
    return f"{f}({col})" if m.group(1) else f"{f}Merge({col})"

def cleanup(c):
    c.run("ALTER TABLE ex45.sales DELETE WHERE date >= '2099-01-01' SETTINGS mutations_sync = 2")
    c.run("ALTER TABLE ex45.monthly_stats DELETE WHERE month >= '2099-01-01' SETTINGS mutations_sync = 2")

def check(c):
    c.need_engine("monthly_stats", "AggregatingMergeTree")
    types = c.need_columns("monthly_stats", ["month"] + COLS)
    c.expect(types["month"].startswith("Date"), f"Column `month` should be a Date; found {types['month']}.")
    ex_ = {}
    for col in COLS:
        r = reader(col, types[col])
        c.expect(r, f"Column `{col}` is a plain {types[col]}: it should hold aggregation state "
                    "(an AggregateFunction or SimpleAggregateFunction type).")
        ex_[col] = r
    c.expect(c.materialized_views_into("monthly_stats"), "No materialized view writes into `ex45.monthly_stats`.", ok="a materialized view writes into monthly_stats")
    cleanup(c)
    sel = lambda cs: ("SELECT month, " + ", ".join(f"{ex_[x]} AS {x}" for x in cs) +
                      " FROM ex45.monthly_stats GROUP BY month")
    c.compare_query(sel(["sales", "avg_price", "max_price"]), c.solution_sql("expected"),
                    what="the monthly sales / avg / max figures", abs_tol=0.01, rel_tol=1e-9)
    c.compare_query(sel(["unique_postcodes"]), c.solution_sql("expected_uniq"),
                    what="the monthly distinct postcode figures", abs_tol=2, rel_tol=0.03)
    try:
        c.run("INSERT INTO ex45.sales (price, date, postcode1, postcode2) VALUES "
              "(1000, '2099-06-15', 'ZZ1', 'A'), (3000, '2099-06-20', 'ZZ1', 'B'), (2000, '2099-06-30', 'ZZ2', 'C')")
        got = c.q(sel(COLS) + " HAVING month >= '2099-01-01'")
        c.expect(len(got) == 1, f"After inserting 3 test sales in one month, `monthly_stats` reads back {len(got)} month(s) for it; expected 1.")
        m, s, a, mx, u = got[0]
        c.expect((s, round(float(a), 2), mx, u) == (3, 2000.0, 3000, 2),
                 "New sales arrive in `ex45.monthly_stats`, but the aggregated figures for them are wrong.",
                 ok="new sales are folded into the monthly statistics")
    finally:
        cleanup(c)
