def check(c):
    c.compare_answer_view(ordered=True, columns=['domain', 'hits'], abs_tol=0.011)
