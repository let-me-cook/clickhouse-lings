import re

def check(c):
    t = c.need_engine("user_sessions", "CollapsingMergeTree")
    types = c.need_columns("user_sessions", ["user_id", "page_views", "duration_s", "sign"])
    c.expect(types["sign"] == "Int8", f"The sign column must be Int8; found {types['sign']}.")
    m = re.search(r"CollapsingMergeTree\(\s*`?(\w+)`?\s*\)", t["engine_full"] or "")
    c.expect(m and m.group(1) == "sign", "The engine must use the `sign` column as its sign column.")
    c.expect(t["sorting_key"].replace("`", "").strip() == "user_id", f"The sorting key should be user_id; found {t['sorting_key']}.")
    c.ok("CollapsingMergeTree(sign) ordered by user_id")
    c.compare_query("SELECT user_id, page_views, duration_s FROM ex56.user_sessions FINAL WHERE user_id < 4294967295",
                    c.solution_sql("expected"), what="`ex56.user_sessions FINAL`")
    s = c.scalar("SELECT sum(sign) FROM ex56.user_sessions WHERE user_id < 4294967295")
    c.expect(s == 5000, f"sum(sign) should equal the number of users (5000), found {s}: every cancel row must match an earlier state row.")
    # Sign-weighted aggregation (the usual way to read a collapsing table without FINAL) only works if
    # every cancel row repeats the old state exactly.
    bad = c.scalar("""SELECT count() FROM (
        SELECT user_id, sum(toInt64(page_views) * sign) AS pv, sum(toInt64(duration_s) * sign) AS ds
        FROM ex56.user_sessions WHERE user_id < 4294967295 GROUP BY user_id) AS a
        FULL OUTER JOIN (""" + c.solution_sql("expected") + """) AS e USING user_id
        WHERE a.pv != e.page_views OR a.ds != e.duration_s""")
    c.expect(bad == 0, f"FINAL looks right, but for {bad:,} user(s) sum(page_views * sign) / sum(duration_s * sign) "
             "does not give the current state: a cancel row must repeat the old values exactly.",
             ok="cancel rows exactly cancel the old states")
    # behaviour on a sentinel user (ends fully cancelled, so it never shows up)
    T = "ex56.user_sessions"
    c.run(f"INSERT INTO {T} (user_id, page_views, duration_s, sign) VALUES (4294967295, 1, 10, 1)")
    c.run(f"INSERT INTO {T} (user_id, page_views, duration_s, sign) VALUES (4294967295, 1, 10, -1), (4294967295, 2, 20, 1)")
    r = c.q(f"SELECT page_views, duration_s FROM {T} FINAL WHERE user_id = 4294967295")
    c.run(f"INSERT INTO {T} (user_id, page_views, duration_s, sign) VALUES (4294967295, 2, 20, -1)")
    c.expect(r == [[2, 20]], "Collapsing behaviour test failed: after a state row, a cancel row and a new state row for a "
             "test user, FINAL should return only the new state.")
    c.ok("cancel + new state rows collapse as expected")
