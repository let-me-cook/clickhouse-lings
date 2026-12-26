def check(c):
    c.compare_answer_view(ordered=True, columns=['week_start', 'signups'], abs_tol=0.011)
