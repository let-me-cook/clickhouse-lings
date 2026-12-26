def check(c):
    c.compare_answer_view(ordered=True, columns=['month', 'sales', 'avg_price'], abs_tol=0.011)
