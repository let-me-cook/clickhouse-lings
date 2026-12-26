def check(c):
    c.compare_answer_view(ordered=True, columns=['town', 'sales', 'avg_price'], abs_tol=0.011, rel_tol=1e-6)
