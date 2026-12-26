def check(c):
    c.compare_answer_view(ordered=True, columns=['bucket', 'trips', 'avg_fare'], abs_tol=0.011)
