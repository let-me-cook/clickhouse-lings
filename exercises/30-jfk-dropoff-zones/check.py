def check(c):
    c.compare_answer_view(ordered=True, columns=['borough', 'zone', 'trips'], abs_tol=0.011)
