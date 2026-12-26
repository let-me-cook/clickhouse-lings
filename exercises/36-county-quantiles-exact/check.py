def check(c):
    c.compare_answer_view(ordered=True, columns=['county', 'sales', 'towns', 'median_price', 'p90_price'], abs_tol=0.011, rel_tol=0.01)
