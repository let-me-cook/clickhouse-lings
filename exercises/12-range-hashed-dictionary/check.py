def check(c):
    d = c.need_dictionary("fx_dict")
    c.ok("dictionary ex12.fx_dict is loaded")
    c.expect("Range" in d["type"], f"The dictionary should look values up by date range; its layout type is {d['type']}.",
             ok="uses a range layout")
    c.expect("rate_to_usd" in d["attribute.names"], f"Dictionary needs attribute rate_to_usd; found {list(d['attribute.names'])}.")
    v = c.need_table("answer", what="view")
    c.expect("fx_dict" in v["create_table_query"], "The view should read rates from the dictionary.")
    c.compare_answer_view(ordered=True, columns=["month", "currency_id", "orders", "usd_total"], abs_tol=0.011)
