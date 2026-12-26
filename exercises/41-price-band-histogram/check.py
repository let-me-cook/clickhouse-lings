def check(c):
    c.compare_answer_view(ordered=True, columns=['band_start', 'label', 'sales'], abs_tol=0.011)
