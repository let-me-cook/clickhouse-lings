from chlings.checks import fmt_n

Q1 = "SELECT count(), avg(price) FROM ex07.sales_by_town WHERE town = 'LIVERPOOL'"
Q2 = ("SELECT count(), avg(price) FROM ex07.sales_by_town "
      "WHERE town = 'LIVERPOOL' AND date >= '2020-01-01' AND date < '2021-01-01'")

def check(c):
    t = c.need_table("sales_by_town")
    c.expect(t["engine"] == "MergeTree", f"Expected engine MergeTree; found {t['engine']}.")
    c.need_columns("sales_by_town", ["price", "date", "town", "street", "county"])
    n, s = c.q("SELECT count(), sum(price) FROM ex07.sales_by_town")[0]
    en, es = c.q("SELECT count(), sum(price) FROM lings_data.uk_prices")[0]
    c.expect(n == en and s == es, f"Expected all {en:,} rows of lings_data.uk_prices; found {n:,} rows"
             + ("" if n != en else " with different prices") + ".", ok=f"contains all {en:,} rows")
    c.expect(c.defined_projections("sales_by_town") == [], "Solve this with the primary key, not a projection.")
    # Calibration: (town, date) -> 1.4% / 0.4%; (town) -> 1.4% / 1.2%; (date, town) -> 100% / 3.6%
    for q, lim, label in ((Q1, 0.03, "town-only query"), (Q2, 0.008, "town + one-year query")):
        m = c.measure(q)
        c.expect(m["read_rows"] <= lim * n, f"The {label} read {fmt_n(m['read_rows'])} rows "
                 f"({m['read_rows']/n:.1%} of the table); target is at most {lim:.1%}. "
                 f"Primary key is ({t['primary_key']}).",
                 ok=f"{label} reads {m['read_rows']/n:.2%} of rows (limit {lim:.1%})")
