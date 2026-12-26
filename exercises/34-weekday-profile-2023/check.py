def check(c):
    c.compare_answer_view(ordered=True, columns=['weekday_num', 'weekday_name', 'sales', 'pct_new'], abs_tol=0.011)
