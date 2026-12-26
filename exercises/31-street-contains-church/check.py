def check(c):
    c.compare_answer_view(ordered=True, columns=['county', 'sales'], abs_tol=0.011)
