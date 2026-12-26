def check(c):
    c.need_engine("carts", "CollapsingMergeTree")
    c.compare_answer_view(ordered=False, columns=["user_id", "item_count", "cart_value"], abs_tol=0.001)
    # behaviour: a test user whose cart changes and is finally cancelled again (net zero, leaves no trace in the answer)
    T = "ex57.carts"
    c.run(f"INSERT INTO {T} VALUES (4000000001, 2, 20.00, 1)")
    c.run(f"INSERT INTO {T} VALUES (4000000001, 2, 20.00, -1), (4000000001, 5, 55.50, 1)")
    try:
        r = c.q("SELECT user_id, item_count, toFloat64(cart_value) FROM ex57.answer WHERE user_id >= 4000000000")
        c.expect(r == [[4000000001, 5, 55.5]], "The view does not react correctly to new rows: a test user with a cancelled "
                 "state and a new state should show only the new state.")
    finally:
        c.run(f"INSERT INTO {T} VALUES (4000000001, 5, 55.50, -1)")
    r = c.q("SELECT count() FROM ex57.answer WHERE user_id >= 4000000000")[0][0]
    c.expect(r == 0, "A fully cancelled test user still appears in the view.")
    c.ok("view reacts correctly to new state and cancel rows")
