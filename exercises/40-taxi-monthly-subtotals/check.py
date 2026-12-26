def check(c):
    c.compare_answer_view(ordered=False, columns=['month', 'payment_type', 'trips', 'revenue'], abs_tol=0.011)
