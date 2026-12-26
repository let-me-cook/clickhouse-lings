def check(c):
    d = c.need_dictionary("mortgage_rates_dict")
    c.ok("dictionary ex11.mortgage_rates_dict is loaded")
    c.expect(list(d["key.names"]) == ["date"], f"Dictionary key should be `date`; found {list(d['key.names'])}.")
    c.expect({"variable", "fixed", "bank"} <= set(d["attribute.names"]),
             f"Dictionary needs attributes variable, fixed, bank; found {list(d['attribute.names'])}.")
    c.expect("HTTP" in d["source"].upper() or "URL" in d["source"].upper(),
             f"Dictionary should load over HTTP from the URL; source is {d['source']!r}.", ok="loads over HTTP")
    want = c.scalar("SELECT count() FROM lings_data.mortgage_rates")
    c.expect(d["element_count"] == want, f"Dictionary holds {d['element_count']} rows; the file has {want}.",
             ok=f"holds all {want} months")
    v = c.need_table("answer", what="view")
    c.expect("mortgage_rates_dict" in v["create_table_query"], "The view should read rates from the dictionary.")
    c.compare_answer_view(ordered=True, columns=["month", "sales", "variable_rate"], abs_tol=0.001)
