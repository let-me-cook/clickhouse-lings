def check(c):
    c.compare_answer_view(ordered=True, columns=['town', 'sales', 'max_price', 'detached_sales', 'avg_new_price'], abs_tol=0.011)
