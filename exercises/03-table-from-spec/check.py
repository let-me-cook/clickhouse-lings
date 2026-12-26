from chlings.checks import base_type, is_nullable

def check(c):
    t = c.need_engine("page_views", "MergeTree")
    c.ok("table ex03.page_views exists with engine MergeTree")
    types = c.need_columns("page_views", ["event_time", "user_id", "session_id", "url", "referrer",
                                          "country_code", "duration_ms", "tags"])
    extra = [n for n in types if n not in {"event_time", "user_id", "session_id", "url", "referrer",
                                            "country_code", "duration_ms", "tags"}]
    c.expect(not extra, f"Unexpected extra column(s): {', '.join(extra)}.")
    rules = {
        "event_time": (lambda t: t == "DateTime64(3, 'UTC')", "millisecond timestamp in UTC"),
        "user_id": (lambda t: t == "UInt64", "unsigned 64-bit integer"),
        "session_id": (lambda t: t == "UUID", "UUID"),
        "url": (lambda t: base_type(t) == "String" and not is_nullable(t), "non-null string"),
        "referrer": (lambda t: is_nullable(t) and base_type(t) == "String", "nullable string"),
        "country_code": (lambda t: base_type(t) == "FixedString(2)" and not is_nullable(t), "fixed-width 2-character string"),
        "duration_ms": (lambda t: t == "UInt32", "unsigned 32-bit integer"),
        "tags": (lambda t: t in ("Array(String)", "Array(LowCardinality(String))"), "list of strings"),
    }
    for col, (pred, desc) in rules.items():
        c.expect(pred(types[col]), f"Column `{col}` should be a {desc}; found {types[col]}.")
    c.ok("all column types match the specification")
    c.expect(t["sorting_key"].replace(" ", "") == "user_id,event_time",
             f"Expected rows sorted by user_id then event_time; sorting key is ({t['sorting_key']}).",
             ok="sorting key is (user_id, event_time)")
    c.expect(t["partition_key"] in ("toYYYYMM(event_time)", "toStartOfMonth(event_time)"),
             f"Expected monthly partitions on event_time; partition key is `{t['partition_key'] or '(none)'}`.",
             ok="partitioned by month")
