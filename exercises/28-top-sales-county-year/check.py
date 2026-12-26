def check(c):
    c.compare_answer_view(ordered=True, columns=['date', 'price', 'street', 'town'], abs_tol=0.011)
