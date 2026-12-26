def check(c):
    t = c.need_table("listings")
    c.expect(t["engine"] == "MergeTree", f"Expected engine MergeTree; found {t['engine']}.")
    sk = t["sorting_key"].replace(" ", "")
    pk = t["primary_key"].replace(" ", "")
    c.expect(sk == "county,town,street,date", f"Expected rows sorted by county, town, street, date; sorting key is ({t['sorting_key']}).",
             ok="sorting key is (county, town, street, date)")
    c.expect(pk == "county,town", f"Expected the primary index to contain only county and town; primary key is ({t['primary_key']}).",
             ok="primary key is (county, town)")
    n, s = c.q("SELECT count(), sum(price) FROM ex09.listings")[0]
    en, es = c.q("SELECT count(), sum(price) FROM lings_data.uk_prices WHERE date >= '2015-01-01'")[0]
    c.expect((n, s) == (en, es), f"Expected the {en:,} sales from 2015 onwards; found {n:,} rows"
             + (" with different prices" if n == en else "") + ".", ok=f"contains the {en:,} sales since 2015")
