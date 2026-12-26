def check(c):
    c.compare_answer_view(ordered=True, columns=['type', 'sales', 'min_price', 'max_price', 'avg_price'], abs_tol=0.011)
