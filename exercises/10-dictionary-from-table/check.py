def check(c):
    d = c.need_dictionary("zone_dict")
    c.ok("dictionary ex10.zone_dict is loaded")
    c.expect(list(d["key.names"]) == ["id"], f"Dictionary key should be `id`; found {list(d['key.names'])}.")
    attrs = list(d["attribute.names"])
    c.expect({"borough", "zone"} <= set(attrs), f"Dictionary needs attributes borough and zone; found {attrs}.",
             ok="key and attributes are correct")
    c.expect("ex10" in d["source"] and "zones" in d["source"], f"Dictionary source should be the ex10.zones table; found {d['source']!r}.",
             ok="source is ex10.zones")
    want = c.scalar("SELECT count() FROM ex10.zones")
    c.expect(d["element_count"] == want, f"Dictionary holds {d['element_count']} elements; expected {want}.")
    c.expect(d["lifetime_min"] == 300 and d["lifetime_max"] == 3600,
             f"Refresh should be randomised between 5 and 60 minutes; found LIFETIME MIN {d['lifetime_min']}s MAX {d['lifetime_max']}s.",
             ok="lifetime is 5-60 minutes")
    v = c.need_table("answer", what="view")
    c.expect("zone_dict" in v["create_table_query"], "The view `ex10.answer` should get boroughs from the dictionary.")
    c.compare_answer_view(ordered=True, columns=["borough", "trips"])
