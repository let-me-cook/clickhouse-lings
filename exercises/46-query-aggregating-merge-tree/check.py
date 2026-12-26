def check(c):
    t = c.need_table("answer", what="view")
    c.expect(t["engine"] == "View", f"`ex46.answer` should be a view; found engine {t['engine']}.")
    ddl = t["create_table_query"]
    c.expect("daily_shop" in ddl, "The view should read from `ex46.daily_shop`.")
    c.expect("orders_raw" not in ddl, "The view should not read the raw order table; use `ex46.daily_shop`.")
    c.compare_answer_view(ordered=False, abs_tol=0.01, rel_tol=1e-9,
                          columns=["month", "shop", "orders", "revenue", "avg_order", "biggest_order", "unique_customers"])
